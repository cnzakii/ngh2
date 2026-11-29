---
title: Errors
description: Exceptions and HTTP/2 error codes in ngh2.
---

# Errors

Methods raise these exceptions when they reject a call or when received bytes
fail the connection. Problems with one stream end that stream instead, and
arrive as [`StreamClosed`](events.md#ngh2.StreamClosed); see
[Handle errors and shutdown](../guides/errors-and-shutdown.md) for which
failure leaves what usable.

## Exceptions

::: ngh2.NGH2Error

::: ngh2.ConnectionStateError

::: ngh2.ConnectionClosingError

::: ngh2.NoAvailableStreamIDError

::: ngh2.StreamStateError

::: ngh2.StreamUnavailableError

::: ngh2.PushDisabledError

::: ngh2.ProtocolError

::: ngh2.ConnectionProtocolError

::: ngh2.DenialOfServiceError

::: ngh2.StreamProtocolError

::: ngh2.InternalError

## Error codes

::: ngh2.ErrorCode
    options:
      members: false
