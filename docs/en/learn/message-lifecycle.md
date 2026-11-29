---
title: A complete message
description: Send request and response bodies, trailers and informational responses, end a stream explicitly, and cancel one.
---

# Complete an HTTP message

By the end of this tutorial you will have a script in which a client uploads a
body with trailers, the server answers with an informational response, a final
response, a body and trailers of its own, and a second request is cancelled.
These are the parts of an HTTP message that the first two tutorials left out.

## Before you start

- Complete [Understand the protocol model](protocol-model.md). This tutorial
  works in the same `h2-tour` directory.

## Run the exchange

Save this program as `message_lifecycle.py` in `h2-tour`:

```python title="message_lifecycle.py"
--8<-- "examples/python/message_lifecycle.py"
```

Run it:

```console
python message_lifecycle.py
```

It prints:

```text
server received b'hello world' with digest sha-256=:demo:
client received informational 103
client received final 200
client received b'stored' with result accepted
client observed CANCEL on stream 3
```

The next five sections explain the program in parts, with code copied from
`message_lifecycle.py`, so there is nothing more to type.

## Upload a body with trailers

```python
--8<-- "examples/python/message_lifecycle.py:upload"
```

Without `end_stream=True`, `send_request()` leaves the client's side of the
stream open. Each `send_data()` call queues one chunk of the body, and
`send_trailers()` queues the trailer section, header fields sent after the
body ([RFC 9110 §6.5](https://www.rfc-editor.org/rfc/rfc9110#section-6.5)).
Trailers always end the sender's side of the stream.

Each side ends its own sending direction exactly once, with whichever call
sends its last part:

| Last thing to send | Call |
| --- | --- |
| the header section, with no body or trailers | `send_request(..., end_stream=True)` or `send_response(..., end_stream=True)` |
| a body chunk | `send_data(..., end_stream=True)` |
| trailers | `send_trailers()` |
| nothing more, after earlier body chunks | `end_stream()` |

Do not pass `end_stream=True` when trailers will follow. Once a direction has
ended, another body chunk or trailer section is an error.

## Read the request on the server

```python
--8<-- "examples/python/message_lifecycle.py:server"
```

The body arrives as `DataReceived` events, one per DATA frame, and the server
appends each chunk. The trailers arrive as `TrailersReceived`. The
`end_stream` field of `RequestReceived`, `ResponseReceived` and `DataReceived`
says whether that event ended the peer's direction; trailers always do.

## Send informational and final responses

```python
--8<-- "examples/python/message_lifecycle.py:response"
```

`send_informational_response()` sends a `1xx` response, here `103 Early
Hints`, and can be called any number of times before `send_response()` sends
the final one. The server then sends its body and ends its side with
trailers, as the client did.

## Read the response

```python
--8<-- "examples/python/message_lifecycle.py:client"
```

The client receives one `InformationalResponseReceived` per `1xx` response,
then one `ResponseReceived` for the final response. An informational response
does not complete the request; the client keeps waiting. Trailers arrive as
`TrailersReceived`, which is metadata after the body, not another response.

The client publishes the result only at `StreamClosed`, after checking that
the stream closed without an error, as in the previous tutorial.

## End or cancel a stream

```python
--8<-- "examples/python/message_lifecycle.py:cancel"
```

The second request leaves its body open, then `end_stream()` ends it without
sending more data. The server cancels the stream with
`reset_stream(stream_id, ErrorCode.CANCEL)`, which sends RST_STREAM. The
client receives `StreamReset` and then `StreamClosed`; other streams and the
connection carry on. Reset a stream when one exchange cannot or need not
continue; a failure of the whole connection is handled differently, as
[Handle errors and shutdown](../guides/errors-and-shutdown.md) explains.

!!! note
    HPACK can store header fields in a dynamic table shared by the whole
    connection. Pass a sensitive field, such as `authorization`, as
    `NeverIndexedHeader(name, value)` instead of a pair: HPACK then encodes it
    as never indexed, so it stays out of that table, and intermediaries must
    forward it the same way
    ([RFC 7541 §7.1.3](https://www.rfc-editor.org/rfc/rfc7541#section-7.1.3)).
    This controls compression, not confidentiality: TLS still protects the
    bytes.

## Recap

- Leave `end_stream` off to send a body; end each direction once, with the
  call that sends its last part.
- Bodies arrive as `DataReceived` chunks, trailers as `TrailersReceived`, and
  `1xx` responses as `InformationalResponseReceived` before the final
  `ResponseReceived`.
- `reset_stream()` cancels one stream; the peer sees `StreamReset`, then
  `StreamClosed`.

## Next steps

- [Drive an asyncio client](../guides/client.md) and
  [Serve with asyncio](../guides/server.md) run these exchanges over TLS.
- [Manage flow control and backpressure](../guides/flow-control.md) for
  bodies too large to queue at once.
- The [connection reference](../reference/connection.md) for every
  `send_*()` method.
