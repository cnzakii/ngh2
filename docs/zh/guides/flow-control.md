---
title: 流量控制与背压
description: 限制放入队列的主体，消费数据之后才释放 HTTP/2 接收容量，并遵从传输的背压。
source_commit: 96c18ac
---

# 管理流量控制与背压

HTTP/2 流量控制限制的是线路上有多少 DATA 正在传输（[RFC 9113 第 5.2 节](https://www.rfc-editor.org/rfc/rfc9113#section-5.2)）。它既不限制你的程序交给 ngh2 多少主体，也不限制 ngh2 把字节交给传输之后传输会缓存多少。这三个地方各自需要单独的控制：

| 数据在哪里等待 | 积压的是什么 | 控制手段 |
| --- | --- | --- |
| 你的主体生产者与 ngh2 之间 | `send_data()` 已接受但尚未分帧的主体 | 有上限的分块和 `queued_body_size()` |
| HTTP/2 连接内部 | 等待对端窗口的 DATA | 持续读取，让对端的 WINDOW_UPDATE 帧能够到达 |
| ngh2 与传输之间 | `data_to_send()` 已返回但尚未写入套接字的字节 | 运行时的 `drain()`、可写回调或等效机制 |

## 运行示例 {#run-the-example}

示例向一个手动释放接收容量的服务器上传 70,000 字节。把它保存为 `manual_flow_control.py`：

```python title="manual_flow_control.py"
--8<-- "examples/python/manual_flow_control.py"
```

运行：

```console
python manual_flow_control.py
```

输出如下：

```text
application consumed 65,535 bytes; 4,465 remain queued
application consumed 70,000 bytes; 0 remain queued
upload complete: 70,000 bytes
```

## 每次只放入一个有上限的分块 {#queue-one-bounded-chunk-at-a-time}

```python
--8<-- "examples/python/manual_flow_control.py:send"
```

`queued_body_size(stream_id)` 统计该流仍在 ngh2 队列中等待的主体字节数。值为零表示上一个分块已被取走分帧，生产者可以交出下一个分块；这并不表示数据已经到达套接字或对端。

这个计数不包括正在分帧的主体、`data_to_send()` 已返回的字节、传输的缓冲区、标头节、控制帧和尾部字段（trailer）：它是给生产者看的水位，而不是已发送字节数或内存占用的度量。每个分块都要有上限，正在分帧的数据才会有上限。

示例中，服务器扣住 WINDOW_UPDATE 帧不发，所以第四个分块耗尽了 65,535 字节的初始流窗口，有 4,465 字节留在队列中。不要转而用对端窗口做准入控制：它只是对端容量的一个快照，而且连接级窗口由所有流共享，并不是为你下一次 `send_data()` 预留的容量。

服务许多流的驱动程序可以为整个连接设一个总上限，允许更深的队列。不带流 ID 调用 `queued_body_size()` 会统计所有流；在驱动程序的常规时机检查它，例如在 `data_to_send()` 之后：

```python
if connection.queued_body_size() >= HIGH_WATER_MARK:
    pause_body_producers()

outgoing = connection.data_to_send()
if outgoing:
    transport.write(outgoing)

if connection.queued_body_size() <= LOW_WATER_MARK:
    resume_body_producers()
```

根据并发流的数量和每个连接允许占用的内存来选择这两个上限，并且继续提交有上限的分块。

## 消费数据之后再释放接收容量 {#release-receive-capacity-after-consuming-data}

默认情况下（`Configuration(auto_window_update=True)`），ngh2 在处理收到的 DATA 时就发送 WINDOW_UPDATE 帧。如果程序能及时把主体事件消费到自己的有界队列中，这样就很合适。如果必须由消费方的速度来决定对端还能发送多少，就关闭自动更新：

```python
--8<-- "examples/python/manual_flow_control.py:config"
```

然后，对每个 `DataReceived` 事件，在应用取走数据之后调用 `consume_received_data()`，传入的值恰好是 `len(event.data)`：

```python
--8<-- "examples/python/manual_flow_control.py:consume"
```

ngh2 自己会计入帧填充，不要再把它加进去，也不要把同一份数据报告两次。服务器的更新到达客户端后，队列中剩下的尾部数据就可以发出了：

```python
--8<-- "examples/python/manual_flow_control.py:release"
```

## 修改通告的接收窗口 {#change-the-advertised-receive-window}

`set_local_window_size()` 为本端接受多少 DATA 设定一个绝对目标值，可以针对整个连接，也可以针对单个流：

```python
# The whole connection.
connection.set_local_window_size(1_048_576)

# One stream. Both limits apply to its DATA.
connection.set_local_window_size(262_144, stream_id=stream_id)
```

调高目标值时，会按需把 WINDOW_UPDATE 放入队列；调低目标值时，新值随着已收到的数据逐步排空而逐渐生效。这个调用不会把数据报告为已消费：关闭自动更新时，仍要对每个分块调用 `consume_received_data()`。

## 用更大的帧发送大型主体 {#send-large-bodies-in-larger-frames}

每个 DATA 帧对应一个 `DataReceived` 事件和一轮分帧工作。发送方的帧既不超过自己的 `Configuration.max_send_data_frame_size`（默认为 64 KiB），也不超过接收方的 `SETTINGS_MAX_FRAME_SIZE`，后者初始为 16 KiB（[RFC 9113 第 6.5.2 节](https://www.rfc-editor.org/rfc/rfc9113#section-6.5.2)）。两个端点要传输大型主体时，把两者都调高：

```python
# Receiver: allow frames up to 1 MiB.
connection.initiate_connection({ngh2.Setting.MAX_FRAME_SIZE: 1_048_576})

# Sender: use up to 1 MiB of what the peer allows.
config = ngh2.Configuration(max_send_data_frame_size=1_048_576)
```

同时也要用 `set_local_window_size()` 调大接收窗口，因为传输中的数据仍受它们限制。帧越大，每个字节的处理工作越少，但并发流交错的粒度也越粗。帧到达期间，接收方为每个连接保留一个与帧大小相同的缓冲区。超出接收窗口的帧会在任何部分被缓存之前，就以 `FLOW_CONTROL_ERROR` 关闭连接。

## 发送方受阻时继续读取 {#keep-reading-while-a-sender-is-blocked}

对端的窗口降到零时，`data_to_send()` 会把主体留在队列中。要继续读取，并把输入传给 `receive_data()`：正是对端的 WINDOW_UPDATE 让更多 DATA 得以发出。收到 `WindowUpdated` 之后，再次调用 `data_to_send()`，然后按你的队列上限恢复受阻的生产者。在此期间，控制帧和其他流照常传输。
