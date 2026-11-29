---
title: Events
description: Events an HTTP/2 connection reports, grouped by what they concern.
---

# Events

`Connection.events()` returns the events that occurred since the last call.
Each event is an immutable object with a readable `repr()`, and every event
class supports `match` on its fields. [Handle events](../guides/events.md)
describes the action each one usually calls for.

::: ngh2.Event

## Messages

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

## Stream lifecycle

::: ngh2.StreamReset
    options:
      members: false

::: ngh2.StreamClosed
    options:
      members: false

::: ngh2.WindowUpdated
    options:
      members: false

## Connection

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

## Extensions

::: ngh2.AltSvcReceived
    options:
      members: false

::: ngh2.OriginReceived
    options:
      members: false

::: ngh2.PriorityUpdateReceived
    options:
      members: false
