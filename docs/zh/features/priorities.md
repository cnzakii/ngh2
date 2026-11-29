---
title: 优先级
description: 协商 RFC 9218 可扩展优先级，接收 PRIORITY_UPDATE，并应用服务器调度。
source_commit: 96c18ac
---

# 应用 RFC 9218 优先级

优先级是调度并发响应时的一个提示（[RFC 9218](https://www.rfc-editor.org/rfc/rfc9218)）。紧急度从最高的 `0` 到最低的 `7`；`incremental` 表示客户端在响应全部到达之前就能使用它。正确性绝不能依赖响应的发送顺序。

## 运行示例 {#run-the-example}

把下面的程序保存为 `priorities.py`：

```python title="priorities.py"
--8<-- "examples/python/priorities.py"
```

运行：

```console
python priorities.py
```

输出如下：

```text
server received priority update b'u=1, i' for stream 1
server scheduling priority: urgency=1 incremental=True
```

## 先协商，再应用 {#negotiate-before-applying}

```python
--8<-- "examples/python/priorities.py:settings"
```

双方都在第一个 SETTINGS 帧中把 `SETTINGS_NO_RFC7540_PRIORITIES` 设为 1 发送，之后不能再更改（[RFC 9218 第 2.1 节](https://www.rfc-editor.org/rfc/rfc9218#section-2.1)）。在客户端，一旦得知服务器没有发送这个设置，`send_priority_update()` 就返回 `False`。在服务器端，只要服务器自己没有发送这个设置，`set_stream_priority()` 就返回 `False`。务必检查这些返回值。

## 发送和接收优先级更新 {#send-and-receive-a-priority-update}

```python
--8<-- "examples/python/priorities.py:update"
```

客户端以原始字节发送 Priority 字段值，这里是 `u=1, i`。服务器的 `receive_data()` 处理 PRIORITY_UPDATE 帧时，ngh2 解析该值，并更新该流的调度优先级。`PriorityUpdateReceived` 仍然携带原始值，供你检查或用于自己的策略。

```python
--8<-- "examples/python/priorities.py:applied"
```

`get_stream_priority()` 返回已应用的优先级。要改按自己的策略调度，就把一个 `Priority` 传给 `set_stream_priority()`；如果之后客户端的更新不得覆盖它，再加上 `ignore_client_signal=True`。信号只是提示：服务器可以合并或忽略它们，客户端也无从得知自己要求的顺序是否得到遵循。
