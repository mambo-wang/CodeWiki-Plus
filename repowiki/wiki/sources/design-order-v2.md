---
type: Source
title: 订单核心服务（order-service / OMS）技术方案 v2
description: "《订单核心服务（order-service / OMS）技术方案 v2》：订单核心服务由交易中台团队（trade-team）负责维护，Owner 为张伟 [^src:design-order-v2:5-6]。方案定义了核心接口契约（幂等下单、事件推进支付状态、库存预占）、缓存与超时配置，以及压测基线 [^src:design-order-v2:8-19]。"
tags: [订单系统, 外部文档, 技术方案]
generated: { by: codewiki/5.17.5, at: 2026-12-22T11:18:11Z }
stale_after: 2027-03-22
aliases: ["design-order-v2"]
status: stable
metadata:
  chunk_refs: ["design-order-v2:5-6", "design-order-v2:8-19", "design-order-v2:9", "design-order-v2:10", "design-order-v2:11", "design-order-v2:14", "design-order-v2:15", "design-order-v2:16", "design-order-v2:19", "meeting-arch-2026-04-10:10"]
  generated_from: "cd96545"
  origin: "订单服务架构设计_v2.md"
  resource: "repo://CodeWiki-Plus"
  source_refs: ["design-order-v2", "meeting-arch-2026-04-10"]
  source_type: "txt"
  version: "2026-03-15"
  code_fingerprint: sha256:24aa8d0d41d07ae840017951dc4608d7714d1b5e235f86715a708664aece4d08
sources:
  - id: design-order-v2
    resource: raw/sources/design-order-v2.txt
    title: "订单系统 v2 设计文档"
    last_modified: 2026-12-22
  - id: meeting-arch-2026-04-10
    resource: raw/sources/meeting-arch-2026-04-10.txt
    title: "2026-04-10 架构评审会议纪要"
    last_modified: 2026-12-22
---
## Summary

《订单核心服务（order-service / OMS）技术方案 v2》：订单核心服务由交易中台团队（trade-team）负责维护，Owner 为张伟 [^src:design-order-v2:5-6]。方案定义了核心接口契约（幂等下单、事件推进支付状态、库存预占）、缓存与超时配置，以及压测基线 [^src:design-order-v2:8-19]。

## Key Points

- `POST /api/v2/orders`：必传 `idempotency_key`（UUID，24h 幂等窗口）、`sku_list`、`buyer_id`；重复提交返回错误码 `ORD_409_DUPLICATE` [^src:design-order-v2:9]。
- 异步消费 `payment-service` 发出的 `payment.succeeded` 事件推进订单至 `PAID` 状态 [^src:design-order-v2:10]。
- 同步调用 `inventory-service` 的 `POST /internal/inventory/reserve` 预占库存 [^src:design-order-v2:11]。
- 初版热点缓存采用 Redis 单机主从 [^src:design-order-v2:14]。
- 延迟关单队列配置：`order.close_timeout_sec=900`（15 分钟自动关单）[^src:design-order-v2:15]。
- 支付回调 Webhook 最大重试配置：`payment.webhook.max_retries=3` [^src:design-order-v2:16]。
- 预发环境（4C8G × 8 实例）：下单峰值 12,000 QPS，P99 延迟 85ms [^src:design-order-v2:19]。

## Relevance

本文档是 [[订单核心服务（order-service / OMS）]] 的技术设计基线；其 15 分钟关单与 3 次回调重试配置同 [[prd-order-v2]] 的口径存在冲突，[[meeting-arch-2026-04-10]] 已将关单时间列为待确认项 [^src:meeting-arch-2026-04-10:10]。

## Referenced By

- [[订单核心服务（order-service / OMS）]]
- [[交易中台团队（trade-team）]]
- [[张伟]]
- [[payment-service（支付服务）]]
- [[inventory-service（库存服务）]]
- [[幂等键（idempotency_key）]]
- [[订单超时关单]]
- [[支付回调重试]]
- [[订单热点缓存]]
- [[预占库存]]