---
type: Source
title: 交易链路架构评审会议纪要（2026-04-10）
description: "《交易链路架构评审会议纪要（2026-04-10）》：会议拍板订单热点缓存由 Redis 单机主从升级为 Redis Cluster（16 分片）[^src:meeting-arch-2026-04-10:6]；同时记录了 inventory-service 扣减库存接口无降级开关的风险与关单时间口径待确认项 [^src:meeting-arch-2026-04-10:9-10]。"
tags: [订单系统, 外部文档, 架构评审]
generated: { by: codewiki/5.17.5, at: 2026-12-22T11:18:57Z }
stale_after: 2027-03-22
aliases: ["meeting-arch-2026-04-10"]
status: stable
metadata:
  chunk_refs: ["meeting-arch-2026-04-10:6", "meeting-arch-2026-04-10:9-10", "meeting-arch-2026-04-10:6", "meeting-arch-2026-04-10:9", "meeting-arch-2026-04-10:10"]
  generated_from: "cd96545"
  origin: "架构评审纪要_2026-04-10.md"
  resource: "repo://CodeWiki-Plus"
  source_refs: ["meeting-arch-2026-04-10"]
  source_type: "txt"
  version: "2026-04-10"
  code_fingerprint: sha256:24aa8d0d41d07ae840017951dc4608d7714d1b5e235f86715a708664aece4d08
sources:
  - id: meeting-arch-2026-04-10
    resource: raw/sources/meeting-arch-2026-04-10.txt
    title: "2026-04-10 架构评审会议纪要"
    last_modified: 2026-12-22
---
## Summary

《交易链路架构评审会议纪要（2026-04-10）》：会议拍板订单热点缓存由 Redis 单机主从升级为 Redis Cluster（16 分片）[^src:meeting-arch-2026-04-10:6]；同时记录了 inventory-service 扣减库存接口无降级开关的风险与关单时间口径待确认项 [^src:meeting-arch-2026-04-10:9-10]。

## Key Points

- **缓存升级**：`order-service` 订单热点缓存由 Redis 单机主从改为 **Redis Cluster（16 分片）**，规避大促单节点写瓶颈；否决了本地缓存方案（多实例状态强一致难保证）[^src:meeting-arch-2026-04-10:6]。
- 下游 `inventory-service` 扣减库存接口目前**无降级开关**，异常时会直接阻塞主下单链路，需在 Q2 压测前补充熔断降级方案（负责人：张伟）[^src:meeting-arch-2026-04-10:9]。
- 待确认：支付回调超时关单时间以 PRD（30 分钟）还是设计文档（15 分钟）为准？[^src:meeting-arch-2026-04-10:10]

## Relevance

本文档是 [[订单核心服务（order-service / OMS）]] 的架构评审记录：缓存决议更新了 [[订单热点缓存]] 的方案演进；关单时间待确认项关联 [[订单超时关单]] 在 [prd-order-v2](prd-order-v2.md) 与 [design-order-v2](design-order-v2.md) 之间的口径冲突。

## Referenced By

- [[订单核心服务（order-service / OMS）]]
- [[订单热点缓存]]
- [[inventory-service（库存服务）]]
- [[张伟]]
- [[订单超时关单]]