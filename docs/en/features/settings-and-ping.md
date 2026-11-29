---
title: SETTINGS, PING and state
description: Change HTTP/2 settings, use PING acknowledgements, read connection state, and limit output to what the transport accepts.
---

# Control and inspect a connection

SETTINGS changes how the peer treats one connection. PING carries eight bytes
to the peer and back. Query properties show the connection's protocol state to
its driver; they do not replace transport readiness or application policy.

## Run the example

Save this program as `connection_controls.py`:

```python title="connection_controls.py"
--8<-- "examples/python/connection_controls.py"
```

Run it:

```console
python connection_controls.py
```

It prints:

```text
client role=client next_stream=1 read=True write=False
connection windows local=65535 remote=65535
server received max frame size 32768
server received PING b'health01'
client settings acknowledged at 32768
client received PING acknowledgement b'health01'
server effective peer setting 32768
```

## Configuration is local, SETTINGS go to the peer

`Configuration` sets this side's behavior and resource limits, such as header
storage and automatic WINDOW_UPDATE. It is fixed when the `Connection` is
created.

SETTINGS parameters are sent to the peer
([RFC 9113 §6.5](https://www.rfc-editor.org/rfc/rfc9113#section-6.5)):

```python
--8<-- "examples/python/connection_controls.py:settings"
```

- Pass the first settings to `initiate_connection()`, and later changes to
  `update_settings()`.
- Read the values the peer sent from `remote_settings`.
- Read your own values from `local_settings`; they change once the peer
  acknowledges them, at `SettingsAcknowledged`.

ngh2 queues SETTINGS and PING acknowledgements by itself, but your transport
still has to carry them.

## Give PING a purpose

`send_ping()` takes exactly eight bytes of your choosing. The peer echoes
them, and `PingAcknowledged` returns the echo. Use the payload to match a
probe to its timer: ngh2 keeps no clock, and deciding that an unresponsive
connection is dead stays with your program.

## Read connection state

```python
--8<-- "examples/python/connection_controls.py:queries"
```

| Property or method | What it answers | What it does not do |
| --- | --- | --- |
| `role`, `config` | this side's role and configuration, fixed at creation | change a live connection |
| `want_read`, `want_write` | whether protocol processing can still make progress | report whether the socket is readable or writable |
| `next_stream_id` | the ID the next local stream will get | reserve it; use the ID that `send_request()` or `send_push_promise()` returns |
| `can_send_request` | whether a client may open a request now | guarantee the next call; still handle `ConnectionClosingError` |
| `queued_body_size()` | body still waiting in ngh2's queue | report framing, transport or delivery progress; see [flow control](../guides/flow-control.md) |
| `remote_window_size()` | how much DATA the peer accepts now | reserve capacity for a producer |
| `local_window_size()` | how much more DATA this side accepts | measure your application's own queues |
| `local_settings`, `remote_settings` | acknowledged local settings and the peer's settings | describe application policy |

Window queries for a stream raise `StreamUnavailableError` once the stream is
no longer tracked.

## Limit output to what the transport accepts

`data_to_send(amount)` returns at most `amount` bytes; the next call continues
where it stopped:

```python
--8<-- "examples/python/connection_controls.py:chunked"
```

An empty result can also mean DATA is waiting for flow control. Keep reading
the peer's input so its WINDOW_UPDATE and other control frames get through.
