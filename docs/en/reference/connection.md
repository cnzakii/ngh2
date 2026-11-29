---
title: Connection
description: The HTTP/2 connection object and the h2c settings helper.
---

# Connection

A `Connection` holds one side of one HTTP/2 connection, in the client or
server role, with all of its streams. See
[the protocol model](../learn/protocol-model.md) for how its inputs and
outputs fit together.

::: ngh2.Connection

## h2c settings

::: ngh2.pack_settings_payload
