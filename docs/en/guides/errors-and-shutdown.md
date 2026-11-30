---
title: Errors and shutdown
description: Tell exceptions from peer events, recover at the right scope, bound untrusted input, and shut a connection down gracefully.
---

# Handle errors and shutdown

Recovery depends on what failed and when, not only on the name of an
exception. ngh2 raises a Python exception when it rejects a call. Once it has
accepted a stream operation, what happens to it later is reported through
that stream's events.

## Recover at the right scope

| Situation | What you get | What still works |
| --- | --- | --- |
| an argument or operation is rejected before it is queued | an exception such as `TypeError`, `ValueError` or an `NGH2Error` subclass | the connection, unless the exception says otherwise |
| peer input cannot be processed safely, or exceeds a limit that fails the connection | `ConnectionProtocolError` or `DenialOfServiceError` from `receive_data()` | nothing: the connection has failed; close its transport |
| a connection-level protocol error ends in a final GOAWAY | `ConnectionClosed` once output is produced | nothing: write the final output, then close the transport |
| one stream cannot take an operation | `StreamStateError` or a subclass | other streams and the connection |
| the peer resets one stream | `StreamReset`, then `StreamClosed` | other streams and the connection |
| an operation accepted earlier cannot complete | `StreamClosed.local_error` | other streams and the connection, normally |
| a malformed message from the peer causes a stream error | `StreamClosed` with an `error_code` other than `NO_ERROR` | other streams and the connection |
| the peer starts shutting the connection down | `GoAwayReceived` | streams already in flight, but no new ones |

After a fatal error from `receive_data()`, every later protocol call raises
`ConnectionStateError`. Do not reuse that object for a new transport.

## Tell local misuse from protocol violations

State errors reject a call that does not fit the role or the current state of
the connection or stream. Protocol errors report a broken HTTP/2 rule, usually
by the peer:

| Exception | Usual meaning | Next step |
| --- | --- | --- |
| `NGH2Error` | base class of ngh2's errors | catch it only where one fallback serves every case |
| `ConnectionStateError` | the call came too early, too late, for the wrong role, or after the connection failed | fix the order of calls; after a fatal receive error, close the transport and discard the object |
| `ConnectionClosingError` | GOAWAY or shutdown forbids a new request | send it on a new connection |
| `NoAvailableStreamIDError` | no stream ID is left for a push promise; a request gets `ConnectionClosingError` instead | let the connection drain and open a new one |
| `StreamStateError` | the call does not fit the stream's message state | fix or fail that stream; others carry on |
| `StreamUnavailableError` | the stream no longer exists or cannot take the call, or its request or push promise is still queued | for a closed stream, stop its work and release its state; a queued stream opens once `data_to_send()` sends its headers |
| `PushDisabledError` | the peer's settings invalidated an accepted push promise | drop the promised stream; its parent carries on |
| `ProtocolError` | base class of HTTP/2 rule violations | inspect the subclass |
| `ConnectionProtocolError` | peer input broke HTTP/2 at connection scope | close the failed connection |
| `DenialOfServiceError` | peer input exceeded a configured limit | close the transport; do not replay the bytes into a more lenient connection |
| `StreamProtocolError` | an accepted stream operation broke a rule when it was sent; reported as `StreamClosed.local_error` | fail that stream; others carry on |
| `InternalError` | the protocol engine failed unexpectedly | close the transport and discard the connection |

`TypeError`, `ValueError`, `BufferError` and `MemoryError` keep their usual
Python meaning, documented on each method that raises them.

## Bound untrusted input

Choose a `Configuration` before accepting the peer's bytes. The defaults
already limit decoded header size and count, CONTINUATION frames, SETTINGS
entries, pending acknowledgements, reserved push streams and the rate of
suspicious control frames:

```python
config = ngh2.Configuration(
    max_inbound_header_list_size=32_768,
    max_inbound_header_count=256,
)
connection = ngh2.Connection(ngh2.Role.SERVER, config)
```

Set the limits from the traffic the endpoint expects. Exceeding a limit
ends the connection in one of three ways:

| Limit | Result |
| --- | --- |
| decoded header size or count, CONTINUATION frames, pending acknowledgements | `DenialOfServiceError` from `receive_data()`; the connection has failed |
| SETTINGS entries, rate of RST_STREAM or suspicious frames | `ConnectionClosed` with `ENHANCE_YOUR_CALM` or `INTERNAL_ERROR` after GOAWAY is written |
| reserved push streams | the excess promised stream is reset with `CANCEL`; the connection carries on |

## Reset one stream

`ErrorCode` holds the codes carried by RST_STREAM and GOAWAY frames
([RFC 9113 §7](https://www.rfc-editor.org/rfc/rfc9113#section-7)). Events
report known codes as `ErrorCode` members and extension codes as plain
integers. To cancel one request without closing the connection:

```python
connection.reset_stream(stream_id, ngh2.ErrorCode.CANCEL)
```

The peer receives `StreamReset`; both sides then receive `StreamClosed`.
Header sections, body and trailers still queued for the stream are discarded.
Write the output of `data_to_send()` before the next `receive_data()`: until
RST_STREAM is sent, libnghttp2 still counts the stream against
`MAX_CONCURRENT_STREAMS`, and a peer that ended the stream and opened another
in the meantime fails the connection with `PROTOCOL_ERROR`.

A server that has queued a complete response but does not need the rest of
the request body can stop the body without discarding the response:

```python
connection.reset_stream(stream_id, ngh2.ErrorCode.NO_ERROR, after_end_stream=True)
```

The response is sent first, then RST_STREAM
([RFC 9113 §8.1](https://www.rfc-editor.org/rfc/rfc9113#section-8.1)). If the
client finishes its request before the response leaves, the stream closes
normally instead.

ngh2 also rejects invalid HTTP fields from the peer instead of passing them
on. A malformed request or response produces no message event: ngh2 queues
RST_STREAM, and `StreamClosed.error_code` reports the error once output is
produced.

## Shut a server down gracefully

The example stops a connection in two steps while a request is still in
flight. Save it as `graceful_shutdown.py`:

```python title="graceful_shutdown.py"
--8<-- "examples/python/graceful_shutdown.py"
```

Run it:

```console
python graceful_shutdown.py
```

It prints:

```text
server stopped new streams after GOAWAY 2147483647
client can open another request: False
final GOAWAY covers streams through 1
in-flight stream 1 completed
```

```python
--8<-- "examples/python/graceful_shutdown.py:notice"
```

`send_shutdown_notice()` sends a first GOAWAY with the largest possible stream
ID. It tells the client to stop opening streams without excluding a request
that crossed the notice on the wire.

```python
--8<-- "examples/python/graceful_shutdown.py:goaway"
```

`send_goaway()` then names the last client stream the server may process.
In a real server, wait at least one round-trip time between the two, as
[RFC 9113 §6.8](https://www.rfc-editor.org/rfc/rfc9113#section-6.8) advises.

```python
--8<-- "examples/python/graceful_shutdown.py:finish"
```

GOAWAY does not cancel accepted streams: the server finishes them, and closes
the transport once `ConnectionClosed` arrives.

`terminate_connection()` is the immediate path: it queues a final GOAWAY,
stops processing and discards frames still queued for every stream. Write the
output it produces, handle `ConnectionClosed`, then close the transport. Use it
for a connection that cannot recover, or once your shutdown policy allows no
more stream work.

## Retry only what was not processed

`GoAwayReceived.last_stream_id` is the highest stream this side opened that
the peer might have processed. Streams above it were not processed and can be
retried on a new connection. For streams at or below it, whether a retry is
safe depends on the request, for example whether it is idempotent
([RFC 9113 §8.7](https://www.rfc-editor.org/rfc/rfc9113#section-8.7)). ngh2
leaves the retry policy to you.
