---
title: 概览
description: ngh2 的公开 Python API，按任务组织。
source_commit: 96c18ac
---

# API 参考

整个 API 都在 `ngh2` 包中。所有方法都只处理内存中的状态：读到的字节由你传入，`data_to_send()` 返回的字节由你写出，发生了什么则从 `events()` 读取。

| 要做的事 | 入口 |
| --- | --- |
| 建立连接 | [`Connection`](connection.md#ngh2.Connection)、[`initiate_connection()`](connection.md#ngh2.Connection.initiate_connection) |
| 交付收到的字节 | [`receive_data()`](connection.md#ngh2.Connection.receive_data) |
| 取出待发送的字节 | [`data_to_send()`](connection.md#ngh2.Connection.data_to_send) |
| 应对对端的行为 | [`events()`](connection.md#ngh2.Connection.events) 和[事件类](events.md) |
| 发送请求或响应 | [`send_request()`](connection.md#ngh2.Connection.send_request)、[`send_response()`](connection.md#ngh2.Connection.send_response)、[`send_data()`](connection.md#ngh2.Connection.send_data)、[`send_trailers()`](connection.md#ngh2.Connection.send_trailers) |
| 传入标头字段 | [`Header` 和 `NeverIndexedHeader`](headers.md) |
| 限制放入队列的主体大小 | [`queued_body_size()`](connection.md#ngh2.Connection.queued_body_size) |
| 控制接收容量 | [`consume_received_data()`](connection.md#ngh2.Connection.consume_received_data)、[`set_local_window_size()`](connection.md#ngh2.Connection.set_local_window_size) |
| 关闭连接 | [`send_shutdown_notice()`](connection.md#ngh2.Connection.send_shutdown_notice)、[`send_goaway()`](connection.md#ngh2.Connection.send_goaway)、[`terminate_connection()`](connection.md#ngh2.Connection.terminate_connection) |
| 调整限制 | [`Configuration`](config.md#ngh2.Configuration) |
| 处理错误 | [异常](errors.md)和 [`StreamClosed`](events.md#ngh2.StreamClosed) |
