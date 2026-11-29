---
title: 事件
description: HTTP/2 连接报告的事件，按所涉及的对象分组。
source_commit: 96c18ac
---

# 事件

`Connection.events()` 返回上次调用之后发生的事件。事件都是不可变对象，`repr()` 输出清晰易读；每个事件类都支持按字段做 `match` 匹配。每个事件通常需要怎样处理，见[处理事件](../guides/events.md)。

::: ngh2.Event

## 消息 {#messages}

::: ngh2.RequestReceived
    options:
      members: false

::: ngh2.ResponseReceived
    options:
      members: false

::: ngh2.InformationalResponseReceived
    options:
      members: false

::: ngh2.TrailersReceived
    options:
      members: false

::: ngh2.DataReceived
    options:
      members: false

::: ngh2.PushedStreamReceived
    options:
      members: false

## 流的生命周期 {#stream-lifecycle}

::: ngh2.StreamReset
    options:
      members: false

::: ngh2.StreamClosed
    options:
      members: false

::: ngh2.WindowUpdated
    options:
      members: false

## 连接 {#connection}

::: ngh2.SettingsReceived
    options:
      members: false

::: ngh2.SettingsAcknowledged

::: ngh2.PingReceived
    options:
      members: false

::: ngh2.PingAcknowledged
    options:
      members: false

::: ngh2.GoAwayReceived
    options:
      members: false

::: ngh2.ConnectionClosed
    options:
      members: false

## 扩展 {#extensions}

::: ngh2.AltSvcReceived
    options:
      members: false

::: ngh2.OriginReceived
    options:
      members: false

::: ngh2.PriorityUpdateReceived
    options:
      members: false
