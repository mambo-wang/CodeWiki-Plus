---
type: Concept
title: 幂等键（idempotency_key）
description: "幂等键（`idempotency_key`）是订单创建接口的客户端防重提交机制：`POST /api/v2/orders` 必传 `idempotency_key`（UUID，24h 幂等窗口），重复提交返回错误码 `ORD_409_DUPLICATE` [^src:design-order-v2:9]。"
tags: [订单系统, 幂等, 接口契约, 外部文档]
generated: { by: codewiki/5.17.5, at: 2026-12-22T11:21:08Z }
stale_after: 2027-03-22
aliases: ["idempotency_key", "防重提交", "幂等"]
status: stable
metadata:
  chunk_refs: ["design-order-v2:9", "prd-order-v2:6", "prd-order-v2:11", "design-order-v2:9", "design-order-v2:9", "design-order-v2:9"]
  domain: "交易链路"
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
## Definition

幂等键（`idempotency_key`）是订单创建接口的客户端防重提交机制：`POST /api/v2/orders` 必传 `idempotency_key`（UUID，24h 幂等窗口），重复提交返回错误码 `ORD_409_DUPLICATE` [^src:design-order-v2:9]。

## Context

PRD v2 将「防重提交」列为订单核心服务重构的核心目标之一（另一目标为库存准确扣减）[^src:prd-order-v2:6]；订单创建接口必须支持客户端幂等键 `idempotency_key` [^src:prd-order-v2:11]。

## Implementation

- 接口：[订单核心服务（order-service / OMS）](../entities/order-service.md) 的 `POST /api/v2/orders`，必传参数 [^src:design-order-v2:9]。
- 幂等窗口：24h；键格式：UUID [^src:design-order-v2:9]。
- 重复提交行为：返回错误码 `ORD_409_DUPLICATE` [^src:design-order-v2:9]。

## Cross-References

- 所属服务：[订单核心服务（order-service / OMS）](../entities/order-service.md)
- 源文档：[design-order-v2](../sources/design-order-v2.md)、[prd-order-v2](../sources/prd-order-v2.md)