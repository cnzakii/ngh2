---
title: Priorities
description: Negotiate RFC 9218 extensible priorities, receive PRIORITY_UPDATE, and apply server scheduling.
---

# Apply RFC 9218 priorities

A priority is a hint for scheduling concurrent responses
([RFC 9218](https://www.rfc-editor.org/rfc/rfc9218)). Urgency runs from `0`,
the highest, to `7`, the lowest; `incremental` says the client can use a
response before all of it has arrived. Correctness must never depend on the
order in which responses are sent.

## Run the example

Save this program as `priorities.py`:

```python title="priorities.py"
--8<-- "examples/python/priorities.py"
```

Run it:

```console
python priorities.py
```

It prints:

```text
server received priority update b'u=1, i' for stream 1
server scheduling priority: urgency=1 incremental=True
```

## Negotiate before applying

```python
--8<-- "examples/python/priorities.py:settings"
```

Both sides send `SETTINGS_NO_RFC7540_PRIORITIES` 1 in their first SETTINGS
frame, and cannot change it later
([RFC 9218 §2.1](https://www.rfc-editor.org/rfc/rfc9218#section-2.1)).
On a client, `send_priority_update()` returns `False` once it knows the server
did not send the setting. On a server, `set_stream_priority()` returns `False`
unless the server sent the setting itself. Always check these results.

## Send and receive a priority update

```python
--8<-- "examples/python/priorities.py:update"
```

The client sends the Priority field value as raw bytes, here `u=1, i`. When
the server's `receive_data()` processes the PRIORITY_UPDATE frame, ngh2
parses the value and updates the stream's scheduling priority.
`PriorityUpdateReceived` still carries the raw value for inspection or your
own policy.

```python
--8<-- "examples/python/priorities.py:applied"
```

`get_stream_priority()` returns the priority applied. To schedule by your own
policy instead, pass a `Priority` to `set_stream_priority()`, with
`ignore_client_signal=True` when later client updates must not override it.
Signals are hints: a server may combine or ignore them, and a client cannot
tell whether the order it asked for was followed.
