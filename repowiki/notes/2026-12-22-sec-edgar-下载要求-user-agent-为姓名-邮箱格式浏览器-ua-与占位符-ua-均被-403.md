---
type: pitfall
title: "SEC EDGAR 下载要求 User-Agent 为「姓名 邮箱」格式——浏览器 UA 与占位符 UA 均被 403"
tags: ["pitfall"]
metadata:
  date: 2026-12-22
  confidence_level: weak
  task_id: 他山之石
  source_session: "ce55f927dc1b433d92b3523f94921c9d"
  severity: medium
  source_ref: "conversations/conv-https-mp.weixin.qq.com-s-OXkUzyiaploUzVqly3simQ-分析文章里说的-Anth-7031e6.md"
status: draft
author: iamwangbao-163-com
generated: { by: codewiki/5.17.5, at: 2026-12-22T12:39:12Z }
stale_after: 2027-06-20
origin: conversation

---

SEC EDGAR（www.sec.gov/Archives）对非浏览器 UA 拒绝：官方 fetch_data_room.py 默认 UA「research demo admin@example.com」被 403，真实浏览器 UA（Mozilla/5.0...）也被 403。正确格式是「姓名 邮箱」，如 EDGAR_USER_AGENT='wangbao wangbao@example.com'，设置后 8 份 Squarespace/Permira 收购案文件全部下载成功（2.8MB 文本）。反直觉点：浏览器 UA 反而不行，EDGAR 要求可识别身份的 UA。与微信取材笔记（curl 带浏览器 UA 绕验证页）是不同站点的相反要求：微信要伪装浏览器，EDGAR 要亮明身份。
