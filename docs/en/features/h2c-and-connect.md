---
title: h2c and extended CONNECT
description: Start ngh2 after an HTTP/1.1 h2c Upgrade, and negotiate an RFC 8441 extended CONNECT stream.
---

# Handle h2c and extended CONNECT

These two features solve different problems:

- The `h2c` Upgrade turns an existing cleartext HTTP/1.1 connection into
  HTTP/2.
- Extended CONNECT opens a tunnel for another protocol, such as WebSocket,
  on one stream of an HTTP/2 connection
  ([RFC 8441](https://www.rfc-editor.org/rfc/rfc8441)).

An ordinary HTTPS connection, which agrees on `h2` through ALPN, needs neither.

## Run the example

Save this program as `h2c_and_connect.py`:

```python title="h2c_and_connect.py"
--8<-- "examples/python/h2c_and_connect.py"
```

Run it:

```console
python h2c_and_connect.py
```

It prints:

```text
binary HTTP2-Settings payload: 00030000000a
client received 204 on upgraded stream 1
server received extended CONNECT for websocket on stream 1
```

## Start HTTP/2 after an h2c Upgrade

```python
--8<-- "examples/python/h2c_and_connect.py:upgrade"
```

ngh2 does not parse HTTP/1.1, so your application:

1. creates the binary settings payload with `pack_settings_payload()`;
2. base64url-encodes it into the `HTTP2-Settings` header field;
3. sends or validates the HTTP/1.1 Upgrade exchange;
4. decodes the received header field back to the binary payload;
5. calls `initiate_upgrade()` once the upgrade is accepted.

The client passes the payload it sent. The server passes the client's decoded
payload and can add its own `local_settings`. The HTTP/1.1 request becomes
HTTP/2 stream 1, so the server keeps the request it already parsed and sends
the response on stream 1. Pass `head_request=True` when that request was a
`HEAD`, so the response carries no body.

RFC 9113 deprecates the Upgrade to `h2c`
([§3.1](https://www.rfc-editor.org/rfc/rfc9113#section-3.1)). Keep it in
compatibility code; use ALPN over TLS, or prior knowledge when you control
both endpoints.

## Open an extended CONNECT stream

The server announces support with `SETTINGS_ENABLE_CONNECT_PROTOCOL`:

```python
--8<-- "examples/python/h2c_and_connect.py:connect-setting"
```

Once the client has received that setting, it may send a request with
`:protocol` ([RFC 8441 §3](https://www.rfc-editor.org/rfc/rfc8441#section-3));
a server without support would treat the request as malformed:

```python
--8<-- "examples/python/h2c_and_connect.py:connect-request"
```

After a successful final response, DATA in both directions belongs to the
tunneled protocol. ngh2 still handles HTTP/2 framing and flow control; your
application owns the WebSocket or other protocol, its shutdown and its
timeouts.
