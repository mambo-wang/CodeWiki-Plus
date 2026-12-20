# ADR-0021: 分析基准指纹与发布闸门

- 状态：已接受（S1 提交 `a5f30b6`；S2-B 提交 `d8baf80`）
- 日期：2026-12-08
- 决策人：用户（grill-with-docs 第一轮「按推荐」；落地范围由用户选定为「先 S1，提交后再接 S2-B」）
- 关联：ADR-0020（生成状态收敛到 job、算子计划）· ADR-0005（增量决策静默边界）· `docs/生成可信闭环-S1分析基准与S2发布闸门-设计方案.md`

## 背景

ADR-0020 落地后，生成路径上仍有三个已核实的缺口：

1. **计划重放会静默吞掉新改动**。`_change_plan_info` 的重放条件是「同 job + 同树」。若上一次尝试
   中断后工作区又多了未提交改动，而 HEAD、job_id 与模块树都没变，旧计划会被原样重放：新改动
   所属的模块永远不会重排，提示语还会说"skip page generation and call close_session"，于是 job
   以 `done` 关闭而 wiki 已经过期。
2. **续跑档位只看 commit**。`decide_resume` 只比较 `base_commit`；工作区未提交改动、`schema.yaml`
   约定变更、分析产物变化都不影响档位。
3. **`schema.yaml` 改动落在 `no_changes` 盲区**。只改约定不改代码时，增量检测报无变更，约定变更
   被完全静默。

## 决策

### 1. 分析基准三元组（D1）

`base_commit` + `code_fingerprint`（`module_tree.json` + `symbol_map.json` 内容哈希）+
`schema_fingerprint`（`schema.yaml` 语义规范化哈希）。

**排除 `page_manifest` 与 `.meta/module_summaries.json`**：二者在执行过程中持续变化，纳入会让
每次正常更新都判成漂移（自我失效）。

**两个采样点、两道闸门**，不可合并：job 基准在 `analyze_repo` 开头（任何分析产物被改写之前）
采样，管续跑档位；计划基准在 `save_module_tree` 内（新树落盘之后）采样，管计划重放。

**基准必须在流程自己改写产物后重新采样**（本次落地新增，ADR 初稿未覆盖）：`code_fingerprint`
哈希的是本流程会改写的产物——`analyze_repo` 重写 `symbol_map.json` 与 `schema.yaml`，
`save_module_tree` 重写 `module_tree.json`。若只在开头采样，下一次尝试必然把上一轮自己的写入
读成外部漂移，`partial` 续跑会被永久摧毁。因此 `job_state.refresh_basis` 在这两处写完之后
重新采样；`resume_reason` / `basis_changed` 不动——漂移只报一次。

**指纹一律 fail-open**：任何读失败/解析失败退化为 `None` 或稳定值，绝不阻断生成。`schema.yaml`
必须直接读文件，不能走 `page_router.load_schema`（进程级缓存会漏掉磁盘改动）。

### 2. 漂移分级处理（D2）

- `base_commit` / `code_fingerprint` 漂移 → 新 job + `rebuild` + 原因 `basis_changed`。
- **仅 `schema_fingerprint` 漂移 → 保留档位**，置 `basis_changed=["schema_fingerprint"]`、
  阻断计划重放、回传显式提示。

为什么不一律 rebuild：新 job 的 `written_keys` 为空，所有页面会判为缺失，`finish_job` 落
`degraded`，等于让一次 `codewiki setup --sync-schema` 补一个缺省键就触发全量重生成。代价与
收益不成比例。

### 3. 计划重放三条件闸门（D3）

`job_id` 相同 **且** 树相同 **且** `plan.basis.fingerprint` 相同，三者全真才重放。计划基准是
四元组（比 job 基准多一个 `changed_files` 摘要），因为"未提交改动变多"正是缺口 1 的实质。
`changed_files_since` 必须在判定**之前**计算，重放分支与重建分支用同一份输入，否则闸门形同虚设。

被拒绝重放时，计划落 `basis.reason = "basis_changed"`，`plan_summary` 回传 `basis_reason`；
提示语不得再输出 "skip page generation and call close_session"。

### 4. `no_changes` 分支不静默（D4）

仍然返回无变更（不自动触发重生成），但必须携带 `basis_changed` 与显式提示。

### 5. 旧账本兼容（D5）

无 `basis` 字段的旧 job 不强制 rebuild，本次补写；`diff_basis` 任一侧缺 `fingerprint` 即返回
空列表——未知不是漂移。旧 `change_plan.json` 无 `basis.fingerprint` → 重放被拒 → 重建一次计划
（一次性代价，方向安全）。

### 6. 跨进程 lease 本期不做（D6）

沿用单 writer 假设；页面写入已有跨进程 sidecar 锁。

### 7. S2 形态：发布闸门 + 回滚日志，而非真 staging（D7）

选 B（闸门 + 回滚日志），A（真 staging 目录隔离）作为备选保留。理由是读页通道有两条：MCP
`view_repo_file`（用途明确包含读已生成页做父模块聚合）与宿主原生 Read。前者按
`session.repo_path` 做越界守卫，**集中式布局下够不着 wiki**；后者无法拦截。要让 A 成立必须
连带改 Agent 面向契约，收益不匹配改动面。

闸门口径（D8）：客观缺陷（页缺失 / 不可读 / frontmatter 不可解析 / 过小 / 退化 severity=error）
阻断并回滚；深度与退化告警只提示。`conventions.publish.mode` 三态可配：`off`（不建快照、不校验）
/ `observe`（只报告）/ `enforce`（拦截并回滚，默认）。默认 `enforce` 是对 CONTRIBUTING「新能力
默认 observe」的**显式豁免**——阻断项全是客观缺陷，不存在阈值误伤的观察区间（豁免记入 CONTEXT.md
「publish gate」，登记见 `docs/capability-matrix.md`）。

**落地补充（2026-12-19）**：

- 闸门跑在 `handle_close_session` **最开头**，早于索引重建 / BM25 / reading guide / HTML 导出 /
  AGENTS.md——否则派生产物会把即将回滚的页编进去。
- 阻断项**按页分组**处理；`blocked` / `kept` / `rolled_back` 都是页数。一页可同时命中多条原因码
  （如又小又缺 frontmatter），逐条处理会重复回滚并把计数放大。
- `action=create` 但**从未落盘**的页：尝试前状态本就是「不存在」，没有东西可撤销 → 只做账本纠正
  （`revoke_written` + `record_degraded`），**不计入** `rolled_back`。
- 快照与闸门解析欠账 key 时必须用 `change_plan.resolve_page_keys(..., fallback=True)`：首次生成
  的 `page_manifest` 里没有页面，纯 manifest 解析会解析不到任何 key，两处钩子都会退化成 no-op。
- **闸门与账本的衔接靠 `job_state.revoke_written`**：回滚页的 stem 早在 `mark_page_written` 时就
  进了 `written_keys`，`record_degraded` 不影响 `finish_job` 的缺失判定，不显式撤销会让 job 误关成
  `done`。这是初稿设计漏掉的一环。
- 落地复核（2026-12-20，`/code-review` 后）补齐：
  - `off` 三态补全（快照跳过、闸门返回 None）；`observe` 结束后同样清理日志，不留镜像；
  - 回滚整段（恢复 / 删除 / manifest / 台账撤销 / 清理）在 `store.locked` 内执行；
  - 路由反推用 `resolve_doc_path(..., create_dirs=False)`，不再有建空目录的副作用；
  - 新增阻断码 `page_unreadable`（非 UTF-8 页）；
  - `_cleanup_stale_journals`：新 job 快照时清掉更早 job 的日志目录，防止中断尝试把镜像攒成垃圾；
  - 回滚删除新建页后 `auto_stage(removed=True)` 暂存删除，与 `store._stage_removal` 口径一致；
  - `save_module_tree` 响应不再新增未约定的 `publish_snapshot` 字段。

### 8. schema 变更驱动重生成本期不做（D9）

需要先定义"哪些 schema 键属于生成相关投影"，否则补键即全量重建。留 S1.1 单独决策。

## 后果

- 正面：中断可续且不会被旧计划欺骗；缺页可补；约定变更可见；全部基于既有文件，无新依赖。
- 代价：`job.json` 与 `change_plan.json` 各多一个 `basis` 段；`refresh_basis` 多两次采样 IO；
  指纹逻辑集中在 `codewiki/mcp/tools/basis.py`，调用方不得各自实现。
- 已知限制：集中式布局下 `compute_code_fingerprint` 读的是 `<output_dir>/.meta/`，而成员仓的
  `module_tree.json` 落在按仓命名空间的子目录里，取不到 → `code_fingerprint` 为 `None` →
  该分量不参与判定（不是漂移）。本期不在 S1 里改布局。
- 风险：`pages.missing` 与 `page_manifest` 可能漂移——仍以 manifest 为准（ADR-0020）。
- 代价（S2-B）：每轮尝试在计划点做一次快照，`<meta>/publish/<job_id>/backup/` 占用与本次欠账页
  字节数同量级的磁盘；快照与闸门均 fail-open，任何异常都退化为「不启用闸门」而不阻断生成。
- 已知限制（S2-B）：闸门只覆盖 job 的 `planned_keys`；计划外写入与 shared-pool 页不回滚、不校验。
  回滚是 job 级操作（`_atomic_write_bytes` 逐字节恢复，不经 `store.atomic_write`，因此不触发
  `auto_stage`；删除新建页时会单独暂存删除）、不写 `edit_history.json`，用户在此期间的页级 undo
  历史可能与磁盘不一致——S2 不解决。
- 已知限制（S2-B）：B 方案**不提供生成期间的读隔离**，读者可能看到中间态（D7 的明确代价）。

## 复核

- 为什么不用 git SHA 代表基准：内容哈希在 rebase 后仍可比，且与 `evidence.py` 的取向一致。
- 为什么排除 `page_manifest`：它在执行中变化，纳入即自我失效。
- 为什么不一律 rebuild：见决策 2 的代价论证。
- 为什么 S2 不做真 staging：见决策 7 的读通道证据。
- 为什么回滚页要显式 `revoke_written` 而不是「自然回到 missing」：stem 已进 `written_keys`，
  `finish_job` 只看 planned − written；`record_degraded` 只记历史不改判定。闸门若不撤销写入，
  会把「页面已被回滚」记成「已写完」，job 以 `done` 关闭而 wiki 缺页。
- 为什么闸门必须在 `close_session` 最开头：派生产物（索引、BM25、reading guide、HTML、AGENTS.md）
  一旦基于待回滚页重建，回滚后它们就成了指向已撤销内容的脏索引。
