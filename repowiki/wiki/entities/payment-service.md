---
type: Entity
title: payment-service（支付服务）
description: "payment-service（支付服务），向上游发出 `payment.succeeded` 事件，由 [订单核心服务（order-service / OMS）](order-service.md) 异步消费以推进订单至 `PAID` 状态 [^src:design-order-v2:10]。"
tags: [订单系统, 服务, 支付, 外部文档]
generated: { by: codewiki/5.17.5, at: 2026-12-22T11:20:30Z }
stale_after: 2027-03-22
aliases: ["支付服务", "payment-service"]
status: stable
metadata:
  category: "service"
  chunk_refs: ["design-order-v2:10", "design-order-v2:10", "design-order-v2:16", "prd-order-v2:10"]
  generated_from: "cd96545"
  resource: "repo://CodeWiki-Plus"
  source_refs: ["design-order-v2", "prd-order-v2"]
  code_fingerprint: sha256:24aa8d0d41d07ae840017951dc4608d7714d1b5e235f86715a708664aece4d08
sources:
  - id: design-order-v2
    resource: raw/sources/design-order-v2.txt
    title: "订单系统 v2 设计文档"
    last_modified: 2026-12-22
  - id: prd-order-v2
    resource: raw/sources/prd-order-v2.txt
    title: "订单系统 v2 产品需求文档"
    last_modified: 2026-12-22
---
## Overview

payment-service（支付服务），向上游发出 `payment.succeeded` 事件，由 [订单核心服务（order-service / OMS）](order-service.md) 异步消费以推进订单至 `PAID` 状态 [^src:design-order-v2:10]。

## Cross-References

- 上游服务：[订单核心服务（order-service / OMS）](order-service.md)（异步消费 `payment.succeeded` 事件）[^src:design-order-v2:10]
- 支付回调重试策略：[[支付回调重试]]（设计文档配置 max_retries=3 [^src:design-order-v2:16]，PRD 要求不少于 5 次指数退避 [^src:prd-order-v2:10]）
- 源文档：[design-order-v2](../sources/design-order-v2.md)、[prd-order-v2](../sources/prd-order-v2.md)