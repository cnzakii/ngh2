---
title: Configuration
description: Connection configuration, roles and SETTINGS parameters.
---

# Configuration

`Configuration` is immutable and is validated when a `Connection` is created
with it. It sets this side's behavior and limits; SETTINGS parameters, which
go to the peer, are passed to `initiate_connection()` and
`update_settings()`.

::: ngh2.Configuration
    options:
      members: false

::: ngh2.Role
    options:
      members: false

::: ngh2.Setting
    options:
      members: false
