#!/usr/bin/env python3
"""Compare a regression run with a baseline.

Compares the overall score, per-repository scores (when more than one
repository is present) and per-theme weighted scores. Missing dimensions are
reported as missing, never invented.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import common


def repo_map(data):
    if isinstance(data.get("by_repo"), dict) and data["by_repo"]:
        result = {}
        for name, item in data["by_repo"].items():
            row = dict(item)
            row.setdefault("repo", name)
            result[name] = row
        return result
    name = data.get("repo")
    if not name and isinstance(data.get("repos"), list) and data["repos"]:
        name = data["repos"][0]
    if not name:
        target = str(data.get("target", ""))
        name = target.split("@", 1)[0] if "@" in target else (target or "repo")
    return {name: data}


def fmt_score(value):
    return "—" if not isinstance(value, (int, float)) else f"{value:.2f}"


def fmt_value(value):
    if value is None:
        return "—"
    if isinstance(value, float):
        return f"{value:.2f}"
    if isinstance(value, int):
        return f"{value:,}"
    return str(value)


def fmt_diff(base, current, digits=2):
    if not isinstance(base, (int, float)) or not isinstance(current, (int, float)):
        return "—"
    return f"{current - base:+.{digits}f}"


def delta(base, current):
    if not isinstance(base, (int, float)) or not isinstance(current, (int, float)):
        return None
    return current - base


def theme_names(baseline, current, order):
    names = list(dict.fromkeys(list(baseline) + list(current)))
    return sorted(names, key=lambda name: (order.index(name) if name in order else len(order), name))


def main():
    parser = argparse.ArgumentParser(description="对比基线与本次回归结果")
    parser.add_argument("--baseline", required=True)
    parser.add_argument("--current", required=True)
    parser.add_argument("--score-drop", type=float, default=2.0)
    parser.add_argument("--theme-score-drop", type=float, default=None,
                        help="主题加权分下降告警阈值（默认与 --score-drop 相同）")
    parser.add_argument("--time-increase", type=float, default=0.30)
    parser.add_argument("--min-theme-leaves", type=int, default=3,
                        help="主题少于该叶子数时只展示、不告警")
    parser.add_argument("--report", help="写入 Markdown 报告")
    parser.add_argument("--quiet", action="store_true", help="只输出告警与结论")
    parser.add_argument("--fail-on-alert", action="store_true", help="触发告警时退出码为 1")
    args = parser.parse_args()

    theme_drop = args.score_drop if args.theme_score_drop is None else args.theme_score_drop
    try:
        baseline = common.load_json(args.baseline)
        current = common.load_json(args.current)
    except (OSError, ValueError) as exc:
        print(f"[!] 读取失败：{exc}", file=sys.stderr)
        return 2

    b_repos = repo_map(baseline)
    c_repos = repo_map(current)
    b_themes = baseline.get("by_theme") or {}
    c_themes = current.get("by_theme") or {}
    order = common.theme_order()
    warns = []
    notes = []

    total_comparable = set(b_repos) == set(c_repos)
    b_total = baseline.get("weighted_score")
    c_total = current.get("weighted_score")
    total_drop = delta(b_total, c_total)
    if not total_comparable:
        notes.append(
            f"基线仓库集合 [{', '.join(b_repos)}] 与本次 [{', '.join(c_repos)}] 不同，"
            "总榜不做差值与告警；仅对交集仓库做逐仓对比。"
        )
    elif total_drop is not None and -total_drop >= args.score_drop:
        warns.append(f"质量回归：总加权分下降 {-total_drop:.2f} 分（≥ {args.score_drop}）")

    for name in sorted(set(b_repos) & set(c_repos)):
        drop = delta(b_repos[name].get("weighted_score"), c_repos[name].get("weighted_score"))
        if drop is not None and -drop >= args.score_drop:
            warns.append(f"仓库 {name}：加权分下降 {-drop:.2f} 分（≥ {args.score_drop}）")

    theme_comparable = bool(b_themes) and bool(c_themes) and total_comparable
    if not b_themes:
        notes.append("基线没有主题维度数据（by_theme 为空或 unavailable），按主题对比不可用；本次主题分数仅作展示。")
    if not c_themes:
        notes.append("本次结果没有主题维度数据（by_theme 为空），无法按主题对比。")
    if b_themes and c_themes and not total_comparable:
        notes.append("本次与基线的仓库集合不同，主题加权分的汇总口径不同，不做主题差值与告警；本次主题分数仅作展示。")
    if theme_comparable:
        for name in theme_names(b_themes, c_themes, order):
            b_data = b_themes.get(name) or {}
            c_data = c_themes.get(name) or {}
            drop = delta(b_data.get("weighted_score"), c_data.get("weighted_score"))
            leaves = min(int(b_data.get("leaves", 0) or 0), int(c_data.get("leaves", 0) or 0))
            if drop is not None and leaves >= args.min_theme_leaves and -drop >= theme_drop:
                warns.append(
                    f"主题 {name}：加权分下降 {-drop:.2f} 分（≥ {theme_drop}，叶子 {leaves}）"
                )

    b_duration = baseline.get("duration_s")
    c_duration = current.get("duration_s")
    if isinstance(b_duration, (int, float)) and isinstance(c_duration, (int, float)) and b_duration > 0:
        increase = (c_duration - b_duration) / b_duration
        if increase >= args.time_increase:
            warns.append(f"性能回退：总耗时上升 {increase * 100:.1f}%（≥ {args.time_increase * 100:.0f}%）")

    b_version = baseline.get("version", "baseline")
    c_version = current.get("version", "current")
    lines = []
    lines.append(f"# CodeWikiBench 回归报告：{c_version} vs {b_version}")
    lines.append("")
    lines.append(f"- 基线：`{args.baseline}`（{b_version}，{baseline.get('date', '日期未知')}）")
    lines.append(f"- 本次：`{args.current}`（{c_version}，{current.get('date', '日期未知')}）")
    lines.append(f"- 本次仓库：{', '.join(c_repos)}")
    lines.append(f"- 基线仓库：{', '.join(b_repos)}")
    lines.append("")

    lines.append("## 总榜")
    lines.append("")
    lines.append("| 指标 | 基线 | 本次 | 差值 |")
    lines.append("|---|---|---|---|")
    rows = [
        ("加权分（百分制）", b_total, c_total, True),
        ("叶子覆盖", baseline.get("coverage"), current.get("coverage"), False),
        ("严格分", baseline.get("strict"), current.get("strict"), False),
        ("页数", baseline.get("pages"), current.get("pages"), False),
        ("字符数", baseline.get("chars"), current.get("chars"), False),
        ("耗时(s)", baseline.get("duration_s"), current.get("duration_s"), False),
        ("token", baseline.get("tokens"), current.get("tokens"), False),
    ]
    for label, b_value, c_value, numeric in rows:
        diff = fmt_diff(b_value, c_value) if numeric and total_comparable else "—"
        lines.append(f"| {label} | {fmt_value(b_value)} | {fmt_value(c_value)} | {diff} |")
    if not total_comparable:
        lines.append("")
        lines.append("> 总榜不可比：本次与基线的仓库集合不同，未计算总差值，也未触发总榜告警。")
    elif total_drop is not None:
        status = "⚠ 下降" if -total_drop >= args.score_drop else "—"
        lines.append("")
        lines.append(f"> 总加权分差值 {total_drop:+.2f}；阈值状态：{status}。")
    lines.append("")

    if len(c_repos) > 1 or len(b_repos) > 1:
        lines.append("## 按仓库")
        lines.append("")
        lines.append("| 仓库 | Commit | 基线加权 | 本次加权 | 差值 | 本次覆盖 | 本次严格 | 状态 |")
        lines.append("|---|---|---|---|---|---|---|---|")
        for name in dict.fromkeys(list(b_repos) + list(c_repos)):
            b_data = b_repos.get(name)
            c_data = c_repos.get(name)
            if b_data is None:
                status = "无基线"
            elif c_data is None:
                status = "本次未测"
            else:
                drop = delta(b_data.get("weighted_score"), c_data.get("weighted_score"))
                status = "⚠ 回归" if drop is not None and -drop >= args.score_drop else "—"
            commit = (c_data or b_data or {}).get("commit", "")
            lines.append(
                f"| {name} | `{str(commit)[:7]}` | "
                f"{fmt_score((b_data or {}).get('weighted_score'))} | "
                f"{fmt_score((c_data or {}).get('weighted_score'))} | "
                f"{fmt_diff((b_data or {}).get('weighted_score'), (c_data or {}).get('weighted_score'))} | "
                f"{(c_data or {}).get('coverage', '—')} | {(c_data or {}).get('strict', '—')} | {status} |"
            )
        lines.append("")

    lines.append("## 按主题")
    lines.append("")
    if not c_themes:
        lines.append("本次结果没有主题数据，无法汇总。")
    elif not b_themes:
        lines.append("基线未保存逐条判分明细，`by_theme` 不可用；下表仅展示本次主题分数，不做差值/告警。")
        lines.append("")
        lines.append("| 主题 | 本次加权 | 本次覆盖 | 叶子 | 来源 |")
        lines.append("|---|---|---|---|---|")
        for name in theme_names({}, c_themes, order):
            data = c_themes[name]
            lines.append(
                f"| {name} | {fmt_score(data.get('weighted_score'))} | {data.get('coverage', '—')} | "
                f"{data.get('leaves', 0)} | {data.get('source', '—')} |"
            )
    elif not total_comparable:
        lines.append("本次与基线的仓库集合不同，主题汇总口径不同；下表仅展示本次主题分数，不做差值/告警。")
        lines.append("")
        lines.append("| 主题 | 本次加权 | 本次覆盖 | 叶子 | 来源 |")
        lines.append("|---|---|---|---|---|")
        for name in theme_names({}, c_themes, order):
            data = c_themes[name]
            lines.append(
                f"| {name} | {fmt_score(data.get('weighted_score'))} | {data.get('coverage', '—')} | "
                f"{data.get('leaves', 0)} | {data.get('source', '—')} |"
            )
    else:
        lines.append("| 主题 | 基线加权 | 本次加权 | 差值 | 本次覆盖 | 叶子 | 来源 | 状态 |")
        lines.append("|---|---|---|---|---|---|---|---|")
        for name in theme_names(b_themes, c_themes, order):
            b_data = b_themes.get(name) or {}
            c_data = c_themes.get(name) or {}
            drop = delta(b_data.get("weighted_score"), c_data.get("weighted_score"))
            leaves = min(int(b_data.get("leaves", 0) or 0), int(c_data.get("leaves", 0) or 0))
            if b_data.get("weighted_score") is None:
                status = "无基线"
            elif c_data.get("weighted_score") is None:
                status = "本次未测"
            elif drop is not None and leaves >= args.min_theme_leaves and -drop >= theme_drop:
                status = "⚠ 回归"
            else:
                status = "—"
            lines.append(
                f"| {name} | {fmt_score(b_data.get('weighted_score'))} | "
                f"{fmt_score(c_data.get('weighted_score'))} | "
                f"{fmt_diff(b_data.get('weighted_score'), c_data.get('weighted_score'))} | "
                f"{c_data.get('coverage', '—')} | {leaves or '—'} | {c_data.get('source', '—')} | {status} |"
            )
        lines.append("")
        lines.append(f"> 主题告警阈值：下降 ≥ {theme_drop} 分，且该主题在基线与本次都至少有 "
                     f"{args.min_theme_leaves} 条叶子。")
    lines.append("")

    lines.append("## 告警")
    lines.append("")
    if warns:
        for warning in warns:
            lines.append(f"- **{warning}**")
    else:
        lines.append("- 未触发回归阈值。")
    lines.append("")

    lines.append("## 口径与局限")
    lines.append("")
    lines.append("- 单一 judge：每个仓库、每个版本只用同一 DeepSeek judge 判一次；没有多 judge 共识与方差，"
                 "分数对 judge 波动敏感。")
    lines.append("- 逐 commit 固定：每个仓库按官方数据集的 `repo_url + commit_id` 固定，"
                 "不同 commit 或不同 rubric 版本之间不可直接比较。")
    lines.append("- 缺失数据如实标注：判分出错按官方约定 `score=0` 并计数；确实没有判分的叶子不计入加权分，"
                 "不按 0 分补造；覆盖/严格分的分母仍为全部叶子。")
    lines.append("- 主题维度：官方数据集 v1.0 的 rubrics 只有 `requirements/weight/sub_tasks`，没有主题字段。"
                 "本报告优先使用判分明细或 rubric 中的显式 `theme/category/topic/dimension` 字段；"
                 "没有显式字段时用内置 7 类关键词规则派生（表格中 `source=keyword`），属于启发式归类。")
    lines.append("- 跨仓总分为各仓官方加权分的等权平均（`macro_equal_repo`）；单仓时总榜就是该仓得分。")
    lines.append("- 页面数/字符数来自生成目录；耗时与 token 来自各仓 harness 的 metrics；缺失时标 `—`，不做估算。")
    for note in current.get("notes") or []:
        lines.append(f"- 本次备注：{note}")
    for note in notes:
        lines.append(f"- {note}")
    lines.append("")

    report = "\n".join(lines)
    if args.report:
        path = Path(args.report)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(report + "\n", encoding="utf-8")

    if args.quiet:
        if warns:
            print("告警：")
            for warning in warns:
                print(f"- {warning}")
        else:
            print("未触发回归阈值。")
        for note in notes:
            print(f"备注：{note}")
    else:
        print(report)
    if args.report:
        print(f"[ok] 报告 -> {args.report}")

    if warns and args.fail_on_alert:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
