---
title: Overview
description: A fast Sans-I/O HTTP/2 library for Python, powered by libnghttp2.
hide:
  - navigation
  - toc
---

<div class="nq-home" markdown>

<div class="nq-hero" markdown>
<div markdown>

<p class="nq-eyebrow">HTTP/2 · Python</p>

# HTTP/2 for Python, on the I/O you already have

<p class="nq-lede">
ngh2 turns received bytes into events and your calls into bytes to send. Your
code owns the transport, TLS and the event loop; libnghttp2 does the protocol
work.
</p>

<div class="nq-actions" markdown>
[Start the tutorial](learn/first-exchange.md){ .md-button .md-button--primary }
[API reference](reference/index.md){ .md-button }
</div>

<div class="nq-install" markdown>

=== "uv"

    ```console
    uv add ngh2
    ```

=== "pip"

    ```console
    pip install ngh2
    ```

</div>

</div>

<figure class="nq-figure">
<svg viewBox="0 0 520 214" role="img" aria-labelledby="sansio-title sansio-desc" xmlns="http://www.w3.org/2000/svg">
  <title id="sansio-title">The Sans-I/O boundary</title>
  <desc id="sansio-desc">Your program passes the bytes it reads to ngh2; ngh2 returns bytes to write and events.</desc>
  <rect class="box" x="2" y="8" width="178" height="198" rx="12"/>
  <text class="title" x="22" y="42">Your program</text>
  <text class="item" x="22" y="78">TCP socket</text>
  <text class="item" x="22" y="104">TLS and ALPN</text>
  <text class="item" x="22" y="130">event loop</text>
  <text class="item" x="22" y="156">application logic</text>
  <rect class="core" x="340" y="8" width="178" height="198" rx="12"/>
  <text class="core-title" x="360" y="42">ngh2</text>
  <text class="item" x="360" y="78">HTTP/2 connections</text>
  <text class="item" x="360" y="104">streams · HPACK</text>
  <text class="item" x="360" y="130">flow control</text>
  <text class="item" x="360" y="156">libnghttp2</text>
  <path class="flow" d="M188 86 H326"/>
  <path class="flow-head" d="M334 86 l-10 -5 v10 z"/>
  <text class="label" x="261" y="74" text-anchor="middle">bytes received</text>
  <path class="flow" d="M332 134 H194"/>
  <path class="flow-head" d="M186 134 l10 -5 v10 z"/>
  <text class="label" x="261" y="156" text-anchor="middle">bytes to send, events</text>
</svg>
<figcaption>ngh2 never opens a socket: you pass in the bytes you read, and write the bytes that come out.</figcaption>
</figure>

</div>

## Why ngh2

<div class="nq-cards" markdown>
<div class="nq-card" markdown>
<span class="nq-stat">14–30×</span>

### Fast

Connection setup, bulk transfer and requests run
[14–30× faster](https://github.com/cnzakii/ngh2#performance) than with
the pure-Python [h2](https://h2.readthedocs.io/).
</div>
<div class="nq-card" markdown>
<span class="nq-stat">nghttp2</span>

### Built on a proven engine

Framing, HPACK, flow control and protocol validation come from
[libnghttp2](https://nghttp2.org/), which also provides HTTP/2 in
[curl](https://curl.se/docs/libs.html),
[Node.js](https://github.com/nodejs/node/blob/main/doc/contributing/maintaining/maintaining-http.md)
and [Apache httpd](https://httpd.apache.org/docs/2.4/mod/mod_http2.html).
</div>
<div class="nq-card" markdown>
<span class="nq-stat">.pyi</span>

### Pythonic and typed

Immutable events with readable `repr()` and `match` support, Python
exceptions, and precise stubs for editors and type checkers.
</div>
<div class="nq-card" markdown>
<span class="nq-stat">sans-I/O</span>

### Fits any runtime

ngh2 never opens sockets or starts an event loop, so the same code runs on
asyncio, threads, Trio, or in-memory tests.
</div>
</div>

## Sister libraries

ngh2 has two siblings from the same author: Sans-I/O libraries for the other
HTTP versions, built the same way.

<!-- Each library publishes its logo at docs/overrides/assets/brand/<name>-logo.svg. -->
<div class="nq-family">
<a href="https://h11r.readthedocs.io/"><img src="https://raw.githubusercontent.com/cnzakii/h11r/main/docs/overrides/assets/brand/h11r-logo.svg" alt=""><strong>h11r</strong><span>HTTP/1.1, Rust core</span></a>
<a href="./" aria-current="page"><img src="assets/brand/ngh2-logo.svg" alt=""><strong>ngh2</strong><span>HTTP/2, on nghttp2</span></a>
<a href="https://ngquic.readthedocs.io/"><img src="https://raw.githubusercontent.com/cnzakii/ngquic/main/docs/overrides/assets/brand/ngquic-logo.svg" alt=""><strong>ngquic</strong><span>QUIC and HTTP/3, on ngtcp2</span></a>
</div>

</div>
