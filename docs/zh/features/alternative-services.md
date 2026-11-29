---
title: ALTSVC 与 ORIGIN
description: 发送和接收 HTTP/2 ALTSVC 帧与 ORIGIN 帧，并把通告与信任决策分开。
source_commit: 96c18ac
---

# 通告备选服务和源

ALTSVC 和 ORIGIN 帮助客户端选择连接：

- ALTSVC 为同一个源通告另一种协议、主机或端口（[RFC 7838](https://www.rfc-editor.org/rfc/rfc7838)）。
- ORIGIN 列出服务器愿意在当前连接上提供服务的源（[RFC 8336](https://www.rfc-editor.org/rfc/rfc8336)）。

ngh2 只负责传递这些值。连接选择、缓存、代理、DNS 和证书策略都由你的应用负责。

## 运行示例 {#run-the-example}

把下面的程序保存为 `alternative_services.py`：

```python title="alternative_services.py"
--8<-- "examples/python/alternative_services.py"
```

运行：

```console
python alternative_services.py
```

输出如下：

```text
alternative for https://example.test: h3=":443"; ma=3600
connection origin set: https://example.test, https://cdn.example.test
```

## 发送 ALTSVC {#send-altsvc}

```python
--8<-- "examples/python/alternative_services.py:altsvc"
```

`send_alt_svc()` 接受原始的 Alt-Svc 字段值。在连接上发送时，像这里一样传入它适用的 `origin`；如果改为传入 `stream_id`，它就适用于该流的源。

客户端收到 `AltSvcReceived` 后，可以忽略它。要使用备选服务的客户端需要解析它的新鲜度和协议，保留原来的源，并针对这个源认证备选服务。

## 发送 ORIGIN {#send-origin}

```python
--8<-- "examples/python/alternative_services.py:origins"
```

`OriginReceived.origins` 保存通告的各个源，类型为 bytes。这个帧不能代替证书检查，也不代表可以发送无关的凭据或绕过代理。在 `h2c` 连接上必须忽略 ORIGIN，中介也不得转发它（[RFC 8336 第 2.2 节](https://www.rfc-editor.org/rfc/rfc8336#section-2.2)）。ngh2 不知道自己的传输是否使用 TLS，所以在 `h2c` 以及其他任何未经认证的传输上，由连接的所有者忽略 `OriginReceived`。
