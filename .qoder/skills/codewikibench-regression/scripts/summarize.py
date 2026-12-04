#!/usr/bin/env python3
"""Normalize one repository's judge details into the skill score schema.

Input is the official CodeWikiBench judge output (list of scored rubric trees,
or {"rubrics": [...]}) or an existing summary. Output adds:
- official weighted score, coverage, strict score;
- by_theme weighted scores (explicit theme field > rubric dataset field >
  theme-map > keyword-derived classification);
- metrics from docs/metrics.json/CLI.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import common


def theme_table(by_theme, order=None):
    if not by_theme:
        return ["（无主题数据）"]
    order = order or []
    names = list(by_theme)
    names.sort(key=lambda name: (order.index(name) if name in order else len(order), name))
    lines = ["| 主题 | 加权分 | 覆盖 | 严格 | 叶子 | 来源 |",
             "|---|---|---|---|---|---|"]
    for name in names:
        data = by_theme[name]
        score = "—" if data.get("weighted_score") is None else f"{data['weighted_score']:.2f}"
        lines.append(
            f"| {name} | {score} | {data.get('coverage', '—')} | {data.get('strict', '—')} | "
            f"{data.get('leaves', 0)} | {data.get('source', '—')} |"
        )
    return lines


def main():
    parser = argparse.ArgumentParser(description="把单仓判分明细归一化为 skill score JSON")
    parser.add_argument("--raw", required=True, help="judge 输出（官方 rubric 树或已有 summary）")
    parser.add_argument("--repo", required=True, help="数据集中的仓库名")
    parser.add_argument("--out", required=True, help="输出 score.json")
    parser.add_argument("--version", default="", help="被测 CodeWiki-Plus 版本")
    parser.add_argument("--commit", default="", help="覆盖数据集里的 commit（一般不要改）")
    parser.add_argument("--repo-url", default="", help="覆盖数据集里的 repo_url")
    parser.add_argument("--model", default="", help="写页模型")
    parser.add_argument("--judge", default="", help="judge 模型")
    parser.add_argument("--rubrics", help="rubric JSON（默认从数据集按仓库名读取）")
    parser.add_argument("--dataset", help="覆盖 config.yaml 的 dataset_path")
    parser.add_argument("--config", default="config.yaml")
    parser.add_argument("--docs", help="生成文档目录，用于统计页数/字符数")
    parser.add_argument("--metrics", help="metrics.json（pages/chars/duration_s/tokens）")
    parser.add_argument("--pages", type=int)
    parser.add_argument("--chars", type=int)
    parser.add_argument("--duration-s", type=float)
    parser.add_argument("--tokens", type=int)
    parser.add_argument("--theme-map", help="可选主题映射 JSON（path/requirements -> theme）")
    parser.add_argument("--theme-rules", help="可选主题关键词规则 JSON")
    parser.add_argument("--date", help="覆盖日期（YYYY-MM-DD）")
    args = parser.parse_args()

    cfg = {}
    if Path(args.config).is_file():
        try:
            cfg = common.load_config(args.config)
        except common.DatasetError as exc:
            print(f"[!] {exc}", file=sys.stderr)
            return 2

    dataset_path = args.dataset or cfg.get("dataset_path")
    hf_dataset = cfg.get("hf_dataset", "anhnh2002/codewikibench")
    row = None
    if args.rubrics:
        rubrics = common.load_json(args.rubrics)
    else:
        try:
            rows = common.load_dataset_rows(dataset_path, hf_dataset)
            row = common.find_row(rows, args.repo)
        except common.DatasetError as exc:
            print(f"[!] {exc}", file=sys.stderr)
            return 2
        rubrics = row.get("rubrics")

    repo_url = args.repo_url or (row or {}).get("repo_url", "")
    commit = args.commit or (row or {}).get("commit_id", "")
    if not commit:
        print("[!] 缺少 commit：数据集中没有 commit_id，请用 --commit 指定固定 commit", file=sys.stderr)
        return 2

    raw = common.load_json(args.raw)
    metrics = common.docs_metrics(args.docs)
    metrics.update(common.load_metrics_file(args.metrics))
    for key, value in (("pages", args.pages), ("chars", args.chars),
                       ("duration_s", args.duration_s), ("tokens", args.tokens)):
        if value is not None:
            metrics[key] = value

    theme_cfg = cfg.get("theme") or {}
    rules_path = args.theme_rules or theme_cfg.get("rules")
    if rules_path and not Path(rules_path).is_absolute():
        rules_path = str(Path(args.config).resolve().parent / rules_path)
    theme_map_path = args.theme_map or theme_cfg.get("map")
    if theme_map_path and not Path(theme_map_path).is_absolute():
        theme_map_path = str(Path(args.config).resolve().parent / theme_map_path)

    try:
        rules = common.load_theme_rules(rules_path)
        theme_map = common.load_theme_map(theme_map_path)
        summary = common.summarize_tree(
            raw,
            dataset_rubrics=rubrics,
            repo=args.repo,
            repo_url=repo_url,
            commit=commit,
            version=args.version,
            model=args.model or cfg.get("gen_model", ""),
            judge=args.judge or cfg.get("judge_model", ""),
            date=args.date,
            theme_map=theme_map,
            rules=rules,
            metrics=metrics,
        )
    except common.DatasetError as exc:
        print(f"[!] {exc}", file=sys.stderr)
        return 2

    common.write_json(args.out, summary)
    print(f"仓库：{summary.get('repo')} @ {str(summary.get('commit', ''))[:7]}")
    print(f"加权分：{summary.get('weighted_score')} | 覆盖：{summary.get('coverage')} | "
          f"严格：{summary.get('strict')} | 叶子：{summary.get('leaves')}")
    print(f"主题来源：{summary.get('theme_sources')}")
    print()
    print("\n".join(theme_table(summary.get("by_theme"), common.theme_order(rules_path))))
    print(f"\n[ok] -> {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
