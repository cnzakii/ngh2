---
title: 配置
description: 连接配置、角色和 SETTINGS 参数。
source_commit: 96c18ac
---

# 配置

`Configuration` 不可变，用它创建 `Connection` 时会进行校验。它设定本端的行为和限制；发给对端的 SETTINGS 参数则传给 `initiate_connection()` 和 `update_settings()`。

::: ngh2.Configuration
    options:
      members: false

::: ngh2.Role
    options:
      members: false

::: ngh2.Setting
    options:
      members: false
