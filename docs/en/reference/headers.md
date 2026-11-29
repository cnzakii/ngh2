---
title: Headers and priorities
description: Header field input, never-indexed fields and RFC 9218 priority parameters.
---

# Headers and priorities

## Header fields

`Header` is the alias `tuple[bytes, bytes] | NeverIndexedHeader`. Names and
values are bytes, and pseudo-header fields come before ordinary fields.

Methods that take headers accept any iterable of `Header` values: lists,
tuples, generators, or `headers.items()`. Field order and repeated fields are
kept. The iterable is consumed during the call and its values are copied, so
changing the container afterwards does not change what is queued, including
trailers that are sent after the body.

Inputs documented as `bytes`, including event constructor arguments, also
accept `bytes` subclasses such as byte-valued enums; ngh2 uses their
contents.

::: ngh2.NeverIndexedHeader
    options:
      members: false

## Priorities

::: ngh2.Priority
    options:
      members: false
