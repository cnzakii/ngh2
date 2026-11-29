---
title: h2c 与扩展 CONNECT
description: 在 HTTP/1.1 h2c 升级之后启动 ngh2，并协商 RFC 8441 扩展 CONNECT 流。
source_commit: 96c18ac
---

# 处理 h2c 与扩展 CONNECT

这两个功能解决的是不同的问题：

- `h2c` 升级把一个现有的明文 HTTP/1.1 连接转为 HTTP/2。
- 扩展 CONNECT 在 HTTP/2 连接的一个流上，为另一种协议（例如 WebSocket）打开隧道（[RFC 8441](https://www.rfc-editor.org/rfc/rfc8441)）。

普通的 HTTPS 连接通过 ALPN（应用层协议协商）商定 `h2`，两者都不需要。

## 运行示例 {#run-the-example}

把下面的程序保存为 `h2c_and_connect.py`：

```python title="h2c_and_connect.py"
--8<-- "examples/python/h2c_and_connect.py"
```

运行：

```console
python h2c_and_connect.py
```

输出如下：

```text
binary HTTP2-Settings payload: 00030000000a
client received 204 on upgraded stream 1
server received extended CONNECT for websocket on stream 1
```

## 在 h2c 升级之后启动 HTTP/2 {#start-http2-after-an-h2c-upgrade}

```python
--8<-- "examples/python/h2c_and_connect.py:upgrade"
```

ngh2 不解析 HTTP/1.1，所以你的应用要：

1. 用 `pack_settings_payload()` 生成二进制的设置载荷；
2. 对它做 base64url 编码，放进 `HTTP2-Settings` 标头字段；
3. 发送或验证 HTTP/1.1 的升级交互；
4. 把收到的标头字段解码回二进制载荷；
5. 升级被接受后，调用 `initiate_upgrade()`。

客户端传入它发送的载荷。服务器传入解码后的客户端载荷，还可以加上自己的 `local_settings`。HTTP/1.1 请求成为 HTTP/2 的流 1，所以服务器保留已经解析好的请求，在流 1 上发送响应。如果那个请求是 `HEAD`，就传入 `head_request=True`，这样响应不带主体。

RFC 9113 已弃用到 `h2c` 的升级（[第 3.1 节](https://www.rfc-editor.org/rfc/rfc9113#section-3.1)）。只在兼容性代码中保留它；请使用基于 TLS 的 ALPN，两个端点都由你控制时，也可以使用预先知晓（prior knowledge）。

## 打开扩展 CONNECT 流 {#open-an-extended-connect-stream}

服务器用 `SETTINGS_ENABLE_CONNECT_PROTOCOL` 宣告支持：

```python
--8<-- "examples/python/h2c_and_connect.py:connect-setting"
```

客户端收到这个设置之后，才可以发送带 `:protocol` 的请求（[RFC 8441 第 3 节](https://www.rfc-editor.org/rfc/rfc8441#section-3)）；不支持的服务器会把这种请求视为格式错误：

```python
--8<-- "examples/python/h2c_and_connect.py:connect-request"
```

成功的最终响应之后，两个方向的 DATA 都属于隧道中的协议。ngh2 仍然负责 HTTP/2 分帧和流量控制；WebSocket 或其他协议本身，以及它的关闭和超时，都由你的应用负责。
