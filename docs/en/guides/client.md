---
title: Drive an asyncio client
description: Connect a client Connection to an HTTPS server with asyncio streams, negotiate h2 with ALPN, and drive the read, event, write cycle.
---

# Drive an asyncio client

This guide connects a client `Connection` to a real HTTPS server with asyncio
streams and the standard `ssl` module. The result fetches one URL; a longer-lived
client keeps the same driver and sends several requests through it.

## Run the client

Save this program as `asyncio_client.py`:

```python title="asyncio_client.py"
--8<-- "examples/python/asyncio_client.py"
```

Fetch the default URL, or pass another HTTPS URL:

```console
python asyncio_client.py
python asyncio_client.py https://example.com/
```

It prints the status and the decoded body. The program buffers the whole
body to keep it short; pass the chunks on to their consumer instead when
responses can be large.

## Negotiate h2 before ngh2 sees a byte

```python
--8<-- "examples/python/asyncio_client.py:tls"
```

The TLS context offers only `h2`, the ALPN protocol that identifies HTTP/2
over TLS ([RFC 9113 §3.2](https://www.rfc-editor.org/rfc/rfc9113#section-3.2)).
After the handshake, check `selected_alpn_protocol()`: if the server did not
choose `h2`, its bytes belong to another protocol and must not reach
`receive_data()`.

`ssl.create_default_context()` keeps certificate and hostname verification on.
ngh2 never needs them turned off.

## Start the connection and queue the request

```python
--8<-- "examples/python/asyncio_client.py:request"
```

The coroutine that creates the `Connection` is its only owner: every
protocol call happens there, in order. The client sends
`SETTINGS_ENABLE_PUSH` 0 because it has no use for pushed responses. A
request is queued in memory; nothing has touched the socket yet.

## Drive the read, event, write cycle

```python
--8<-- "examples/python/asyncio_client.py:loop"
```

The first `data_to_send()` returns the connection preface, SETTINGS and the
request. `writer.drain()` waits while the transport's write buffer is full,
which is the transport's own backpressure. Then each pass of the loop:

1. reads what the server sent and passes it to `receive_data()`;
2. handles the events that input produced;
3. writes whatever `data_to_send()` returns, such as acknowledgements and
   WINDOW_UPDATE frames, and waits for the write buffer to drain;
4. handles the events that serializing output produced.

Write the output before handling the second batch of events: a
`ConnectionClosed` event can come with the final GOAWAY bytes returned by the
same `data_to_send()` call.

For a client that sends many requests, keep this cycle in one driver task.
Other tasks hand it work through a queue and get results back through futures;
they never call the `Connection` themselves.

## Know when the response is complete

```python
--8<-- "examples/python/asyncio_client.py:events"
```

`ResponseReceived` carries the final response's header section, and
`DataReceived` events carry the body. `StreamClosed` ends the request, even
for a response with no body; treat a `local_error` or an `error_code` other
than `NO_ERROR` as failure. `GoAwayReceived` with a `last_stream_id` below
the request's stream means the server did not process it, so the request is
safe to retry on a new connection
([RFC 9113 §6.8](https://www.rfc-editor.org/rfc/rfc9113#section-6.8)).

End of file from the transport ends the whole connection. If it comes before
the stream closes, the response did not complete.

Timeouts stay with your program: a read timeout, a request deadline and a PING
used to check liveness answer different questions, and none of them belongs
inside the `Connection`.

## Next steps

- [Serve with asyncio](server.md) runs the same cycle on the server side.
- [Handle events](events.md) lists every event and the action that usually
  follows it.
