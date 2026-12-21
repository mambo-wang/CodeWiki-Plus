---
type: decision
title: "P0-P3 文档导入诚实性增强实施落地，两处偏离原裁决：P1 复用 inject_okf_frontmatter、P2 只加 pptx/msg"
tags: ["decision"]
metadata:
  date: 2026-12-21
  confidence_level: weak
  task_id: 他山之石
  source_session: "eb5b46ecbba34a92b4e0e1e6c651ac72"
  related_modules: ["source_ingest", "frontmatter", "registry"]
  severity: medium
  source_ref: "conversations/conv-https-github.com-RCliang-knowledge-wiki-se-调研这个项目的实现原理和工作流程，-3d4da1.md"
  scene: "他山之石：knowledge-wiki-se 借鉴与文档导入优化"
status: draft
author: iamwangbao-163-com
generated: { by: codewiki/5.17.4, at: 2026-12-21T01:50:12Z }
stale_after: 2027-12-21
origin: conversation

---

## Background

既有裁决笔记 `notes/2026-12-20-文档导入诚实性增强-p0-p3-借鉴裁决扫描件-pdf-闸门sidecar-溯源白名单扩容citation-反查修正既有.md` 给出 knowledge-wiki-se 借鉴的 P0-P3 四项裁决，设计方案落盘于 `docs/文档导入诚实性增强设计方案-P0至P3四项.md`。本笔记记录四项的实际实施结果与两处经实测验证的偏离，**修正既有裁决笔记的对应表述**（其 P1「新建 helper」与 P2「pptx/eml/html」的表述已过时）。

## 实施结果（全量测试 2152 通过 / 0 失败，OKF 契约回归 128 通过）

- **P0 扫描件 PDF 闸门**：`_pdf_page_count()` 用 pypdf 读页数（失败返回 0，fail-open 不阻断导入）；`_MIN_PDF_CHARS_PER_PAGE = 40` 判据，命中返回 `status: scan_suspected` + `requires_user_confirmation`，不落盘；`allow_scan=true` 为用户同意令牌，放行后 sidecar 标 `convert_status: partial`，registry 的 `convert_error` 保持 null（放行不算 error）。
- **P1 sidecar 溯源 frontmatter（偏离原裁决①）**：不新建 `_sidecar_frontmatter` helper，直接复用 OKF backlog 第 1 项已落地的 `inject_okf_frontmatter()`（`codewiki/src/frontmatter.py:132`，支持 `metadata_extra` 参数，backlog 第 2 项方案 A 的命名空间折叠也一并完成）；sidecar 落盘点（`source_ingest.py` 原 772-774 行的裸 `write_text`）改为单点调用 helper，`convert_status`/`lost_content`/`convert_note` 折叠进 `metadata:` 子节点。改动面从「新建 helper + 接入」缩小为「单点替换」。
- **P2 白名单扩容（偏离原裁决②）**：原裁决写 pptx/eml/html 三种；实测 markitdown[all] 注册了 `PptxConverter` 与 `OutlookMsgConverter`（.msg），但 `.eml` 无专门转换器（PlainTextConverter 兜底，效果不可控），故 `_CONVERTIBLE_SUFFIXES` 只加 `.pptx`/`.msg`，`.eml` 不承诺；`.html` 已在 `_TEXT_SUFFIXES` 直读通道，加入白名单只会产生冗余 sidecar，不加。`registry.py` 工具描述同步。
- **P3 citation 反查**：新增 `_find_citing_pages()`（grep `[^src:name]` 行级引用 + frontmatter 引用），两个触发点——`retract_source(remove_refs)` 清理前快照、overwrite 顶替旧版时；返回体透出 `affected_pages` + 复核提示语；只提供受影响面事实，不自动重写（LLM 外置原则）。
- **Code review 三项修复已完成**：① `allow_scan` 补进 registry schema（与 `allow_sibling` 对称的 user-consent token 描述）；② `_find_citing_pages` 的 sample 提取从只搜 legacy `[^src:name]` 改为遍历所有 patterns 取第一个命中；③ 设计方案 P0 节文字对齐实施（`convert_error` 放行后保持 null，扫描件事实由 sidecar frontmatter 承载）。
- 新增 `tests/test_source_honesty.py`（14 项测试）；顺手清理 `_convert_to_markdown` 的重复定义死代码（原 321-331 行）。

## Rationale

两处偏离经代码核对与 markitdown 实测验证：P1 复用现成 helper 是因为 OKF backlog 第 1 项已完成（`inject_okf_frontmatter` 存在且 raw `.md` 导入已接入，仅 sidecar 落盘未走 helper）；P2 收窄承诺是因为 `.eml` 无专门转换器。不回写既有裁决笔记会误导后续按「新建 helper」评估成本或按 pptx/eml/html 期待白名单。
