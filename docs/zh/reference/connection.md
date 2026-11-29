---
title: 连接
description: HTTP/2 连接对象和 h2c 设置辅助函数。
source_commit: 96c18ac
---

# 连接

一个 `Connection` 以客户端或服务器角色持有一个 HTTP/2 连接的一端，以及该连接上的所有流。它的输入和输出如何配合，见[协议模型](../learn/protocol-model.md)。

::: ngh2.Connection

## h2c 设置 {#h2c-settings}

::: ngh2.pack_settings_payload
