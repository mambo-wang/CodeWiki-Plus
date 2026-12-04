# CodeWikiBench Regression Skill

发版前对 CodeWiki-Plus 做固定协议的 wiki 生成质量回归测试，报告总榜、按仓库、按主题三个维度。

## 安装
把本目录整体拷到 CodeWiki-Plus 仓库的 `.qoder/skills/codewikibench-regression/`（不同 Qoder 版本路径可能不同，以你本地 Qoder 的 Skills 目录为准）。

依赖：
- Python 3.10+
- `pip install pyyaml`（读取 config.yaml）
- 读取 `.parquet` 数据集时另需 `pip install pandas pyarrow`（或导出成 JSONL）

## 数据准备（首次 / 换机器）
本地 harness 目录（`config.yaml` 的 `harness_root`）需要已有：
- `FSoft-AI4Code/CodeWikiBench`：官方 judge/评测代码（GitHub）
- `anhnh2002/codewikibench`：官方数据集，含 22 个仓库的 `repo_url/commit_id` 与 rubrics（HuggingFace）
- 每个要测的仓库按数据集里的 `repo_url + commit_id` clone 到本地独立 checkout

示例：
```bash
git clone https://github.com/FSoft-AI4Code/CodeWikiBench.git
huggingface-cli download anhnh2002/codewikibench --repo-type dataset --local-dir codewikibench-dataset
git clone https://github.com/Unity-Technologies/ml-agents.git
git -C ml-agents checkout 4cf2f49
```
数据集目录可以是 HuggingFace 本地目录，也可以是导出的 `.jsonl`/`.json`；评测运行时不自动联网下载。

## 选择仓库（必须先问用户）
运行前先列出官方数据集仓库与 commit，让用户多选：
```bash
python3 scripts/list_repos.py --checkouts
```
把输出表格发给用户，问清要测哪些仓库。**用户选定后才开跑**；不得默认全量或单仓。

## 准备
1. 导出判分与生成用的 DeepSeek key：`export DEEPSEEK_API_KEY=...`（不要提交到仓库）。
2. 按本地环境改 `config.yaml`：
   - `harness_root`、`dataset_path`、`repos_dir`
   - `repo_checkouts`：逐仓本地 checkout 路径
   - `commands.generate`：生成入口（因 harness 而异，必须 rubric-blind）
   - `commands.convert` / `commands.judge`：留空则用默认的 `build_arm_docs.py` / `judge_arms.py`
   - `thresholds`：总榜/主题/耗时告警阈值
3. 首次使用：`baselines/baseline_C_5.17.0.json` 是 5.17.0 基线（2026-12-03 实测）。拷贝一份为 `baselines/latest.json`：
   ```bash
   cp baselines/baseline_C_5.17.0.json baselines/latest.json
   ```
   该旧基线没有逐条明细，`by_theme` 标记为 unavailable；主题维度要等第一次用新版 skill 跑完并存档后才可对比。

## 用法
一键跑（按用户选定的仓库循环）：
```bash
bash scripts/run_regression.sh 5.18.0 --repos "ml-agents,OpenHands"
```
或直接调 pipeline：
```bash
python3 scripts/pipeline.py --version 5.18.0 --repos "ml-agents,OpenHands" --compare
```
完成后看 `runs/<version>/REGRESSION_REPORT.md`：
- **总榜**：总加权分、覆盖、严格分、耗时、token 与基线差值
- **按仓库**：每个仓库一行（仅一个仓库时省略此节）
- **按主题**：架构/功能/运维/构建部署/安全/测试/性能的加权分与差值

常用参数：
- `--no-generate`：跳过生成，要求 `runs/<version>/<repo>/docs` 已存在
- `--skip-existing`：已有 docs/docs_tree/score.raw.json 时跳过对应步骤
- `--no-archive`：不覆盖 `baselines/latest.json`

手动分步：
```bash
python3 scripts/summarize.py --raw runs/<v>/<repo>/score.raw.json --repo <repo> \
    --docs runs/<v>/<repo>/docs --out runs/<v>/<repo>/score.json --version <v>
python3 scripts/merge_runs.py --version <v> --inputs runs/<v>/*/score.json --out runs/<v>/score.json
python3 scripts/compare.py --baseline baselines/latest.json --current runs/<v>/score.json \
    --report runs/<v>/REGRESSION_REPORT.md
```

## 主题维度的口径
官方数据集 v1.0 的 rubrics 只有 `requirements/weight/sub_tasks`，没有主题字段。`summarize.py` 按以下优先级取主题：
1. 判分明细/rubric 中的显式 `theme/category/topic/dimension/area/domain` 字段
2. rubric 数据集里的同名字段
3. `--theme-map` 传入的外部映射（JSON：`{"paths": {"0.1": "安全"}}` 或 `{"0.1": "安全"}`）
4. 内置 7 类关键词规则（`scripts/theme_rules.json`）派生

第 4 种会在报告里标 `source=keyword`，属于启发式归类，不是官方字段；可直接编辑 `theme_rules.json` 调整规则。

## 说明
- 判分口径：CodeWikiBench 官方 rubric、官方分层加权、同一 DeepSeek judge。
- 单 judge、逐 commit 固定；缺失/出错数据在报告中如实标注，不补造。
- 多仓总分为各仓加权分等权平均；仓库集合与基线不同时总榜只标不可比，逐仓对比交集。
- 该 skill 只做"生成→判分→汇总→对比"，不修改被评测仓库的代码。
