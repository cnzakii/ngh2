# Simplified Chinese translation guide

This guide adds Simplified Chinese rules to the general process in
[the translation guide](README.md). The pages live in `docs/zh/`; the values
the Chinese site changes are in `zh.toml` beside this file.

Terms follow the RFCs first, then the Simplified Chinese editions of the Python
documentation ([glossary][py], [`ssl`][py-ssl], [`asyncio` transports][py-asyncio],
[`asyncio` streams][py-streams]) and MDN ([translation guide][mdn-guide],
[glossary][mdn-glossary]). Glossary rows without a source are this project's
own convention.

## Write natural Chinese

Translate the meaning, then phrase it the way a Chinese technical writer would.
Do not translate word for word. Accuracy still decides: never add or drop a
fact to make a sentence read better.

- Rebuild the sentence instead of keeping the English order. Put the topic
  first, use short clauses, and drop articles and pronouns that Chinese does
  not need (一个, 它, 其).
- Avoid calques such as 以……的形式到达, 对……进行……, 地道的 X, and 从这里开始
  used for "start with".
- Headings must read as native Chinese headings: a noun phrase or a short
  verb-object phrase. A bare adjective such as 快 for "Fast" is not a heading.

| English | Literal (avoid) | Natural |
|---|---|---|
| If you need to… / Start with | 如果你需要…… / 从这里开始 | 要做的事 / 入口 |
| `send_request()` only queues the request | `send_request()` 仅仅对请求进行排队 | `send_request()` 只把请求放进队列 |
| problems on one stream arrive as `StreamClosed` | 以 `StreamClosed` 事件的形式到达 | 通过 `StreamClosed` 事件告知你 |
| The content is maintained in English | 本页内容以英文维护 | 本页只维护英文版 |
| Fast (heading) | 快 | 性能 |
| Python-native and typed (heading) | 地道的 Python，类型完整 | 符合 Python 习惯，类型完备 |

## Tiers

Each term belongs to one tier. The glossary marks the tier as 译, 注 or 留.

- **译 (translate)**: the Chinese term is established and has one meaning, for
  example 连接, 流, 帧 or 事件. Write the Chinese only.
- **注 (gloss on first use)**: a Chinese term exists, but readers may not
  recognize it. The first use on each page is written as `中文（English）`,
  for example 连接前言（connection preface）, and later uses are Chinese only.
  Count per page, because readers can land on any page. This is MDN's form,
  as in 应用程序接口（API）.
- **留 (keep English)**:
  - API identifiers, always in inline code. `Connection` stays `Connection`
    when it means the class, never 连接.
  - Type names of frames, settings and error codes that the RFCs define,
    such as HEADERS, DATA, SETTINGS, PING, GOAWAY, RST_STREAM, WINDOW_UPDATE,
    PUSH_PROMISE, CONTINUATION, PRIORITY_UPDATE, ALTSVC, ORIGIN,
    SETTINGS_ENABLE_PUSH, NO_ERROR and CANCEL. Add a Chinese class word after
    them, as in GOAWAY 帧 or SETTINGS 参数, and keep or drop backticks as the
    English page does.
  - Acronyms and proper names: HTTP/2, TLS, TCP, ALPN, HPACK, RTT, GIL,
    the protocol identifiers `h2` and `h2c`, and library names. An acronym
    readers may not know is explained on its first use on a page as
    `English（中文说明）`, then written in English, as
    [ruanyf][ruanyf-text] recommends (英文处理, item 5). Common ones such as
    TLS, TCP and HTTP are not explained.
  - Terms whose Chinese rendering would mislead. The glossary gives the reason
    for each.

## Glossary

### HTTP/2

| English | 译法 | Tier | Reason |
|---|---|---|---|
| connection | 连接 | 译 | |
| stream | 流 | 译 | Not 数据流, which reads as a byte stream |
| stream ID | 流 ID | 译 | |
| frame | 帧 | 译 | [MDN][mdn-http2] |
| framing | 分帧 | 译 | Turning headers and queued body into frames |
| multiplexing | 多路复用 | 译 | [MDN][mdn-http2] |
| head-of-line blocking | 队头阻塞 | 译 | [MDN][mdn-http2] |
| connection preface | 连接前言 | 注 | RFC 9113 §3.4 |
| client magic | 魔术字符串 | 注 | The fixed string that opens the client preface (RFC 9113 §3.4); libnghttp2 names it `NGHTTP2_CLIENT_MAGIC` |
| endpoint | 端点 | 译 | RFC 9113: either the client or the server |
| peer | 对端 | 译 | [Python][py-ssl] |
| client / server | 客户端 / 服务器 | 译 | [Python][py-ssl]. Not 服务端 |
| request / response | 请求 / 响应 | 译 | [MDN][mdn-messages] |
| informational response | 信息响应 | 译 | [MDN][mdn-status]. 1xx |
| final response | 最终响应 | 译 | |
| header | 标头 | 译 | [MDN glossary][mdn-glossary]. Not 首部 or 头部 |
| field / field section | 字段 / 字段节 | 译 | RFC 9110 §5 |
| header section | 标头节 | 译 | As 字段节 above |
| pseudo-header field | 伪标头字段 | 译 | `:method`, `:path` and the like stay code |
| body / chunk | 主体 / 分块 | 译 | [MDN][mdn-messages] |
| trailer / trailer section | 尾部字段 / 尾部字段节 | 注 | RFC 9110 §6.5. MDN's 挂载 is not used. `TrailersReceived` stays code |
| sending direction | 发送方向 | 译 | One side's half of a stream |
| end the stream | 结束流 | 译 | `end_stream` stays code |
| reset (a stream) | 重置 | 译 | RST_STREAM stays English |
| cancel | 取消 | 译 | The `CANCEL` code stays code |
| HPACK | HPACK | 留 | Explain on first use: 标头压缩 ([MDN][mdn-evolution]) |
| dynamic table | 动态表 | 译 | |
| never indexed | 永不索引 | 注 | RFC 7541 §7.1.3. `NeverIndexedHeader` stays code |
| flow control | 流量控制 | 译 | [Python][py-asyncio]. Never 流控: 流 means stream |
| flow-control window | 流量控制窗口 | 译 | Receive window 接收窗口, send window 发送窗口, the peer's window 对端窗口; stream-level 流级, connection-level 连接级 |
| settings / SETTINGS parameter | 设置 / SETTINGS 参数 | 译 | SETTINGS and SETTINGS_* stay English |
| acknowledge / acknowledgement | 确认 | 译 | |
| server push | 服务器推送 | 译 | [MDN][mdn-http2] |
| push promise | 推送承诺 | 注 | PUSH_PROMISE stays English |
| promised stream | 承诺流 | 译 | |
| priority / urgency / incremental | 优先级 / 紧急度 / 增量 | 译 | RFC 9218. PRIORITY_UPDATE stays English; `incremental` stays code |
| Extensible Priorities | 可扩展优先级 | 译 | RFC 9218's scheme as a whole |
| scheduling | 调度 | 译 | |
| graceful shutdown | 优雅关闭 | 译 | GOAWAY stays English |
| error code | 错误码 | 译 | |
| idempotent | 幂等 | 译 | [MDN][mdn-idempotent] |
| retry | 重试 | 译 | |
| prior knowledge | 预先知晓 | 注 | RFC 9113 §3.3 |
| Upgrade (HTTP/1.1) | 升级 | 译 | The `Upgrade` header field and `h2c` stay English |
| extended CONNECT | 扩展 CONNECT | 译 | CONNECT is a method name |
| tunnel | 隧道 | 译 | |
| alternative service | 备选服务 | 译 | [MDN][mdn-alt-svc]. ALTSVC and `Alt-Svc` stay English |
| origin / origin set | 源 / 源集合 | 译 | [MDN][mdn-origin]. The ORIGIN frame stays English |
| connection reuse (coalescing) | 连接复用 | 注 | |
| intermediary / hop-by-hop | 中介 / 逐跳 | 译 | |
| ALPN | ALPN（应用层协议协商） | 留 | [Python][py-ssl] keeps ALPN |
| certificate | 证书 | 译 | [Python][py-ssl] |
| handshake | 握手 | 译 | [Python][py-ssl] |
| round-trip time | 往返时间（RTT） | 注 | |
| liveness | 存活检测 | 译 | What PING is used for here |
| payload | 载荷 | 译 | |

### Python and the binding

| English | 译法 | Tier | Reason |
|---|---|---|---|
| sans-I/O | sans-I/O | 留 | A design-pattern name. 无 I/O misleads: the caller still performs the I/O. Keep the English casing |
| event | 事件 | 译 | |
| event loop | 事件循环 | 译 | [Python][py-asyncio] |
| callback | 回调 | 译 | [Python][py] |
| buffer / buffer protocol | 缓冲区 / 缓冲协议 | 译 | [Python][py] |
| bytes-like object | 字节型对象 | 译 | [Python][py] |
| free-threaded | 自由线程 | 注 | [Python][py]. A free-threaded build is 自由线程构建版 |
| GIL | 全局解释器锁（GIL） | 注 | [Python][py] |
| thread-safe | 线程安全 | 译 | [Python][py] |
| backpressure | 背压 | 注 | |
| high / low water mark | 高水位 / 低水位 | 译 | [Python][py-asyncio] |
| socket | 套接字 | 译 | [Python][py-asyncio] |
| asyncio streams | asyncio 流 API | 译 | [Python][py-streams] titles the page 流. Write 流 API, or name `StreamReader` and `StreamWriter`, so it cannot be read as an HTTP/2 流 |
| end of file (EOF) | 文件结束（EOF） | 注 | |
| queue (verb) | 放入队列 | 译 | `send_*()` queues work; it does not write |
| watermark | 水位 | 译 | As 高水位 / 低水位 |
| driver (the caller's loop) | 驱动程序 | 译 | The code that moves bytes and events; not a device driver |
| immutable | 不可变 | 译 | [Python][py] |
| type stub | 类型存根 | 译 | [Python][py-typing] |
| wheel | wheel | 留 | A packaging format name |

## Typography

These rules follow the [MDN translation guide][mdn-guide], then
[ruanyf][ruanyf] and [sparanoid][sparanoid]. Where they differ, MDN wins.

- **Spacing**: put one half-width space between Chinese and Latin letters,
  digits or inline code: 支持 CPython 3.10 至 3.15, 调用 `receive_data()` 时.
- **Punctuation**: Chinese sentences use full-width punctuation (，。：；？！（）“”),
  with no space next to it: 它是 HTTP/2。 and 应用层协议协商（ALPN）. Separate
  items in a list with 、, even when they are English: HPACK、优先级和扩展 CONNECT.
  Use “” for quotes, not 「」. A sentence that is entirely English keeps
  half-width punctuation.
- **Numbers and units**: write digits half-width and put a space before a unit,
  as in 16 MiB, 30 秒 and 65,535 字节. Write percentages without a space: 15%.
  Keep KiB and KB exactly as the English has them. In prose, 4× becomes 4 倍;
  tables keep ×. Write ranges with ～ and the unit on both ends: 4.5 倍～29.4 倍
  ([ruanyf][ruanyf-number]).
- **Headings**: a heading never ends with 。，：； ([ruanyf][ruanyf-marks]).
- **Line breaks**: write each paragraph on one line. In Markdown, a line break
  between Chinese characters becomes a space ([MDN][mdn-guide]).
- **Links**: spacing depends on the neighbouring characters, not on the link
  markup: 请参阅[迁移指南](...)；使用 [nghttp2](...) 实现.
- **RFC citations**: write RFC 9113 第 6.9 节 and RFC 7541 附录 A, linked to the
  section. Do not use §: it is rare in Chinese prose, and ruanyf writes
  第 1.3 节.
- **Style**: address the reader as 你, not 您 ([MDN][mdn-guide]). Drop English
  plurals: 流, not streams. Prefer the active voice.

## Admonition titles

| Type | Title |
|---|---|
| `note` | 备注 |
| `tip` | 提示 |
| `info` | 说明 |
| `warning` | 警告 |
| `danger` | 危险 |
| `example` | 示例 |

The lag banner:

```markdown
!!! warning "翻译滞后"
    本页落后于[英文原文](/<path>/)，内容以英文为准。
```

[py]: https://docs.python.org/zh-cn/3/glossary.html
[py-ssl]: https://docs.python.org/zh-cn/3/library/ssl.html
[py-asyncio]: https://docs.python.org/zh-cn/3/library/asyncio-protocol.html
[py-streams]: https://docs.python.org/zh-cn/3/library/asyncio-stream.html
[py-typing]: https://docs.python.org/zh-cn/3/library/typing.html
[mdn-guide]: https://github.com/mdn/translated-content/blob/main/docs/zh-cn/translation-guide.md
[mdn-glossary]: https://github.com/mdn/translated-content/blob/main/docs/zh-cn/glossary.md
[mdn-http2]: https://developer.mozilla.org/zh-CN/docs/Glossary/HTTP_2
[mdn-evolution]: https://developer.mozilla.org/zh-CN/docs/Web/HTTP/Guides/Evolution_of_HTTP
[mdn-messages]: https://developer.mozilla.org/zh-CN/docs/Web/HTTP/Guides/Messages
[mdn-status]: https://developer.mozilla.org/zh-CN/docs/Web/HTTP/Reference/Status
[mdn-origin]: https://developer.mozilla.org/zh-CN/docs/Glossary/Origin
[mdn-idempotent]: https://developer.mozilla.org/zh-CN/docs/Glossary/Idempotent
[mdn-alt-svc]: https://developer.mozilla.org/zh-CN/docs/Web/HTTP/Reference/Headers/Alt-Svc
[ruanyf]: https://github.com/ruanyf/document-style-guide
[ruanyf-text]: https://github.com/ruanyf/document-style-guide/blob/master/docs/text.md
[ruanyf-marks]: https://github.com/ruanyf/document-style-guide/blob/master/docs/marks.md
[ruanyf-number]: https://github.com/ruanyf/document-style-guide/blob/master/docs/number.md
[sparanoid]: https://github.com/sparanoid/chinese-copywriting-guidelines
