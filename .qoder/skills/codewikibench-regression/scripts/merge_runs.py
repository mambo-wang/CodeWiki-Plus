#!/usr/bin/env python3
"""Merge per-repository score JSON files into one run summary."""
from __future__ import annotations

import argparse
import sys

import common


def repo_table(summary):
    lines = ["| 仓库 | Commit | 加权分 | 覆盖 | 严格 | 叶子 |",
             "|---|---|---|---|---|---|"]
    for name, data in (summary.get("by_repo") or {}).items():
        score = "—" if data.get("weighted_score") is None else f"{data['weighted_score']:.2f}"
        lines.append(
            f"| {name} | `{str(data.get('commit', ''))[:7]}` | {score} | "
            f"{data.get('coverage', '—')} | {data.get('strict', '—')} | {data.get('leaves', '—')} |"
        )
    return "\n".join(lines)


def theme_table(summary, order):
    by_theme = summary.get("by_theme") or {}
    if not by_theme:
        return "（无主题数据）"
    names = sorted(by_theme, key=lambda name: (order.index(name) if name in order else len(order), name))
    lines = ["| 主题 | 加权分 | 覆盖 | 严格 | 叶子 | 来源 |",
             "|---|---|---|---|---|---|"]
    for name in names:
        data = by_theme[name]
        score = "—" if data.get("weighted_score") is None else f"{data['weighted_score']:.2f}"
        lines.append(
            f"| {name} | {score} | {data.get('coverage', '—')} | {data.get('strict', '—')} | "
            f"{data.get('leaves', 0)} | {data.get('source', '—')} |"
        )
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description="合并多个仓库的 score.json")
    parser.add_argument("--version", required=True)
    parser.add_argument("--inputs", nargs="+", required=True, help="单仓 score.json 列表")
    parser.add_argument("--out", required=True)
    parser.add_argument("--date")
    parser.add_argument("--note", action="append", default=[], help="附加到汇总 notes")
    args = parser.parse_args()

    repos = []
    seen = set()
    for path in args.inputs:
        try:
            data = common.load_json(path)
        except (OSError, ValueError) as exc:
            print(f"[!] 读取 {path} 失败：{exc}", file=sys.stderr)
            return 2
        if not isinstance(data, dict):
            print(f"[!] {path} 不是 JSON 对象", file=sys.stderr)
            return 2
        batch = list((data.get("by_repo") or {}).values()) if data.get("by_repo") else [data]
        for item in batch:
            name = item.get("repo") or "unknown"
            if name in seen:
                print(f"[!] 仓库重复：{name}", file=sys.stderr)
                return 2
            seen.add(name)
            repos.append(item)

    try:
        summary = common.merge_repo_summaries(repos, version=args.version,
                                              date=args.date, notes=args.note)
    except common.DatasetError as exc:
        print(f"[!] {exc}", file=sys.stderr)
        return 2

    common.write_json(args.out, summary)
    order = common.theme_order()
    print(f"版本：{summary['version']} | 仓库：{', '.join(summary['repos'])}")
    print(f"总加权分（等权平均）：{summary['weighted_score']} | 覆盖：{summary['coverage']} | "
          f"严格：{summary['strict']}")
    print()
    print(repo_table(summary))
    print()
    print(theme_table(summary, order))
    print(f"\n[ok] -> {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
