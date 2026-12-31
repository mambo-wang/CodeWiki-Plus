---metadata:
  code_fingerprint: sha256:24aa8d0d41d07ae840017951dc4608d7714d1b5e235f86715a708664aece4d08

type: source
title: "Squarespace/Permira 收购案 8-K 系列文件"
origin: "data_room/docs/*.txt（SEC EDGAR 官方披露，fetch_data_room.py --tier=core 拉取）"
source_type: txt
version: "2024-05-13 / 2024-09-09 / 2024-10-17"
tags: [SEC, 8-K, M&A, Squarespace, Permira, 跨文档关联]
aliases: ["squarespace-permira-merger-8k-series"]
generated: { by: codewiki/5.17.5, at: 2026-12-22T09:02:13Z }
status: stable
stale_after: 2027-03-22
---

## Summary

三份 8-K 构成 Squarespace 被 Permira 收购全过程的骨架：2024-05-13 签署合并协议（每股 $44.00）[^src:8k_merger_announcement:44-47]，2024-09-09 签署修订重述协议改为要约收购（每股 $46.50）[^src:8k_amended_agreement:57-58]，2024-10-17 完成交割并从 NYSE 退市 [^src:8k_closing:52-53]。三份文件时间上首尾相接，价格上从 $44.00 涨到 $46.50，结构上从股东投票制合并改为现金要约收购——同一笔交易的三次披露，是跨文档关联查询的天然测试集。

## Key Points

- 合并协议签署：2024-05-13，Squarespace 与 Spaceship Purchaser, Inc.（Parent）及其全资子公司 Spaceship Group MergerCo, Inc.（Merger Sub）签署 Agreement and Plan of Merger，Merger Sub 并入 Squarespace，Squarespace 存续 [^src:8k_merger_announcement:44]
- 初始对价：每股 $44.00（Per Share Price），Casalena、General Atlantic、Accel 的 Rollover Shares 不参与现金对价 [^src:8k_merger_announcement:47-48]
- 特别委员会：独立且无利害关系的董事组成的 Special Committee 一致建议董事会批准合并协议，董事会一致通过并建议股东采纳 [^src:8k_merger_announcement:45]
- 修订重述：2024-09-09 签署 A&R Merger Agreement，交易结构改为现金要约收购（cash tender offer），价格提高到每股 $46.50 [^src:8k_amended_agreement:57-58]
- 公司分手费：$210,493,094.39（公司终止或 Recommendation Change 场景）[^src:8k_amended_agreement:129-130]
- 母公司分手费：$245,575,276.79（Parent 在特定情形下支付）[^src:8k_amended_agreement:133]
- 交割：2024-10-17 Merger Sub 完成合并，Squarespace 成为 Parent 全资子公司 [^src:8k_closing:52-53,95-96]；要约截止时 46,971,451 股 Class A 股被有效 tendered [^src:8k_closing:82-83]
- 交割日融资：Parent 作为借款人签署 $2.1B 定期贷款 Credit Agreement（Blue Owl Capital Corporation 为 administrative agent）[^src:8k_closing:68-69]
- 退市：NYSE 停止交易、Form 25 摘牌、Form 15 注销注册 [^src:8k_closing:124-128]

## Relevance

本仓 repowiki 的跨文档关联能力测试语料：三份文件分别持有同一交易不同阶段的事实（价格、结构、分手费、交割），跨文档查询（如「收购价格怎么变的」「分手费是多少」）需要同时命中多份文件才能正确作答。

## Referenced By

- [[Squarespace]]
- [[Permira]]
- [[Anthony-Casalena]]
- [[特别委员会]]
- [[要约收购]]
- [[分手费]]
- [[Rollover]]
