#!/usr/bin/env python3
"""List official CodeWikiBench repositories and fixed commits.

Use this before a regression run: the user must choose one or more repositories
from this list. The output includes full commit IDs and optional local checkout
status.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import common


def main():
    parser = argparse.ArgumentParser(description="列出官方数据集仓库与固定 commit")
    parser.add_argument("--dataset", help="覆盖 config.yaml 的 dataset_path")
    parser.add_argument("--config", default="config.yaml")
    parser.add_argument("--json", action="store_true", help="输出 JSON（供 pipeline/自动化使用）")
    parser.add_argument("--checkouts", action="store_true", help="检查本地 checkout 是否存在且 commit 匹配")
    args = parser.parse_args()

    try:
        cfg = common.load_config(args.config)
    except common.DatasetError as exc:
        print(f"[!] {exc}", file=sys.stderr)
        return 2

    dataset_path = args.dataset or cfg.get("dataset_path")
    hf_dataset = cfg.get("hf_dataset", "anhnh2002/codewikibench")
    try:
        rows = common.load_dataset_rows(dataset_path, hf_dataset)
    except common.DatasetError as exc:
        print(f"[!] {exc}", file=sys.stderr)
        return 2

    checkouts = cfg.get("repo_checkouts") or {}
    repos_dir = cfg.get("repos_dir")
    config_dir = Path(args.config).resolve().parent

    def resolve(value):
        path = Path(value).expanduser()
        if not path.is_absolute():
            path = config_dir / path
        return str(path.resolve())

    checkouts = {name: resolve(path) for name, path in checkouts.items()}
    if repos_dir:
        repos_dir = resolve(repos_dir)
    result = []
    for row in rows:
        items = common.rubric_items(row.get("rubrics"))
        leaves = list(common.iter_leaves(items)) if items else []
        info = {
            "repo_name": row["repo_name"],
            "repo_url": row.get("repo_url", ""),
            "commit_id": row.get("commit_id", ""),
            "top_level_items": len(items),
            "leaves": len(leaves),
            "checkout": "",
            "checkout_status": "",
        }
        if args.checkouts:
            path = checkouts.get(row["repo_name"])
            if not path and repos_dir:
                path = str(Path(repos_dir) / common.slugify(row["repo_name"]))
            state = common.checkout_info(path, row.get("commit_id", ""))
            info["checkout"] = state["path"]
            info["checkout_status"] = state["status"]
        result.append(info)

    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0

    print(f"官方数据集：{dataset_path or hf_dataset}（{len(result)} 个仓库）\n")
    print("| # | 仓库 | Commit | 叶子数 | 本地 checkout |")
    print("|---|---|---|---|---|")
    for index, info in enumerate(result, 1):
        checkout = "—"
        if args.checkouts:
            label = {
                "ok": "✓ 已就绪",
                "missing": "✗ 不存在",
                "commit_mismatch": "✗ commit 不匹配",
                "not_git": "✗ 不是 git 仓库",
                "unconfigured": "未配置",
            }.get(info["checkout_status"], info["checkout_status"])
            checkout = label
            if info["checkout"]:
                checkout += f"（{info['checkout']}）"
        print(f"| {index} | {info['repo_name']} | `{info['commit_id']}` | {info['leaves']} | {checkout} |")
    print("\n请向用户确认要测哪些仓库（可多选），再把选中的仓库名传给 pipeline：")
    print("  python scripts/pipeline.py --version <version> --repos \"ml-agents,OpenHands\"")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
