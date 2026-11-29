---
title: ALTSVC and ORIGIN
description: Send and receive HTTP/2 ALTSVC and ORIGIN frames, and keep advertisements apart from trust decisions.
---

# Advertise alternative services and origins

ALTSVC and ORIGIN help a client choose connections:

- ALTSVC advertises another protocol, host or port for the same origin
  ([RFC 7838](https://www.rfc-editor.org/rfc/rfc7838)).
- ORIGIN lists the origins the server is willing to serve on the current
  connection ([RFC 8336](https://www.rfc-editor.org/rfc/rfc8336)).

ngh2 carries these values. Connection selection, caching, proxies, DNS and
certificate policy stay with your application.

## Run the example

Save this program as `alternative_services.py`:

```python title="alternative_services.py"
--8<-- "examples/python/alternative_services.py"
```

Run it:

```console
python alternative_services.py
```

It prints:

```text
alternative for https://example.test: h3=":443"; ma=3600
connection origin set: https://example.test, https://cdn.example.test
```

## Send ALTSVC

```python
--8<-- "examples/python/alternative_services.py:altsvc"
```

`send_alt_svc()` takes the raw Alt-Svc field value. On the connection, pass
the `origin` it applies to, as here; with `stream_id` instead, it applies to
that stream's origin.

The client receives `AltSvcReceived` and may ignore it. A client that uses an
alternative parses its freshness and protocol, keeps the original origin, and
authenticates the alternative service for that origin.

## Send ORIGIN

```python
--8<-- "examples/python/alternative_services.py:origins"
```

`OriginReceived.origins` holds the advertised origins as bytes. The frame does
not replace certificate checks, and it is no permission to send unrelated
credentials or bypass a proxy. ORIGIN must be ignored on an `h2c`
connection, and an intermediary must not forward it
([RFC 8336 §2.2](https://www.rfc-editor.org/rfc/rfc8336#section-2.2)). ngh2
does not know whether its transport uses TLS, so the connection owner ignores
`OriginReceived` on `h2c` and on any other unauthenticated transport.
