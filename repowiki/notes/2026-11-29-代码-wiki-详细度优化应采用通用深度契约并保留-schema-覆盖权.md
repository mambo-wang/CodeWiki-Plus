---
type: decision
title: "代码 Wiki 详细度优化应采用通用深度契约并保留 schema 覆盖权"
tags: ["codewiki", "decision", "repowiki"]
aliases: ["文档详细度", "深度契约", "schema 覆盖", "depth lint"]
metadata:
  date: 2026-11-29
  confidence_level: weak
  related_modules: ["prompt_server", "wiki_lint", "doc_writer"]
status: draft
author: iamwangbao-163-com
generated: { by: codewiki/5.16.8, at: 2026-11-29T13:43:29Z }
stale_after: 2027-11-29
---

## 背景

CodeWiki-Plus 的 leaf 文档在实现深度上弱于 RepoWiki，但优化必须服务于任意代码仓库，不能把当前项目的模块名、目录或领域假设写进默认行为。

## 核心内容

采用项目无关的文档深度契约：leaf 覆盖定位与边界、组件责任、架构与数据流、关键调用链、详细实现、约束与失败模式、测试与验证、依赖与局限；开发、排障、性能章节按证据条件触发。关键结论附源码范围，关键行为附测试证据，无测试明确标记未覆盖。overview 仅条件增加关键跨模块链路与决策表。

## 原因

详细度应体现可追溯事实密度和机制解释深度，而非行数。schema.yaml 继续作为项目级事实源：未配置结构时使用内置默认，显式非空列表以项目为准，空列表关闭结构要求；单次调用指令优先级最高。修复 user 提示词未渲染 schema 约束的问题，通用契约放 system，项目约束放 user；MCP、旧式根模块与子模块入口均加载同一契约。depth lint 默认仅做 warning 级结构检查，写后自检不阻断写入；enabled/severity 在 lint 与写后自检共用。

## 影响范围

提示词生成、schema 模板、write_doc_file/edit_doc_file 写后自检、lint_wiki 与相关测试。默认只影响未来生成和编辑，不自动改写已有 Wiki；保留 draft/confirm 与现有 Markdown 事实源。
