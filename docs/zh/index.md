---
title: 概览
description: 快速的 Sans-I/O HTTP/2 Python 库，基于 libnghttp2。
source_commit: 96c18ac
hide:
  - navigation
  - toc
---

<div class="nq-home" markdown>

<div class="nq-hero" markdown>
<div markdown>

<p class="nq-eyebrow">HTTP/2 · Python</p>

# 在你自己的 I/O 上运行 HTTP/2

<p class="nq-lede">
ngh2 把收到的字节转换为事件，把你的调用转换为待发送的字节。传输层、TLS 和事件循环都由你的代码掌控，协议层的工作交给 libnghttp2。
</p>

<div class="nq-actions" markdown>
[开始教程](learn/first-exchange.md){ .md-button .md-button--primary }
[API 参考](reference/index.md){ .md-button }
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
  <title id="sansio-title">Sans-I/O 的边界</title>
  <desc id="sansio-desc">你的程序把读到的字节交给 ngh2；ngh2 返回待写出的字节和事件。</desc>
  <rect class="box" x="2" y="8" width="178" height="198" rx="12"/>
  <text class="title" x="22" y="42">你的程序</text>
  <text class="item" x="22" y="78">TCP 套接字</text>
  <text class="item" x="22" y="104">TLS 与 ALPN</text>
  <text class="item" x="22" y="130">事件循环</text>
  <text class="item" x="22" y="156">应用逻辑</text>
  <rect class="core" x="340" y="8" width="178" height="198" rx="12"/>
  <text class="core-title" x="360" y="42">ngh2</text>
  <text class="item" x="360" y="78">HTTP/2 连接</text>
  <text class="item" x="360" y="104">流 · HPACK</text>
  <text class="item" x="360" y="130">流量控制</text>
  <text class="item" x="360" y="156">libnghttp2</text>
  <path class="flow" d="M188 86 H326"/>
  <path class="flow-head" d="M334 86 l-10 -5 v10 z"/>
  <text class="label" x="261" y="74" text-anchor="middle">收到的字节</text>
  <path class="flow" d="M332 134 H194"/>
  <path class="flow-head" d="M186 134 l10 -5 v10 z"/>
  <text class="label" x="261" y="156" text-anchor="middle">待发送的字节 + 事件</text>
</svg>
<figcaption>ngh2 从不打开套接字：读到的字节由你传入，产出的字节也由你写出。</figcaption>
</figure>

</div>

## 为什么选择 ngh2 {#why-ngh2}

<div class="nq-cards" markdown>
<div class="nq-card" markdown>
<span class="nq-stat">14–30×</span>

### 高性能 {#fast}

建立连接、大块数据传输和请求处理的速度是纯 Python 实现 [h2](https://h2.readthedocs.io/) 的 [14 倍～30 倍](https://github.com/cnzakii/ngh2#performance)。
</div>
<div class="nq-card" markdown>
<span class="nq-stat">nghttp2</span>

### 基于成熟的协议实现 {#built-on-a-proven-engine}

分帧、HPACK（标头压缩）、流量控制和协议校验都由 [libnghttp2](https://nghttp2.org/) 完成；[curl](https://curl.se/docs/libs.html)、[Node.js](https://github.com/nodejs/node/blob/main/doc/contributing/maintaining/maintaining-http.md) 和 [Apache httpd](https://httpd.apache.org/docs/2.4/mod/mod_http2.html) 的 HTTP/2 支持也来自它。
</div>
<div class="nq-card" markdown>
<span class="nq-stat">.pyi</span>

### 符合 Python 习惯，类型完备 {#pythonic-and-typed}

事件是不可变对象，`repr()` 清晰易读，并支持 `match`；错误以 Python 异常的形式抛出；附带精确的类型存根，编辑器和类型检查器开箱即用。
</div>
<div class="nq-card" markdown>
<span class="nq-stat">sans-I/O</span>

### 不绑定运行时 {#fits-any-runtime}

ngh2 不打开套接字，也不启动事件循环，同一份代码可以用在 asyncio、多线程、Trio 或内存中的测试里。
</div>
</div>

## 姊妹项目 {#sister-libraries}

ngh2 还有两个出自同一作者的姊妹库，都是面向其他 HTTP 版本的 Sans-I/O 库，设计思路一致。

<!-- Each library publishes its logo at docs/overrides/assets/brand/<name>-logo.svg. -->
<div class="nq-family">
<a href="https://h11r.readthedocs.io/zh/"><img src="https://raw.githubusercontent.com/cnzakii/h11r/main/docs/overrides/assets/brand/h11r-logo.svg" alt=""><strong>h11r</strong><span>HTTP/1.1，Rust 内核</span></a>
<a href="./" aria-current="page"><img src="assets/brand/ngh2-logo.svg" alt=""><strong>ngh2</strong><span>HTTP/2，基于 nghttp2</span></a>
<a href="https://ngquic.readthedocs.io/zh/"><img src="https://raw.githubusercontent.com/cnzakii/ngquic/main/docs/overrides/assets/brand/ngquic-logo.svg" alt=""><strong>ngquic</strong><span>QUIC 与 HTTP/3，基于 ngtcp2</span></a>
</div>

</div>
