#!/usr/bin/env python3
"""Run the fixed CodeWikiBench regression pipeline for selected repositories.

The repository list is mandatory: either --repos on the command line or a
non-empty `repos:` list in config.yaml. The skill protocol still requires the
user to choose that list explicitly before this script is invoked.
"""
from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

import common


def split_repos(value):
    if not value:
        return []
    return [part.strip() for part in value.split(",") if part.strip()]


def resolve_path(value, config_dir):
    if not value:
        return ""
    path = Path(value).expanduser()
    if not path.is_absolute():
        path = config_dir / path
    return str(path.resolve())


def command_list(cfg, key):
    value = (cfg.get("commands") or {}).get(key) or []
    if isinstance(value, str):
        raise common.DatasetError(
            f"config.yaml 的 commands.{key} 必须是参数列表（如 [python, script.py, --flag]），不能是字符串"
        )
    return value


def default_convert(cfg, mapping):
    harness = cfg.get("harness_root")
    if not harness:
        raise common.DatasetError(
            "config.yaml 未配置 harness_root，且 commands.convert 为空；无法调用 build_arm_docs.py"
        )
    script = Path(harness) / "build_arm_docs.py"
    if not script.is_file():
        raise common.DatasetError(f"找不到转换脚本：{script}；请在 config.yaml 配置 commands.convert")
    return [sys.executable, str(script), "--input", mapping["docs_dir"], "--output", mapping["docs_tree_dir"]]


def default_judge(cfg, mapping):
    harness = cfg.get("harness_root")
    if not harness:
        raise common.DatasetError(
            "config.yaml 未配置 harness_root，且 commands.judge 为空；无法调用 judge_arms.py"
        )
    script = Path(harness) / "judge_arms.py"
    if not script.is_file():
        raise common.DatasetError(f"找不到判分脚本：{script}；请在 config.yaml 配置 commands.judge")
    return [sys.executable, str(script), "--arm", mapping["run_dir"], "--output", mapping["raw_score"]]


def run_compare(skill_dir, cfg, out_dir, baseline, report):
    compare_script = skill_dir / "compare.py"
    thresholds = cfg.get("thresholds") or {}
    command = [
        sys.executable, str(compare_script),
        "--baseline", baseline,
        "--current", str(out_dir / "score.json"),
        "--score-drop", str(thresholds.get("score_drop", 2.0)),
        "--theme-score-drop", str(thresholds.get("theme_score_drop", thresholds.get("score_drop", 2.0))),
        "--time-increase", str(thresholds.get("time_increase", 0.30)),
        "--min-theme-leaves", str(thresholds.get("min_theme_leaves", 3)),
    ]
    if report:
        command += ["--report", report]
    common.run_command(command)


def main():
    parser = argparse.ArgumentParser(description="按选定仓库执行 CodeWikiBench 回归")
    parser.add_argument("--version", required=True)
    parser.add_argument("--repos", help="逗号分隔的仓库名；为空时读取 config.yaml 的 repos")
    parser.add_argument("--config", default="config.yaml")
    parser.add_argument("--out", help="运行目录（默认 runs/<version>）")
    parser.add_argument("--no-generate", action="store_true", help="跳过生成，要求 docs 已存在")
    parser.add_argument("--skip-existing", action="store_true", help="已有产物时跳过对应步骤")
    parser.add_argument("--theme-map", help="可选主题映射 JSON")
    parser.add_argument("--theme-rules", help="可选主题关键词规则 JSON")
    parser.add_argument("--compare", action="store_true", help="合并后与基线对比并写报告")
    parser.add_argument("--baseline", default="baselines/latest.json")
    parser.add_argument("--report", help="对比报告路径（默认 <out>/REGRESSION_REPORT.md）")
    args = parser.parse_args()

    config_path = Path(args.config)
    if not config_path.is_file():
        print(f"[!] 找不到配置文件：{config_path}", file=sys.stderr)
        return 2
    try:
        cfg = common.load_config(config_path)
    except common.DatasetError as exc:
        print(f"[!] {exc}", file=sys.stderr)
        return 2

    config_dir = config_path.resolve().parent
    skill_dir = Path(__file__).resolve().parent
    for key in ("harness_root", "dataset_path"):
        if cfg.get(key):
            cfg[key] = resolve_path(cfg[key], config_dir)
    if cfg.get("repos_dir"):
        cfg["repos_dir"] = resolve_path(cfg["repos_dir"], config_dir)
    checkouts = {
        name: resolve_path(path, config_dir)
        for name, path in (cfg.get("repo_checkouts") or {}).items()
    }

    cfg_repos = cfg.get("repos") or []
    if isinstance(cfg_repos, str):
        cfg_repos = split_repos(cfg_repos)
    selected = split_repos(args.repos) or list(cfg_repos)
    if not selected:
        print("[!] 未选择仓库。先运行 `python scripts/list_repos.py --checkouts` 让用户多选，"
              "再用 --repos \"repo1,repo2\" 传入。", file=sys.stderr)
        return 2
    selected = list(dict.fromkeys(selected))

    try:
        rows = common.load_dataset_rows(cfg.get("dataset_path"), cfg.get("hf_dataset", "anhnh2002/codewikibench"))
        dataset = {row["repo_name"]: row for row in rows}
        missing = [name for name in selected if name not in dataset]
        if missing:
            raise common.DatasetError(
                f"数据集中找不到仓库：{', '.join(missing)}。可用：{', '.join(sorted(dataset))}"
            )
    except common.DatasetError as exc:
        print(f"[!] {exc}", file=sys.stderr)
        return 2

    out_dir = Path(args.out) if args.out else Path("runs") / args.version
    out_dir = out_dir.expanduser().resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    theme_cfg = cfg.get("theme") or {}
    rules_path = args.theme_rules or theme_cfg.get("rules")
    if rules_path and not Path(rules_path).is_absolute():
        rules_path = str(config_dir / rules_path)
    theme_map_path = args.theme_map or theme_cfg.get("map")
    if theme_map_path and not Path(theme_map_path).is_absolute():
        theme_map_path = str(config_dir / theme_map_path)
    try:
        rules = common.load_theme_rules(rules_path)
        theme_map = common.load_theme_map(theme_map_path)
    except common.DatasetError as exc:
        print(f"[!] {exc}", file=sys.stderr)
        return 2

    manifest = {
        "version": args.version,
        "date": common.today(),
        "skill_version": common.SKILL_VERSION,
        "selection": selected,
        "repos": [],
    }
    summaries = []

    for index, name in enumerate(selected, 1):
        row = dataset[name]
        repo_url = row.get("repo_url", "")
        commit = row.get("commit_id", "")
        repo_dir = checkouts.get(name)
        if not repo_dir and cfg.get("repos_dir"):
            repo_dir = str(Path(cfg["repos_dir"]) / common.slugify(name))
        state = common.checkout_info(repo_dir, commit)
        if state["status"] != "ok":
            hint = {
                "missing": f"git clone {repo_url} {state['path']} && git -C {state['path']} checkout {commit}",
                "commit_mismatch": f"git -C {state['path']} fetch && git -C {state['path']} checkout {commit}",
                "not_git": f"{state['path']} 不是 git 仓库，请换一个独立 checkout",
                "unconfigured": "在 config.yaml 的 repo_checkouts 配置该仓库路径，或配置 repos_dir",
            }.get(state["status"], state["status"])
            print(f"[!] 仓库 {name} 的本地 checkout 未就绪（{state['status']}）。\n    {hint}", file=sys.stderr)
            return 2

        slug = common.slugify(name)
        run_dir = out_dir / slug
        docs_dir = run_dir / "docs"
        docs_tree_dir = run_dir / "docs_tree"
        raw_score = run_dir / "score.raw.json"
        score_path = run_dir / "score.json"
        metrics_path = run_dir / "metrics.json"
        run_dir.mkdir(parents=True, exist_ok=True)
        (run_dir / "meta.txt").write_text(
            f"version={args.version}\nrepo={name}\nrepo_url={repo_url}\ncommit={commit}\n"
            f"date={common.utc_now()}\n",
            encoding="utf-8",
        )

        mapping = {
            "repo": name,
            "repo_url": repo_url,
            "commit": commit,
            "repo_dir": state["path"],
            "run_dir": str(run_dir),
            "docs_dir": str(docs_dir),
            "docs_tree_dir": str(docs_tree_dir),
            "raw_score": str(raw_score),
            "score_json": str(score_path),
            "harness_root": cfg.get("harness_root", ""),
            "version": args.version,
            "date": common.today(),
            "python": sys.executable,
        }
        print(f"\n[{index}/{len(selected)}] {name} @ {commit[:7]} -> {run_dir}", flush=True)

        duration = None
        generate_cmd = command_list(cfg, "generate")
        if args.no_generate or (args.skip_existing and docs_dir.is_dir() and any(docs_dir.iterdir())):
            if not docs_dir.is_dir():
                print(f"[!] 跳过生成但 {docs_dir} 不存在", file=sys.stderr)
                return 2
            print("[skip] 生成（--no-generate 或已有 docs）")
        elif not generate_cmd:
            print(f"[!] config.yaml 的 commands.generate 为空，且 {docs_dir} 不存在。\n"
                  "    请接入 rubric-blind 生成命令，或先用 --no-generate 跳过。", file=sys.stderr)
            return 2
        else:
            command = common.expand_command(generate_cmd, mapping)
            start = time.monotonic()
            try:
                common.run_command(command)
            except Exception as exc:
                print(f"[!] 仓库 {name} 生成失败：{exc}", file=sys.stderr)
                return 2
            duration = round(time.monotonic() - start, 1)

        convert_cmd = command_list(cfg, "convert") or default_convert(cfg, mapping)
        if args.skip_existing and docs_tree_dir.is_dir() and any(docs_tree_dir.iterdir()):
            print("[skip] 转换（已有 docs_tree）")
        else:
            try:
                common.run_command(common.expand_command(convert_cmd, mapping))
            except Exception as exc:
                print(f"[!] 仓库 {name} 转换失败：{exc}", file=sys.stderr)
                return 2

        judge_cmd = command_list(cfg, "judge") or default_judge(cfg, mapping)
        if args.skip_existing and raw_score.is_file():
            print("[skip] 判分（已有 score.raw.json）")
        else:
            try:
                common.run_command(common.expand_command(judge_cmd, mapping))
            except Exception as exc:
                print(f"[!] 仓库 {name} 判分失败：{exc}", file=sys.stderr)
                return 2
        if not raw_score.is_file():
            print(f"[!] 判分结束但未生成 {raw_score}。请检查 commands.judge 的 --output。", file=sys.stderr)
            return 2

        metrics = common.docs_metrics(docs_dir)
        metrics.update(common.load_metrics_file(metrics_path))
        if duration is not None:
            metrics["duration_s"] = duration
        try:
            summary = common.summarize_tree(
                common.load_json(raw_score),
                dataset_rubrics=row.get("rubrics"),
                repo=name,
                repo_url=repo_url,
                commit=commit,
                version=args.version,
                model=cfg.get("gen_model", ""),
                judge=cfg.get("judge_model", ""),
                theme_map=theme_map,
                rules=rules,
                metrics=metrics,
            )
        except common.DatasetError as exc:
            print(f"[!] 仓库 {name} 汇总失败：{exc}", file=sys.stderr)
            return 2
        common.write_json(score_path, summary)
        summaries.append(summary)
        manifest["repos"].append({
            "repo_name": name,
            "repo_url": repo_url,
            "commit_id": commit,
            "checkout": state["path"],
            "run_dir": str(run_dir),
            "score_json": str(score_path),
            "weighted_score": summary.get("weighted_score"),
            "coverage": summary.get("coverage"),
            "strict": summary.get("strict"),
        })
        print(f"[ok] {name}: 加权分 {summary.get('weighted_score')} | 覆盖 {summary.get('coverage')} | "
              f"严格 {summary.get('strict')} | 主题 {len(summary.get('by_theme') or {})} 类")

    merged = common.merge_repo_summaries(summaries, version=args.version)
    merged_path = out_dir / "score.json"
    common.write_json(merged_path, merged)
    common.write_json(out_dir / "manifest.json", manifest)
    print(f"\n[ok] 汇总 -> {merged_path}")
    print(f"仓库：{', '.join(merged['repos'])}")
    print(f"总加权分：{merged['weighted_score']} | 覆盖：{merged['coverage']} | 严格：{merged['strict']}")

    if args.compare:
        baseline = resolve_path(args.baseline, config_dir)
        report = args.report or str(out_dir / "REGRESSION_REPORT.md")
        if Path(baseline).is_file():
            run_compare(skill_dir, cfg, out_dir, baseline, report)
        else:
            print(f"[!] 基线不存在：{baseline}，跳过对比。", file=sys.stderr)
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except common.DatasetError as exc:
        print(f"[!] {exc}", file=sys.stderr)
        raise SystemExit(2)
