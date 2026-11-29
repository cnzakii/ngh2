---
title: 服务器推送
description: 发送推送承诺，接收推送的响应，拒绝不需要的推送，并处理失效的承诺。
source_commit: 96c18ac
---

# 使用服务器推送

服务器推送让服务器预测一个请求，在客户端提出请求之前就在新的流上发送它的响应（[RFC 9113 第 8.4 节](https://www.rfc-editor.org/rfc/rfc9113#section-8.4)）。这个功能是可选的：客户端可以禁用它、拒绝单个推送，或者干脆忽略它。只有在有证据表明预测确实有帮助时才使用它。

## 运行示例 {#run-the-example}

把下面的程序保存为 `server_push.py`：

```python title="server_push.py"
--8<-- "examples/python/server_push.py"
```

运行：

```console
python server_push.py
```

输出如下：

```text
client accepted push 2 for /style.css
pushed response body: b'body {}'
disabled push reported as PushDisabledError
```

## 承诺并发送推送的响应 {#promise-and-send-a-pushed-response}

```python
--8<-- "examples/python/server_push.py:promise"
```

`send_push_promise(parent_stream_id, headers)` 接受服务器预测的请求，返回承诺流的 ID，这个 ID 是偶数。服务器在这个 ID 上发送推送的响应，与发送其他响应无异。

## 接收推送 {#receive-a-push}

```python
--8<-- "examples/python/server_push.py:receive"
```

客户端收到的 `PushedStreamReceived` 带有两个 ID：`stream_id` 是推送承诺（push promise）所属的请求，`promised_stream_id` 是承载推送响应的新流。在承诺流的 DATA 到达之前，先为它创建状态。要拒绝推送，调用 `reset_stream(event.promised_stream_id, ErrorCode.CANCEL)`。

## 处理之后被禁用的推送 {#handle-push-disabled-later}

```python
--8<-- "examples/python/server_push.py:disabled"
```

客户端把 `SETTINGS_ENABLE_PUSH` 设为 0 来关闭推送，可以在初始设置中，也可以在之后。`send_push_promise()` 返回了流 ID，并不保证承诺一定会发出：如果对端在承诺发出之前禁用了推送，承诺流会以 `StreamClosed(local_error=PushDisabledError(...))` 关闭。把它当作一次失败的可选操作：其他流不受影响，也不应再发送被承诺的响应。
