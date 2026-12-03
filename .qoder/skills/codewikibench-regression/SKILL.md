---
name: codewikibench-regression
description: 发版前回归测试：按用户选定的官方数据集仓库，用固定 CodeWikiBench 协议评测当前版本 CodeWiki-Plus 的 wiki 生成质量与速度，并与基线对比总榜、按仓库、按主题的加权得分，输出分差、耗时变化与回归告警。用于"发版前跑回归"、"对比新旧版本效果"、"看这次改动有没有质量提升"等场景。
---

# CodeWikiBench Regression（CodeWiki-Plus 发版回归）

## 用途
对 CodeWiki-Plus 当前版本执行固定协议的文档生成评测，并与基线（上一版本记录）对比：
- 质量：官方加权分（百分制）、叶子覆盖、严格分
- 性能：生成耗时、token 消耗
- 维度：总榜、按仓库、按主题（7 类：架构 / 功能 / 运维 / 构建部署 / 安全 / 测试 / 性能，另有「未分类」兜底）
- 输出差值表与回归告警，结果存档为新基线

## 强制前置：先让用户选择仓库（第 0 步）
**执行前必须向用户提问选择仓库（多选），列出官方数据集里可用的仓库及 commit；用户选定后才开始跑。** 未得到用户明确选择前，不得开跑，不得默认全量或默认单仓。

1. 运行：
   ```bash
   python3 scripts/list_repos.py --checkouts
   ```
   输出官方数据集 22 个仓库的仓库名、完整 commit、rubric 叶子数和本地 checkout 状态。
2. 把仓库列表原样发给用户，并提问（示例）：
   > 这次回归要测哪些仓库？（可多选，建议至少 1 个）
   > 请回复编号或仓库名；我会按官方数据集里的固定 commit 逐个跑。
3. 用户回复后，把选择写入 `config.yaml` 的 `repos:`，或直接传给 pipeline：
   ```bash
   python3 scripts/pipeline.py --version <version> --repos "<repo1>,<repo2>"
   ```
4. 只有一个仓库也合法；报告会自动省略「按仓库」维度区，不报错。主题维度仍会输出。

## 固定协议（不得随意变更，保证可比）
- 目标仓库：官方数据集 `anhnh2002/codewikibench` 中的 `repo_url + commit_id`，逐仓固定；换 commit 必须另建基线
- 生成阶段 rubric-blind：不得查看评测 rubric 或参考答案
- 语言：en；include/exclude 范围与基线一致
- 写页模型：DeepSeek deepseek-chat（从环境变量 `DEEPSEEK_API_KEY` 读取）
- 判分：CodeWikiBench 官方 rubric（每仓一套），同一 DeepSeek judge、同一评分配置
- 计分：官方分层加权（百分制）为主指标，并列叶子覆盖与严格分
- 多仓总榜：各仓官方加权分的等权平均（`macro_equal_repo`）；单仓时总榜即该仓得分

## 报告维度
1. **总榜**：总加权分（百分制）、叶子覆盖、严格分、页数、字符数、耗时、token，与基线对比。
2. **按仓库**：每个仓库一行，显示官方加权分/覆盖/严格分与差值；仓库集合不同或基线缺该仓时如实标注，不做虚假对比。仅一个仓库时省略此节。
3. **按主题**：按 rubric 主题汇总的加权分（叶子权重加权）、覆盖、叶子数、来源（`detail_field` / `rubric_field` / `theme_map` / `keyword`）。主题来源优先级：
   - 判分明细里显式的 `theme/category/topic/dimension/area/domain` 字段
   - rubric 数据集里同名字段
   - 外部 `--theme-map`（path/requirements -> theme）
   - 内置 7 类关键词规则派生（报告标 `source=keyword`，属于启发式，不是官方字段）

## 数据准备（首次或换机器时）
本地 harness 目录（`config.yaml` 的 `harness_root`）需要已有：
- judge/评测代码：GitHub `FSoft-AI4Code/CodeWikiBench`
- 官方数据集（22 仓、各仓 repo_url/commit_id 与 rubric）：HuggingFace `anhnh2002/codewikibench`
- 每个所选仓库按数据集里的 `repo_url + commit_id` clone 到本地独立 checkout

示例：
```bash
git clone https://github.com/FSoft-AI4Code/CodeWikiBench.git
huggingface-cli download anhnh2002/codewikibench --repo-type dataset --local-dir codewikibench-dataset
git clone https://github.com/Unity-Technologies/ml-agents.git
git -C ml-agents checkout 4cf2f49
```
数据集可以是 HuggingFace 本地目录（`.parquet`/`.jsonl`/`.json`）或已导出的本地文件；评测运行时不自动联网下载。

## 步骤
1. **选仓库**：按上面「强制前置」让用户多选，得到仓库列表。
2. **隔离环境**：
   ```bash
   python3 -m venv .venv-regress && source .venv-regress/bin/activate
   pip install -e <CodeWiki-Plus 仓库路径>   # 或 pip install codewiki==<version>
   ```
   记录版本号与 git commit 到运行目录。
3. **准备 checkout**：每个所选仓库按数据集 commit 检出；`config.yaml` 的 `repo_checkouts` 可逐仓指定路径，未指定时按 `repos_dir/<repo>` 查找。
4. **一键跑（推荐）**：
   ```bash
   bash scripts/run_regression.sh <version> --repos "<repo1>,<repo2>"
   ```
   内部按仓库循环：生成 -> 转换 -> 判分 -> 单仓汇总 -> 跨仓合并 -> 对比 -> 存档基线。
   生成入口在 `config.yaml` 的 `commands.generate` 配置（占位符 `{repo}`、`{repo_dir}`、`{docs_dir}`、`{run_dir}` 等）；必须保持 rubric-blind。`convert/judge` 留空时默认调用 `{harness_root}/build_arm_docs.py` 与 `{harness_root}/judge_arms.py`。
5. **手动分步（需要时）**：
   ```bash
   # 每仓判分产物：runs/<version>/<repo>/score.raw.json
   python3 scripts/summarize.py --raw runs/<v>/<repo>/score.raw.json --repo <repo> \
       --docs runs/<v>/<repo>/docs --out runs/<v>/<repo>/score.json --version <v>
   # 合并多仓
   python3 scripts/merge_runs.py --version <v> --inputs runs/<v>/*/score.json --out runs/<v>/score.json
   # 对比
   python3 scripts/compare.py --baseline baselines/latest.json --current runs/<v>/score.json \
       --report runs/<v>/REGRESSION_REPORT.md
   ```
   判分输出必须是逐条 rubric 明细（`list` 或 `{"rubrics": [...]}`），否则主题维度无法汇总。
6. **存档**：把 `runs/<version>/score.json` 复制为 `baselines/<version>.json` 并更新 `baselines/latest.json`；报告写入运行目录的 `REGRESSION_REPORT.md`。

## 回归判定（阈值见 config.yaml）
- 加权分相比基线下降 ≥ 2.0 分 → 质量回归告警
- 主题加权分下降 ≥ 2.0 分且该主题叶子数 ≥ 3 → 主题回归告警（阈值可配）
- 单仓加权分下降 ≥ 2.0 分 → 逐仓告警
- 生成耗时上升 ≥ 30% → 性能回退告警
- 基线/本次仓库集合不同 → 总榜只标注不可比，不做总差值；仅对交集仓库逐仓对比
- 覆盖或严格分明显下降也需在报告中标注

## 口径与局限（报告必须保留）
- **单 judge**：每个仓库、每个版本只用同一 DeepSeek judge 判一次；没有多 judge 共识与方差，分数对 judge 波动敏感。
- **逐 commit 固定**：每个仓库按官方数据集的 `repo_url + commit_id` 固定，不同 commit 或不同 rubric 版本之间不可直接比较。
- **缺失数据如实标注**：判分出错按官方约定 `score=0` 并计数；确实没有判分的叶子不计入加权分，不按 0 分补造；覆盖/严格分分母仍为全部叶子。生成失败页如实记录，不得用占位文本冒充产出。
- **主题维度不是官方字段**：官方数据集 v1.0 的 rubrics 只有 `requirements/weight/sub_tasks`，没有主题字段；没有显式字段时用内置关键词规则派生，报告中标注 `source=keyword`，属于启发式归类。可用 `--theme-map` 传入其他线程/人工确认的主题映射。
- **5.17.0 基线**：只保存了汇总分，没有逐条判分明细，`by_theme` 如实标记为 unavailable，不补造；用新版 skill 跑出的结果存档为 latest 后，主题维度即可对比。
- **跨仓总榜**：各仓加权分等权平均；各仓 rubric 叶子数、权重不同，不等权时会另注明。
- 页面/字符数来自生成目录；耗时与 token 来自各仓 harness 的 `metrics.json`，缺失标 `—`，不做估算。

## 注意
- `DEEPSEEK_API_KEY` 只从环境变量读取，禁止写入仓库、报告或日志。
- 单次评测量级参考（ml-agents，14 页）：约 8 分钟、~19 万 tokens、$0.1 级成本。
- 不要修改 rubric、目标 commit、judge 配置来"凑"分数；协议变更必须另起新基线并注明不可与旧结果直接比较。
- 不要用 `git checkout` 改动用户其他工作；每个目标仓库使用独立 checkout/worktree。
