---
title: Flow control and backpressure
description: Bound the body you queue, release HTTP/2 receive capacity only after consuming data, and respect transport backpressure.
---

# Manage flow control and backpressure

HTTP/2 flow control limits how much DATA is in flight on the wire
([RFC 9113 §5.2](https://www.rfc-editor.org/rfc/rfc9113#section-5.2)). It
does not limit how much body your program hands to ngh2, or how much the
transport buffers after ngh2 hands it bytes. Each of these three places needs
its own control:

| Where data waits | What builds up | Control |
| --- | --- | --- |
| between your body producer and ngh2 | body accepted by `send_data()` but not yet framed | bounded chunks and `queued_body_size()` |
| inside the HTTP/2 connection | DATA waiting for the peer's window | keep reading, so the peer's WINDOW_UPDATE frames arrive |
| between ngh2 and the transport | bytes from `data_to_send()` not yet on the socket | the runtime's `drain()`, writable callback or equivalent |

## Run the example

The example uploads 70,000 bytes to a server that releases receive capacity by
hand. Save it as `manual_flow_control.py`:

```python title="manual_flow_control.py"
--8<-- "examples/python/manual_flow_control.py"
```

Run it:

```console
python manual_flow_control.py
```

It prints:

```text
application consumed 65,535 bytes; 4,465 remain queued
application consumed 70,000 bytes; 0 remain queued
upload complete: 70,000 bytes
```

## Queue one bounded chunk at a time

```python
--8<-- "examples/python/manual_flow_control.py:send"
```

`queued_body_size(stream_id)` counts the body bytes still waiting in ngh2's
queue for that stream. Zero means the previous chunk has been taken for
framing, so the producer can hand over the next one. It does not mean the data
has reached the socket or the peer.

The count leaves out body already being framed, bytes returned by
`data_to_send()`, transport buffers, header sections, control frames and
trailers: it is a watermark for the producer, not a measure of bytes sent or
memory used. Keep each chunk bounded, so the data being framed is bounded too.

In the example, the server holds back its WINDOW_UPDATE frames, so the fourth
chunk exhausts the initial stream window of 65,535 bytes and 4,465 bytes stay
queued. Do not use the remote window as admission control instead: it is a
snapshot of the peer's capacity, which the connection window shares among all
streams, not capacity reserved for your next `send_data()`.

A driver that serves many streams can allow a deeper queue under one limit
for the whole connection. `queued_body_size()` without a stream ID counts all
of them; check it at the driver's normal points, such as after
`data_to_send()`:

```python
if connection.queued_body_size() >= HIGH_WATER_MARK:
    pause_body_producers()

outgoing = connection.data_to_send()
if outgoing:
    transport.write(outgoing)

if connection.queued_body_size() <= LOW_WATER_MARK:
    resume_body_producers()
```

Choose both limits from the number of concurrent streams and the memory you
allow per connection, and keep submitting bounded chunks.

## Release receive capacity after consuming data

By default, `Configuration(auto_window_update=True)`, ngh2 sends WINDOW_UPDATE
frames as it processes received DATA. That suits a program that consumes body
events promptly into bounded queues of its own. When the consumer's pace must
decide how much more the peer may send, turn automatic updates off:

```python
--8<-- "examples/python/manual_flow_control.py:config"
```

Then, for each `DataReceived` event, call `consume_received_data()` once the
application has taken the data, with exactly `len(event.data)`:

```python
--8<-- "examples/python/manual_flow_control.py:consume"
```

ngh2 accounts for frame padding itself; do not add it, and do not report the
same data twice. When the server's updates reach the client, the queued tail
can leave:

```python
--8<-- "examples/python/manual_flow_control.py:release"
```

## Change the advertised receive window

`set_local_window_size()` sets an absolute target for how much DATA this side
accepts, for the connection or for one stream:

```python
# The whole connection.
connection.set_local_window_size(1_048_576)

# One stream. Both limits apply to its DATA.
connection.set_local_window_size(262_144, stream_id=stream_id)
```

Raising a target queues WINDOW_UPDATE as needed; lowering one takes effect
gradually as data already received drains. The call does not report data as
consumed: with automatic updates off, keep calling
`consume_received_data()` for each chunk.

## Send large bodies in larger frames

Each DATA frame becomes one `DataReceived` event and one round of framing
work. A sender's frames are no larger than both its
`Configuration.max_send_data_frame_size`, 64 KiB by default, and the
receiver's `SETTINGS_MAX_FRAME_SIZE`, which starts at 16 KiB
([RFC 9113 §6.5.2](https://www.rfc-editor.org/rfc/rfc9113#section-6.5.2)).
Raise both when two endpoints move large bodies:

```python
# Receiver: allow frames up to 1 MiB.
connection.initiate_connection({ngh2.Setting.MAX_FRAME_SIZE: 1_048_576})

# Sender: use up to 1 MiB of what the peer allows.
config = ngh2.Configuration(max_send_data_frame_size=1_048_576)
```

Raise the receive windows with `set_local_window_size()` as well, since they
still bound the data in flight. Larger frames mean less work per byte but
interleave concurrent streams more coarsely. While a frame arrives, the
receiver holds one buffer per connection, sized to the frame. A frame that
does not fit the receive windows closes the connection with
`FLOW_CONTROL_ERROR` before any of it is buffered.

## Keep reading while a sender is blocked

When the peer's window reaches zero, `data_to_send()` leaves body queued. Keep
reading and passing input to `receive_data()`: the peer's WINDOW_UPDATE is what
lets more DATA leave. After `WindowUpdated`, call `data_to_send()` again, then
resume blocked producers according to your queue limits. Control frames and
other streams keep moving in the meantime.
