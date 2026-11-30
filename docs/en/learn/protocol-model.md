---
title: The protocol model
description: Run two requests on one HTTP/2 connection to see how streams, events and output fit together, and what your program owns.
---

# Understand the protocol model

By the end of this tutorial you will have a client that opens two requests on
one connection and a server that answers them in the opposite order. Along the
way you will see the interface ngh2 gives your program, how events from
different requests share one connection, and which jobs stay with your code.

## Before you start

- Complete [Your first exchange](first-exchange.md). This tutorial works in
  the same `h2-tour` directory.

## Run two requests

Save this program as `multiplexed_round_trip.py` in `h2-tour`:

```python title="multiplexed_round_trip.py"
--8<-- "examples/python/multiplexed_round_trip.py"
```

Run it:

```console
python multiplexed_round_trip.py
```

It prints:

```text
client opened /slow on stream 1
client opened /fast on stream 3
client completed /fast: response for /fast
client completed /slow: response for /slow
```

`transfer()` and `handshake()` do what the first tutorial showed. The next
section describes the interface the program uses; the three after it explain
the program in parts, with code copied from `multiplexed_round_trip.py`, so
there is nothing more to type.

## Two inputs, two outputs

Everything that reaches ngh2 is a method call, and everything that leaves it
is a return value:

| Your program passes in | ngh2 hands back |
| --- | --- |
| bytes read from the transport: `receive_data(data)` | what happened: `events()` |
| application actions: `send_request()`, `send_data()`, `reset_stream()`, … | bytes to write: `data_to_send()` |

Both inputs can produce both outputs. Received bytes can queue output, such as
the acknowledgement of a SETTINGS or PING frame, and serializing output can
produce events, such as `StreamClosed` for a stream whose last frame just left.
So after every input, a driver drains `events()` and `data_to_send()`:

```mermaid
sequenceDiagram
    participant T as Transport
    participant D as Your driver
    participant C as Connection
    T->>D: bytes
    D->>C: receive_data(data)
    D->>C: events()
    C-->>D: events
    Note over D: react: send_response(), send_data(), …
    D->>C: data_to_send()
    C-->>D: bytes
    D->>T: write bytes
    D->>C: events()
    C-->>D: events produced while serializing
```

A successful `send_*()` call means the connection accepted the operation. It
does not mean the next `data_to_send()` contains all of its bytes: other
streams and flow control decide when DATA can leave.

## Open two streams

```python
--8<-- "examples/python/multiplexed_round_trip.py:requests"
```

Each `send_request()` opens a new stream and returns its ID. One HTTP/2
connection carries many streams at once, one per request and its response.
Client streams take increasing odd IDs, 1 and 3 here; streams a server opens
for push take even IDs; an ID is never reused on a connection
([RFC 9113 §5.1.1](https://www.rfc-editor.org/rfc/rfc9113#section-5.1.1)).

The client keeps its own record, `paths_by_stream`, keyed by the stream ID.
That ID is the only thing that ties a later event to the request it belongs
to.

## Answer in any order

```python
--8<-- "examples/python/multiplexed_round_trip.py:responses"
```

The server answers `/fast` before `/slow`. Responses do not have to complete
in the order the requests were sent: each one travels on its own stream, and
frames of different streams can interleave on the connection.

## Route events by stream ID

```python
--8<-- "examples/python/multiplexed_round_trip.py:events"
```

Events from every stream arrive in one list from `events()`. The client uses
`event.stream_id` to find the state each one belongs to:

- `ResponseReceived` starts a response.
- `DataReceived` carries one DATA frame of its body. A body can arrive in any
  number of these events, so the client appends each chunk.
- `StreamClosed` ends the stream. It is the last event a stream gets, so it
  is where per-stream state is released. When the whole connection ends
  first, `ConnectionClosed` ends every stream still open instead.

`StreamClosed` also says whether the stream ended well. `error_code` is the
HTTP/2 error code that ended it, `NO_ERROR` for a normal close. `local_error`
is an exception when an operation this side had already queued could not be
carried out, and `None` otherwise. Only a stream with neither publishes a
successful response.

Some frames belong to the whole connection rather than to a stream: SETTINGS,
PING and GOAWAY. Their events carry no stream ID; handle them in the code that
owns the connection, not in a per-request handler.

## Who owns what

| ngh2 owns | Your program owns |
| --- | --- |
| connection and stream state | creating and closing the transport |
| framing and HPACK | TLS, certificate checks and ALPN |
| protocol validation | the event loop, threads and tasks |
| HTTP/2 flow-control windows | write buffering and backpressure on the transport |
| the queue of body data it has accepted | how much body you produce, routing, retries and timeouts |
| events | what to do about them |

Drive each `Connection` from one thread or task at a time, in protocol order.
Separate connections can run concurrently.

Before the first byte reaches ngh2, the transport decides that HTTP/2 is
spoken at all. Over TLS, both sides agree on the ALPN protocol `h2`
([RFC 9113 §3.2](https://www.rfc-editor.org/rfc/rfc9113#section-3.2)); over
cleartext TCP, a client that knows the server speaks HTTP/2 starts directly
([§3.3](https://www.rfc-editor.org/rfc/rfc9113#section-3.3)). The HTTP/1.1
Upgrade to `h2c` is deprecated
([§3.1](https://www.rfc-editor.org/rfc/rfc9113#section-3.1)); ngh2 supports
it for compatibility, as [h2c and extended CONNECT](../features/h2c-and-connect.md)
shows.

## Recap

- A driver passes bytes in with `receive_data()`, then drains `events()` and
  `data_to_send()` after every input.
- One connection carries many streams; route every stream event by
  `event.stream_id`.
- `StreamClosed` is the last event of a stream: check `local_error` and
  `error_code`, then release the stream's state. `ConnectionClosed` ends any
  stream still open.

## Next steps

- [Complete an HTTP message](message-lifecycle.md) adds request bodies,
  trailers, informational responses and cancellation.
- [Drive an asyncio client](../guides/client.md) replaces `transfer()` with a
  TLS connection.
- The [events reference](../reference/events.md) for every event class.
