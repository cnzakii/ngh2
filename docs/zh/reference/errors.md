---
title: 错误
description: ngh2 中的异常和 HTTP/2 错误码。
source_commit: 96c18ac
---

# 错误

方法拒绝一次调用，或收到的字节导致连接失败时，会抛出下列异常。单个流上的问题只会结束该流，并通过 [`StreamClosed`](events.md#ngh2.StreamClosed) 事件告知你。哪种故障之后还有哪些部分可用，见[处理错误与关闭](../guides/errors-and-shutdown.md)。

## 异常 {#exceptions}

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

## 错误码 {#error-codes}

::: ngh2.ErrorCode
    options:
      members: false
