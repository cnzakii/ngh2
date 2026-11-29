---
title: Overview
description: Public Python API of ngh2, organised by task.
---

# API reference

The whole API lives in the `ngh2` package. Every method works on state in
memory: you pass in the bytes you read, write the bytes `data_to_send()`
returns, and read what happened from `events()`.

| If you need to… | Start with |
| --- | --- |
| start a connection | [`Connection`](connection.md#ngh2.Connection), [`initiate_connection()`](connection.md#ngh2.Connection.initiate_connection) |
| feed received bytes | [`receive_data()`](connection.md#ngh2.Connection.receive_data) |
| collect bytes to send | [`data_to_send()`](connection.md#ngh2.Connection.data_to_send) |
| react to the peer | [`events()`](connection.md#ngh2.Connection.events) and the [event classes](events.md) |
| send a request or response | [`send_request()`](connection.md#ngh2.Connection.send_request), [`send_response()`](connection.md#ngh2.Connection.send_response), [`send_data()`](connection.md#ngh2.Connection.send_data), [`send_trailers()`](connection.md#ngh2.Connection.send_trailers) |
| pass header fields | [`Header` and `NeverIndexedHeader`](headers.md) |
| bound the body you queue | [`queued_body_size()`](connection.md#ngh2.Connection.queued_body_size) |
| control receive capacity | [`consume_received_data()`](connection.md#ngh2.Connection.consume_received_data), [`set_local_window_size()`](connection.md#ngh2.Connection.set_local_window_size) |
| shut down | [`send_shutdown_notice()`](connection.md#ngh2.Connection.send_shutdown_notice), [`send_goaway()`](connection.md#ngh2.Connection.send_goaway), [`terminate_connection()`](connection.md#ngh2.Connection.terminate_connection) |
| tune limits | [`Configuration`](config.md#ngh2.Configuration) |
| handle failures | [Exceptions](errors.md) and [`StreamClosed`](events.md#ngh2.StreamClosed) |
