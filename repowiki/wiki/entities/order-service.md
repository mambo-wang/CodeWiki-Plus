---
type: Entity
title: 订单核心服务（order-service / OMS）
description: "订单核心服务（order-service / OMS），由交易中台团队（trade-team）负责维护，Owner 为张伟 [^src:design-order-v2:5-6]。PRD v2 核心目标：支持大促峰值 12,000 QPS 下单，保证防重提交与库存准确扣减 [^src:prd-order-v2:5-6]。"
tags: [订单系统, 服务, 交易链路]
generated: { by: codewiki/5.17.5, at: 2026-12-22T11:19:41Z }
stale_after: 2027-03-22
aliases: ["order-service", "OMS", "订单服务", "订单核心服务"]
status: stable
metadata:
  category: "service"
  chunk_refs: ["design-order-v2:5-6", "prd-order-v2:5-6", "design-order-v2:9", "design-order-v2:10", "design-order-v2:11", "design-order-v2:10", "design-order-v2:11", "design-order-v2:14", "meeting-arch-2026-04-10:6", "design-order-v2:15", "prd-order-v2:9", "meeting-arch-2026-04-10:10", "design-order-v2:16", "prd-order-v2:10", "design-order-v2:19", "design-order-v2:5-6"]
  generated_from: "cd96545"
  resource: "repo://CodeWiki-Plus"
  source_refs: ["design-order-v2", "meeting-arch-2026-04-10", "prd-order-v2"]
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
  - id: prd-order-v2
    resource: raw/sources/prd-order-v2.txt
    title: "订单系统 v2 产品需求文档"
    last_modified: 2026-12-22
---
## Overview

订单核心服务（order-service / OMS），由交易中台团队（trade-team）负责维护，Owner 为张伟 [^src:design-order-v2:5-6]。PRD v2 核心目标：支持大促峰值 12,000 QPS 下单，保证防重提交与库存准确扣减 [^src:prd-order-v2:5-6]。

## Public API

- `POST /api/v2/orders`：必传 `idempotency_key`（UUID，24h 幂等窗口）、`sku_list`、`buyer_id`；重复提交返回错误码 `ORD_409_DUPLICATE` [^src:design-order-v2:9]。
- 异步消费 `payment-service` 发出的 `payment.succeeded` 事件推进订单至 `PAID` 状态 [^src:design-order-v2:10]。
- 同步调用 `inventory-service` 的 `POST /internal/inventory/reserve` 预占库存 [^src:design-order-v2:11]。

## Dependencies

- [[payment-service（支付服务）]]：异步消费其 `payment.succeeded` 事件 [^src:design-order-v2:10]。
- [[inventory-service（库存服务）]]：同步调用其库存预占接口 [^src:design-order-v2:11]。
- [[订单热点缓存]]：初版采用 Redis 单机主从 [^src:design-order-v2:14]，架构评审决议升级为 Redis Cluster（16 分片）[^src:meeting-arch-2026-04-10:6]。

## Usage Patterns

- 延迟关单队列配置：`order.close_timeout_sec=900`（15 分钟自动关单）[^src:design-order-v2:15]；PRD 要求 30 分钟内未支付自动关单并释放库存 [^src:prd-order-v2:9]，两者以哪个为准待确认 [^src:meeting-arch-2026-04-10:10]（见 [[订单超时关单]]）。
- 支付回调 Webhook 最大重试配置：`payment.webhook.max_retries=3` [^src:design-order-v2:16]；PRD 要求不少于 5 次（指数退避）[^src:prd-order-v2:10]（见 [[支付回调重试]]）。
- 压测基线：预发环境（4C8G × 8 实例）下单峰值 12,000 QPS，P99 延迟 85ms [^src:design-order-v2:19]。

## Cross-References

- 维护团队：[[交易中台团队（trade-team）]]，Owner：[[张伟]] [^src:design-order-v2:5-6]
- 核心机制：[[幂等键（idempotency_key）]]、[[预占库存]]、[[订单超时关单]]、[[支付回调重试]]
- 源文档：[design-order-v2](../sources/design-order-v2.md)、[prd-order-v2](../sources/prd-order-v2.md)、[meeting-arch-2026-04-10](../sources/meeting-arch-2026-04-10.md)