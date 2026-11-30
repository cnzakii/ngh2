---
title: Handle events
description: Every ngh2 event, its scope, and the action that usually follows it.
---

# Handle events

ngh2 reports protocol progress as immutable events. Drain `events()` after
`receive_data()`, after `data_to_send()`, and after `initiate_upgrade()`.
Route stream events by stream ID, and handle connection events in the code
that owns the `Connection`.

## Keep the driver cycle

```python
connection.receive_data(incoming)
handle_events(connection.events())

outgoing = connection.data_to_send()
if outgoing:
    transport.write(outgoing)
handle_events(connection.events())
```

Write the returned bytes before handling the second batch: `ConnectionClosed`
can come with the connection's final GOAWAY bytes. That batch can also finish
a stream, or report that an operation accepted earlier can no longer
complete.

Every event class supports `match` on its fields, in the order of its
`__match_args__`:

```python
match event:
    case ngh2.DataReceived(stream_id, data, end_stream):
        ...
    case ngh2.StreamClosed(stream_id, error_code, local_error):
        ...
```

## Stream events

| Event | What it means | Usual action |
| --- | --- | --- |
| `RequestReceived` | a complete request header section | find or create the stream's state, apply application policy, route the request |
| `ResponseReceived` | a complete final response header section | record status and fields; keep waiting for the stream to close |
| `InformationalResponseReceived` | a `1xx` response before the final one | forward or record it; the request is not complete |
| `TrailersReceived` | trailer fields after the body | attach them to the stream's result; keep waiting for the stream to close |
| `PushedStreamReceived` | the server reserved `promised_stream_id` for a predicted request | prepare state for the promised stream, or refuse it with `reset_stream(..., CANCEL)` |
| `DataReceived` | one DATA frame of a body | deliver or buffer the chunk; with manual flow control, report it consumed afterwards |
| `StreamReset` | the peer ended one stream with RST_STREAM | fail or cancel that stream; others keep running |
| `StreamClosed` | the stream ended | publish its result or failure and release its state, exactly once |

`end_stream` on request, response and data events describes the peer's
sending direction. `StreamClosed` is the last event of a stream, however the
stream ends, unless the connection ends first: then `ConnectionClosed` ends
every stream still open, with no `StreamClosed` for each. Read its fields
together:

```python
if isinstance(event, ngh2.StreamClosed):
    if event.local_error is not None:
        fail_stream(event.stream_id, event.local_error)
    elif event.error_code != ngh2.ErrorCode.NO_ERROR:
        fail_stream(event.stream_id, event.error_code)
    else:
        finish_stream(event.stream_id)
```

`local_error` is set only when an operation this side queued earlier fails
while output is produced; otherwise it is `None`. `error_code` is the HTTP/2
error code that ended the stream, `NO_ERROR` for a normal close. A reset by the
peer arrives first as `StreamReset`, then as `StreamClosed`.

For example, if the peer's new settings invalidate a queued push promise, the
promised stream closes with `local_error=PushDisabledError(...)`. Fail that
optional push; its parent and sibling streams keep running.

## Connection events

| Event | What it means | Usual action |
| --- | --- | --- |
| `SettingsReceived` | the peer sent new settings | adjust policy from `remote_settings`; the acknowledgement is automatic |
| `SettingsAcknowledged` | the peer acknowledged the oldest pending local SETTINGS | treat those local settings as active; read `local_settings` if needed |
| `PingReceived` | the peer sent a PING | nothing: ngh2 queues the acknowledgement |
| `PingAcknowledged` | the peer echoed an eight-byte PING payload | match the payload to your timer or health check |
| `WindowUpdated` | WINDOW_UPDATE raised a stream's or the connection's send window | call `data_to_send()`, then resume producers under your [queue limits](flow-control.md) |
| `GoAwayReceived` | the peer started or finished shutting the connection down | open no new streams; use a new connection, and retry only requests it did not process |
| `ConnectionClosed` | the connection needs no more input and has no more output | after writing the bytes from the same `data_to_send()`, close the transport and release the connection |
| `AltSvcReceived` | an alternative-service advertisement arrived | use it only if the client implements Alt-Svc and authenticates the alternative |
| `OriginReceived` | the server advertised its origin set | ignore it without authenticated TLS; otherwise use it for connection reuse after certificate checks |
| `PriorityUpdateReceived` | a client sent an RFC 9218 priority signal | read the priority already applied, or override it with `set_stream_priority()` |

Settings ngh2 does not know stay integer keys in `SettingsReceived.settings`.
Ignore them unless your application implements the extension that defines
them.

`ConnectionClosed` describes protocol state, not the socket. The transport can
reach end of file first, and after a peer's GOAWAY, accepted streams can keep
running until they finish. Close the transport when your shutdown policy and
the remaining streams allow it.
