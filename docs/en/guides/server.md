---
title: Serve with asyncio
description: Accept HTTP/2 over asyncio TLS, give each socket its own server Connection, and respond once a request is complete.
---

# Serve with asyncio

A server runs the same byte and event cycle as [the client](client.md): it
accepts a TLS socket, creates one server `Connection` for it, and answers each
request on its stream. The program below serves `GET /`, answers `404` for
other paths and `405` for other methods; the routing stays small so the
driver stays visible.

## Run the server

Save this program as `asyncio_server.py`:

```python title="asyncio_server.py"
--8<-- "examples/python/asyncio_server.py"
```

Create a self-signed certificate for local testing, valid for one day:

```console
openssl req -x509 -newkey rsa:2048 -nodes -days 1 \
  -subj "/CN=localhost" -keyout key.pem -out cert.pem
```

Start the server with the certificate and its key:

```console
python asyncio_server.py cert.pem key.pem
```

It listens on `https://127.0.0.1:8443/`. From another terminal, request the
page with curl:

```console
curl --http2 --insecure https://127.0.0.1:8443/
```

curl prints:

```text
Hello over HTTP/2
```

`--insecure` accepts the self-signed certificate and is for local testing
only. A deployed server presents a certificate its clients trust.

## Offer h2 with ALPN

```python
--8<-- "examples/python/asyncio_server.py:tls"
```

The server's TLS context offers `h2`. Each connection handler checks
`selected_alpn_protocol()` before it creates any ngh2 state: a client that
chose another protocol is not speaking HTTP/2, and its bytes must not reach
`receive_data()`.

## Give every socket its own connection

```python
--8<-- "examples/python/asyncio_server.py:connection"
```

`asyncio.start_server()` runs one handler coroutine per accepted socket, and
the handler creates one `Connection(Role.SERVER)`. The coroutine is that
connection's only owner: it writes output and waits for `drain()`, handles
events, reads input, and handles events again, in that order. Each client
gets an independent `Connection`; the streams of one client share the one
coroutine that owns its connection.

Writing comes first in each pass so that a `ConnectionClosed` event never
discards the final GOAWAY bytes that came with it.

## Respond once the request is complete

```python
--8<-- "examples/python/asyncio_server.py:events"
```

`RequestReceived` carries the request's header section. A request without a
body is complete when its `end_stream` is true; otherwise the server keeps the
headers by stream ID until `DataReceived` with `end_stream` or
`TrailersReceived` ends the request. A stream that is reset or closed before
that is dropped.

This server ignores request bodies because its responses do not depend on
them. A server that reads bodies processes each `DataReceived` chunk and
enforces its own size limit.

```python
--8<-- "examples/python/asyncio_server.py:respond"
```

The response goes on the request's stream. A response to `HEAD` ends with its
header section; other responses send the body in one `send_data()` call.
These calls only queue the response: the next pass of the driver writes it.

Routing, body limits, timeouts, logging, overload policy and process shutdown
all stay outside the `Connection`, around this driver.

## Next steps

- [Manage flow control and backpressure](flow-control.md) for large bodies.
- [Handle errors and shutdown](errors-and-shutdown.md) for failed connections
  and a graceful two-step GOAWAY.
