---
title: Server push
description: Send a push promise, receive a pushed response, refuse unwanted pushes, and handle a promise that becomes invalid.
---

# Use server push

Server push lets a server predict a request and send its response on a new
stream before the client asks
([RFC 9113 §8.4](https://www.rfc-editor.org/rfc/rfc9113#section-8.4)). It is
optional: a client can disable it, refuse single pushes, or ignore it. Use it
only where you have evidence that the prediction helps.

## Run the example

Save this program as `server_push.py`:

```python title="server_push.py"
--8<-- "examples/python/server_push.py"
```

Run it:

```console
python server_push.py
```

It prints:

```text
client accepted push 2 for /style.css
pushed response body: b'body {}'
disabled push reported as PushDisabledError
```

## Promise and send a pushed response

```python
--8<-- "examples/python/server_push.py:promise"
```

`send_push_promise(parent_stream_id, headers)` takes the request the server
predicts and returns the ID of the promised stream, an even number. The
server sends the pushed response on that ID, like any other response.

## Receive a push

```python
--8<-- "examples/python/server_push.py:receive"
```

The client receives `PushedStreamReceived` with two IDs: `stream_id`, the
request the promise belongs to, and `promised_stream_id`, the new stream that
carries the pushed response. Create state for the promised stream before its
DATA arrives. To refuse a push, call
`reset_stream(event.promised_stream_id, ErrorCode.CANCEL)`.

## Handle push disabled later

```python
--8<-- "examples/python/server_push.py:disabled"
```

A client turns push off with `SETTINGS_ENABLE_PUSH` 0, in its first settings
or later. A stream ID from `send_push_promise()` does not guarantee the
promise is sent: if the peer disables push before the promise leaves, the
promised stream closes with `StreamClosed(local_error=PushDisabledError(...))`.
Treat that as a failed optional operation; other streams are unaffected, and
the promised response should not be sent.
