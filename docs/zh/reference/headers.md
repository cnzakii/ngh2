---
title: 标头与优先级
description: 标头字段输入、永不索引字段和 RFC 9218 优先级参数。
source_commit: 96c18ac
---

# 标头与优先级

## 标头字段 {#header-fields}

`Header` 是 `tuple[bytes, bytes] | NeverIndexedHeader` 的别名。名称和值都是字节串，伪标头字段排在普通字段之前。

接收标头的方法接受任何由 `Header` 值组成的可迭代对象：列表、元组、生成器或 `headers.items()`。字段的顺序和重复字段都会保留。可迭代对象在调用期间被取完，其中的值会被复制，所以之后修改容器不会改变已放入队列的内容，在主体之后发送的尾部字段（trailer）也是如此。

文档中标为 `bytes` 的输入（包括事件构造函数的参数）也接受 `bytes` 的子类，例如值为字节串的枚举；ngh2 使用它们的内容。

::: ngh2.NeverIndexedHeader
    options:
      members: false

## 优先级 {#priorities}

::: ngh2.Priority
    options:
      members: false
