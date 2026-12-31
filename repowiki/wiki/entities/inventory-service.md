---
type: Entity
title: inventory-service（库存服务）
description: "inventory-service（库存服务），提供库存预占接口 `POST /internal/inventory/reserve`，由 [订单核心服务（order-service / OMS）](order-service.md) 在下单时同步调用预占库存 [^src:design-order-v2:11]。"
tags: [订单系统, 服务, 库存, 外部文档]
generated: { by: codewiki/5.17.5, at: 2026-12-22T11:20:47Z }
stale_after: 2027-03-22
aliases: ["库存服务", "inventory-service"]
status: stable
metadata:
  category: "service"
  chunk_refs: ["design-order-v2:11", "meeting-arch-2026-04-10:9", "design-order-v2:11"]
  generated_from: "cd96545"
  resource: "repo://CodeWiki-Plus"
  source_refs: ["design-order-v2", "meeting-arch-2026-04-10"]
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
## Overview

inventory-service（库存服务），提供库存预占接口 `POST /internal/inventory/reserve`，由 [订单核心服务（order-service / OMS）](order-service.md) 在下单时同步调用预占库存 [^src:design-order-v2:11]。

## Dependencies

- 扣减库存接口目前**无降级开关**，异常时会直接阻塞主下单链路，需在 Q2 压测前补充熔断降级方案（负责人：[张伟](张伟.md)）[^src:meeting-arch-2026-04-10:9]。

## Cross-References

- 上游服务：[订单核心服务（order-service / OMS）](order-service.md)（同步调用预占接口）[^src:design-order-v2:11]
- 相关概念：[[预占库存]]
- 源文档：[design-order-v2](../sources/design-order-v2.md)、[meeting-arch-2026-04-10](../sources/meeting-arch-2026-04-10.md)