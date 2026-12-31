---
type: Source
title: 订单核心服务重构 PRD v2
description: "《订单核心服务重构 PRD v2》：核心目标为支持大促峰值 12,000 QPS 下单，保证防重提交与库存准确扣减 [^src:prd-order-v2:5-6]。业务规则覆盖超时关单、支付回调重试与幂等键要求 [^src:prd-order-v2:8-11]。"
tags: [订单系统, 外部文档, PRD]
generated: { by: codewiki/5.17.5, at: 2026-12-22T11:18:31Z }
stale_after: 2027-03-22
aliases: ["prd-order-v2"]
status: stable
metadata:
  chunk_refs: ["prd-order-v2:5-6", "prd-order-v2:8-11", "prd-order-v2:9", "prd-order-v2:10", "prd-order-v2:11", "meeting-arch-2026-04-10:10"]
  generated_from: "cd96545"
  origin: "PRD_订单重构_v2.md"
  resource: "repo://CodeWiki-Plus"
  source_refs: ["meeting-arch-2026-04-10", "prd-order-v2"]
  source_type: "txt"
  version: "2026-03-10"
  code_fingerprint: sha256:24aa8d0d41d07ae840017951dc4608d7714d1b5e235f86715a708664aece4d08
sources:
  - id: meeting-arch-2026-04-10
    resource: raw/sources/meeting-arch-2026-04-10.txt
    title: "2026-04-10 架构评审会议纪要"
    last_modified: 2026-12-22
  - id: prd-order-v2
    resource: raw/sources/prd-order-v2.txt
    title: "订单系统 v2 产品需求文档"
    last_modified: 2026-12-22
---
## Summary

《订单核心服务重构 PRD v2》：核心目标为支持大促峰值 12,000 QPS 下单，保证防重提交与库存准确扣减 [^src:prd-order-v2:5-6]。业务规则覆盖超时关单、支付回调重试与幂等键要求 [^src:prd-order-v2:8-11]。

## Key Points

- 用户下单后若 **30 分钟** 内未完成支付，系统应自动关闭订单并释放库存 [^src:prd-order-v2:9]。
- 支付回调重试次数不少于 **5 次**（指数退避），确保弱网环境下支付状态最终一致 [^src:prd-order-v2:10]。
- 订单创建接口必须支持客户端幂等键 `idempotency_key` [^src:prd-order-v2:11]。

## Relevance

本文档是 [[订单核心服务（order-service / OMS）]] 的产品需求基线；其 30 分钟关单与不少于 5 次回调重试的要求，同 [design-order-v2](design-order-v2.md) 的 15 分钟（900s）与 3 次配置存在冲突，[[meeting-arch-2026-04-10]] 已将关单时间列为待确认项 [^src:meeting-arch-2026-04-10:10]。

## Referenced By

- [[订单核心服务（order-service / OMS）]]
- [[幂等键（idempotency_key）]]
- [[订单超时关单]]
- [[支付回调重试]]
- [[预占库存]]