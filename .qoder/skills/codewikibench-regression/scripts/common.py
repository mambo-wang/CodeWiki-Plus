#!/usr/bin/env python3
"""Shared helpers for the CodeWikiBench regression skill.

Only the Python standard library is required here. Parquet dataset loading is
optional and needs pandas or pyarrow.
"""
from __future__ import annotations

import json
import re
import subprocess
from datetime import datetime, timezone
from pathlib import Path

SKILL_VERSION = "3.0.0"
SCHEMA_VERSION = 2

THEME_KEYS = (
    "theme", "themes", "category", "categories", "topic", "topics",
    "dimension", "dimensions", "area", "domain",
)

UNCLASSIFIED = "未分类"

THEME_ALIASES = {
    "architecture": "架构", "architectural": "架构", "arch": "架构", "架构": "架构",
    "functionality": "功能", "function": "功能", "functional": "功能",
    "feature": "功能", "features": "功能", "capability": "功能", "功能": "功能",
    "operation": "运维", "operations": "运维", "ops": "运维",
    "maintenance": "运维", "运维": "运维",
    "build": "构建部署", "deployment": "构建部署", "deploy": "构建部署",
    "build & deployment": "构建部署", "build/deploy": "构建部署",
    "ci/cd": "构建部署", "构建部署": "构建部署",
    "security": "安全", "safety": "安全", "安全": "安全",
    "test": "测试", "testing": "测试", "qa": "测试", "测试": "测试",
    "performance": "性能", "efficiency": "性能", "性能": "性能",
    "other": "其它", "others": "其它", "其它": "其它", "未分类": UNCLASSIFIED,
}

# Tie-break order: the more specific / risk-relevant theme wins.
THEME_PRIORITY = ["安全", "测试", "性能", "架构", "构建部署", "运维", "功能"]


class DatasetError(RuntimeError):
    pass


def load_config(path="config.yaml"):
    try:
        import yaml  # type: ignore
    except ImportError as exc:
        raise DatasetError("读取 config.yaml 需要 pyyaml：pip install pyyaml") from exc
    config_path = Path(path)
    if not config_path.is_file():
        raise DatasetError(f"找不到配置文件：{config_path}")
    data = yaml.safe_load(config_path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise DatasetError(f"配置文件格式错误：{config_path}")
    return data


def load_json(path):
    with open(path, "r", encoding="utf-8") as fh:
        return json.load(fh)


def write_json(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=2)
        fh.write("\n")


def utc_now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def today():
    return datetime.now(timezone.utc).strftime("%Y-%m-%d")


def _maybe_json(value):
    """Parse a JSON field that may be double-encoded by dataset exports."""
    if isinstance(value, (dict, list)):
        return value
    if isinstance(value, bytes):
        value = value.decode("utf-8")
    if isinstance(value, str):
        text = value.strip()
        if text[:1] in "[\"{":
            try:
                parsed = json.loads(text)
            except json.JSONDecodeError:
                return value
            if isinstance(parsed, str):
                try:
                    parsed = json.loads(parsed)
                except json.JSONDecodeError:
                    return parsed
            return parsed
    return value


def rubric_items(data):
    """Return the rubric list from a dataset row / judge output."""
    data = _maybe_json(data)
    if isinstance(data, dict):
        for key in ("rubrics", "rubric", "items"):
            if key in data:
                return rubric_items(data[key])
        return []
    if isinstance(data, list):
        return data
    return []


def _rows_from_obj(obj):
    if isinstance(obj, list):
        return obj
    if isinstance(obj, dict):
        if "rows" in obj and isinstance(obj["rows"], list):
            rows = []
            for item in obj["rows"]:
                if isinstance(item, dict) and "row" in item and isinstance(item["row"], dict):
                    rows.append(item["row"])
                else:
                    rows.append(item)
            return rows
        if "data" in obj and isinstance(obj["data"], list):
            return obj["data"]
        # mapping repo_name -> row
        values = list(obj.values())
        if values and all(isinstance(v, dict) for v in values):
            rows = []
            for name, value in obj.items():
                row = dict(value)
                row.setdefault("repo_name", name)
                rows.append(row)
            return rows
    raise DatasetError("无法识别的数据集格式：期望 list、{rows:[...]} 或 {repo_name: {...}}")


def _read_parquet(path):
    try:
        import pandas as pd  # type: ignore
        df = pd.read_parquet(path)
        return df.to_dict(orient="records")
    except ImportError:
        pass
    try:
        import pyarrow.parquet as pq  # type: ignore
        return pq.read_table(path).to_pylist()
    except ImportError as exc:
        raise DatasetError(
            f"读取 {path} 需要 pandas 或 pyarrow：pip install pandas pyarrow"
        ) from exc


def _load_one_dataset_file(path):
    path = Path(path)
    suffix = path.suffix.lower()
    if suffix == ".jsonl":
        rows = []
        with open(path, "r", encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if line:
                    rows.append(json.loads(line))
        return rows
    if suffix == ".json":
        return _rows_from_obj(load_json(path))
    if suffix in (".parquet", ".pq"):
        return _read_parquet(path)
    raise DatasetError(f"不支持的数据集文件类型：{path}")


def load_dataset_rows(dataset_path=None, hf_dataset="anhnh2002/codewikibench"):
    """Load official dataset rows from a local export or the HF cache.

    Supported local layouts: a directory containing .jsonl/.json/.parquet, or
    a single such file. No download is attempted when dataset_path is given.
    """
    if dataset_path:
        path = Path(dataset_path).expanduser()
        if not path.exists():
            raise DatasetError(f"数据集路径不存在：{path}")
        files = []
        if path.is_dir():
            for suffix in ("*.jsonl", "*.json", "*.parquet", "*.pq"):
                files.extend(sorted(path.rglob(suffix)))
            files = [f for f in files if not f.name.startswith(".")]
        else:
            files = [path]
        if not files:
            raise DatasetError(f"目录中没有 .jsonl/.json/.parquet 数据集文件：{path}")
        rows = []
        for file in files:
            rows.extend(_load_one_dataset_file(file))
    else:
        try:
            from datasets import load_dataset  # type: ignore
        except ImportError as exc:
            raise DatasetError(
                "未配置 dataset_path，且未安装 datasets。请先按 README 下载官方数据集并设置 "
                "config.yaml 的 dataset_path。"
            ) from exc
        try:
            ds = load_dataset(hf_dataset, split="train")
        except Exception as exc:  # network / cache errors
            raise DatasetError(f"加载 HuggingFace 数据集 {hf_dataset} 失败：{exc}") from exc
        rows = [dict(row) for row in ds]

    normalized = []
    for row in rows:
        if not isinstance(row, dict):
            continue
        name = row.get("repo_name") or row.get("name")
        if not name:
            continue
        item = dict(row)
        item["repo_name"] = str(name)
        item["repo_url"] = str(row.get("repo_url") or row.get("url") or "")
        item["commit_id"] = str(row.get("commit_id") or row.get("commit") or "")
        normalized.append(item)
    if not normalized:
        raise DatasetError("数据集中没有可用的 repo_name 行")
    return normalized


def find_row(rows, repo):
    needle = repo.strip().lower()
    for row in rows:
        if row["repo_name"].lower() == needle:
            return row
    for row in rows:
        url = row.get("repo_url", "").rstrip("/").lower()
        if url.endswith("/" + needle) or url.endswith("--" + needle):
            return row
    available = ", ".join(sorted(r["repo_name"] for r in rows))
    raise DatasetError(f"数据集中找不到仓库「{repo}」。可用仓库：{available}")


def iter_leaves(items, path=(), ancestors=()):
    """Yield leaf dicts with path/requirements/weight/ancestors/node."""
    for index, node in enumerate(items):
        if not isinstance(node, dict):
            continue
        current = path + (index,)
        label = str(current[0]) if len(current) == 1 else ".".join(map(str, current))
        children = node.get("sub_tasks") or node.get("children") or []
        if children:
            yield from iter_leaves(children, current, ancestors + (node,))
        else:
            yield {
                "path": label,
                "requirements": str(node.get("requirements") or node.get("name") or ""),
                "weight": _num(node.get("weight"), 1.0),
                "node": node,
                "ancestors": ancestors,
            }


def _num(value, default=None):
    if isinstance(value, bool):
        return default
    if isinstance(value, (int, float)):
        return float(value)
    if isinstance(value, str):
        try:
            return float(value)
        except ValueError:
            return default
    return default


def normalize_leaf_score(value):
    score = _num(value)
    if score is None:
        return None
    if 1.0 < score <= 100.0:
        score = score / 100.0
    return max(0.0, min(1.0, score))


def leaf_score(node):
    score = normalize_leaf_score(node.get("score"))
    if score is None:
        evaluation = node.get("evaluation")
        if isinstance(evaluation, dict):
            score = normalize_leaf_score(evaluation.get("score"))
    return score


def node_score(node):
    """Score for any node; parents are recomputed from children when possible."""
    children = node.get("sub_tasks") or node.get("children") or []
    if not children:
        return leaf_score(node)
    total = 0.0
    weight = 0.0
    for child in children:
        if not isinstance(child, dict):
            continue
        child_score = node_score(child)
        if child_score is None:
            continue
        child_weight = _num(child.get("weight"), 1.0)
        total += child_score * child_weight
        weight += child_weight
    if weight > 0:
        return total / weight
    return normalize_leaf_score(node.get("score"))


def _theme_from_node(node):
    if not isinstance(node, dict):
        return None
    for container in (node, node.get("metadata"), node.get("evaluation")):
        if not isinstance(container, dict):
            continue
        lowered = {str(k).lower(): v for k, v in container.items()}
        for key in THEME_KEYS:
            if key not in lowered:
                continue
            value = lowered[key]
            if isinstance(value, str) and value.strip():
                return value.strip()
            if isinstance(value, list):
                for item in value:
                    if isinstance(item, str) and item.strip():
                        return item.strip()
            if isinstance(value, dict):
                for subkey in ("name", "label", "value", "theme"):
                    item = value.get(subkey)
                    if isinstance(item, str) and item.strip():
                        return item.strip()
    return None


def normalize_theme(value):
    if not value:
        return None
    text = str(value).strip()
    return THEME_ALIASES.get(text.lower(), THEME_ALIASES.get(text, text))


def explicit_theme(leaf, dataset_leaf=None):
    """Return (theme, source) from explicit fields, nearest node first."""
    node = leaf["node"]
    value = _theme_from_node(node)
    if value:
        return normalize_theme(value), "detail_field"
    for ancestor in reversed(leaf["ancestors"]):
        value = _theme_from_node(ancestor)
        if value:
            return normalize_theme(value), "detail_field"
    if dataset_leaf:
        value = _theme_from_node(dataset_leaf["node"])
        if value:
            return normalize_theme(value), "rubric_field"
        for ancestor in reversed(dataset_leaf["ancestors"]):
            value = _theme_from_node(ancestor)
            if value:
                return normalize_theme(value), "rubric_field"
    return None, None


DEFAULT_THEME_RULES = Path(__file__).with_name("theme_rules.json")


def theme_order(path=None):
    path = Path(path) if path else DEFAULT_THEME_RULES
    if not path.is_file():
        return []
    data = load_json(path)
    return data.get("themes") or list(data.get("rules", {}))


def load_theme_rules(path=None):
    path = Path(path) if path else DEFAULT_THEME_RULES
    if not path.is_file():
        raise DatasetError(f"主题规则文件不存在：{path}")
    data = load_json(path)
    rules = data.get("rules", data)
    compiled = {}
    for theme, patterns in rules.items():
        if not isinstance(patterns, list):
            continue
        compiled[theme] = []
        for pattern in patterns:
            try:
                compiled[theme].append(re.compile(str(pattern), re.IGNORECASE))
            except re.error as exc:
                raise DatasetError(f"主题规则 {path} 中 {theme} 的正则无效：{pattern}（{exc}）") from exc
    if not compiled:
        raise DatasetError(f"主题规则文件没有有效规则：{path}")
    return compiled


def _best_theme(text, rules):
    best = None
    best_score = 0
    for theme, patterns in rules.items():
        hits = sum(1 for pattern in patterns if pattern.search(text))
        if hits > best_score or (hits == best_score and hits > 0 and _priority(theme) < _priority(best)):
            best, best_score = theme, hits
    return best if best_score > 0 else None


def _priority(theme):
    try:
        return THEME_PRIORITY.index(theme)
    except ValueError:
        return len(THEME_PRIORITY)


def classify_theme(leaf, rules):
    text = leaf["requirements"]
    theme = _best_theme(text, rules)
    if theme:
        return theme
    ancestor_text = " ".join(
        str(node.get("requirements") or node.get("name") or "")
        for node in leaf["ancestors"]
    )
    theme = _best_theme(ancestor_text, rules)
    return theme or UNCLASSIFIED


def load_theme_map(path):
    if not path:
        return {}
    data = load_json(path)
    if not isinstance(data, dict):
        raise DatasetError(f"theme-map 必须是 JSON 对象：{path}")
    mapping = {}
    for key in ("paths", "requirements"):
        if isinstance(data.get(key), dict):
            mapping.update({str(k): v for k, v in data[key].items()})
    for key, value in data.items():
        if key in ("paths", "requirements"):
            continue
        if isinstance(value, str):
            mapping[str(key)] = value
    return mapping


def resolve_theme(leaf, dataset_leaf, theme_map, rules):
    theme, source = explicit_theme(leaf, dataset_leaf)
    if theme:
        return theme, source
    if theme_map:
        for key in (leaf["path"], leaf["requirements"]):
            value = theme_map.get(key)
            if isinstance(value, str) and value.strip():
                return normalize_theme(value), "theme_map"
    return normalize_theme(classify_theme(leaf, rules)) or UNCLASSIFIED, "keyword"


def theme_summary(leaf_records):
    """Aggregate leaf records (score/weight/theme) into by_theme."""
    buckets = {}
    for item in leaf_records:
        theme = item["theme"]
        bucket = buckets.setdefault(theme, {
            "weighted_sum": 0.0,
            "weight_sum": 0.0,
            "leaves": 0,
            "covered_leaves": 0,
            "strict_leaves": 0,
            "error_leaves": 0,
            "missing_leaves": 0,
            "sources": {},
        })
        bucket["leaves"] += 1
        bucket["sources"][item["source"]] = bucket["sources"].get(item["source"], 0) + 1
        score = item.get("score")
        if score is None:
            bucket["missing_leaves"] += 1
            continue
        weight = item.get("weight", 1.0)
        bucket["weighted_sum"] += score * weight
        bucket["weight_sum"] += weight
        if score > 0:
            bucket["covered_leaves"] += 1
        if score >= 0.999:
            bucket["strict_leaves"] += 1
        if item.get("error"):
            bucket["error_leaves"] += 1

    result = {}
    for theme, bucket in buckets.items():
        weight_sum = bucket["weight_sum"]
        weighted = (bucket["weighted_sum"] / weight_sum * 100.0) if weight_sum else None
        result[theme] = {
            "weighted_score": round(weighted, 2) if weighted is not None else None,
            "coverage": f"{bucket['covered_leaves']}/{bucket['leaves']}",
            "strict": f"{bucket['strict_leaves']}/{bucket['leaves']}",
            "leaves": bucket["leaves"],
            "covered_leaves": bucket["covered_leaves"],
            "strict_leaves": bucket["strict_leaves"],
            "error_leaves": bucket["error_leaves"],
            "missing_leaves": bucket["missing_leaves"],
            "weight_sum": round(weight_sum, 4),
            "source": _dominant_source(bucket["sources"]),
            "sources": bucket["sources"],
        }
    return result


def _dominant_source(sources):
    if not sources:
        return "unknown"
    if len(sources) > 1:
        return "mixed"
    return next(iter(sources))


def summarize_tree(raw, dataset_rubrics=None, repo="", repo_url="", commit="",
                   version="", model="", judge="", date=None, theme_map=None,
                   rules=None, metrics=None, notes=None):
    """Convert official judge output into the canonical per-repo summary."""
    if isinstance(raw, dict) and raw.get("weighted_score") is not None and not rubric_items(raw):
        summary = dict(raw)
        for key, value in {
            "schema": SCHEMA_VERSION, "skill_version": SKILL_VERSION,
            "version": version, "repo": repo, "repo_url": repo_url,
            "commit": commit, "target": f"{repo}@{commit[:7]}" if repo and commit else repo,
            "date": date or today(), "model": model, "judge": judge,
        }.items():
            if summary.get(key) in (None, ""):
                summary[key] = value
        if not summary.get("by_repo"):
            inner = {k: v for k, v in summary.items() if k != "by_repo"}
            summary["by_repo"] = {repo: inner}
        summary.setdefault("by_theme", None)
        if summary["by_theme"] is None:
            summary.setdefault("by_theme_status", "unavailable")
        return summary

    tree = rubric_items(raw)
    if not tree:
        raise DatasetError("判分明细中找不到 rubric 树（期望 list 或 {rubrics:[...]}）")
    dataset_tree = rubric_items(dataset_rubrics) if dataset_rubrics is not None else None
    dataset_leaves = {}
    if dataset_tree:
        for item in iter_leaves(dataset_tree):
            dataset_leaves[item["path"]] = item
            dataset_leaves.setdefault(item["requirements"], item)

    rules = rules or load_theme_rules()
    theme_map = theme_map or {}
    leaf_records = []
    for leaf in iter_leaves(tree):
        score = leaf_score(leaf["node"])
        evaluation = leaf["node"].get("evaluation") if isinstance(leaf["node"].get("evaluation"), dict) else {}
        error = bool(evaluation.get("error")) or "[EVALUATION ERROR]" in str(evaluation.get("reasoning", ""))
        dataset_leaf = dataset_leaves.get(leaf["path"]) or dataset_leaves.get(leaf["requirements"])
        theme, source = resolve_theme(leaf, dataset_leaf, theme_map, rules)
        leaf_records.append({
            "path": leaf["path"],
            "requirements": leaf["requirements"],
            "weight": leaf["weight"],
            "score": score,
            "error": error,
            "theme": theme,
            "source": source,
        })

    total_leaves = len(leaf_records)
    covered = sum(1 for item in leaf_records if item["score"] is not None and item["score"] > 0)
    strict = sum(1 for item in leaf_records if item["score"] is not None and item["score"] >= 0.999)
    errors = sum(1 for item in leaf_records if item["error"])
    missing = sum(1 for item in leaf_records if item["score"] is None)

    total_weight = 0.0
    total_weighted = 0.0
    top_items = 0
    for node in tree:
        if not isinstance(node, dict):
            continue
        score = node_score(node)
        if score is None:
            continue
        weight = _num(node.get("weight"), 1.0)
        total_weighted += score * weight
        total_weight += weight
        top_items += 1
    weighted_score = round(total_weighted / total_weight * 100.0, 2) if total_weight else None

    metrics = metrics or {}
    sources = {}
    for item in leaf_records:
        sources[item["source"]] = sources.get(item["source"], 0) + 1

    summary = {
        "schema": SCHEMA_VERSION,
        "skill_version": SKILL_VERSION,
        "version": version,
        "repo": repo,
        "repo_url": repo_url,
        "commit": commit,
        "target": f"{repo}@{commit[:7]}" if repo and commit else repo,
        "date": date or today(),
        "model": model,
        "judge": judge,
        "weighted_score": weighted_score,
        "coverage": f"{covered}/{total_leaves}",
        "strict": f"{strict}/{total_leaves}",
        "covered_leaves": covered,
        "leaves": total_leaves,
        "strict_leaves": strict,
        "error_leaves": errors,
        "missing_leaves": missing,
        "pages": metrics.get("pages"),
        "chars": metrics.get("chars"),
        "duration_s": metrics.get("duration_s"),
        "tokens": metrics.get("tokens"),
        "by_theme": theme_summary(leaf_records),
        "theme_sources": sources,
        "top_level_items": top_items,
        "notes": list(notes or []),
    }
    if missing:
        summary["notes"].append(
            f"{missing} 条叶子缺少判分，未计入加权分（不按 0 分补造），覆盖/严格分分母仍为全部叶子。"
        )
    if errors:
        summary["notes"].append(f"{errors} 条叶子判分出错（按官方约定 score=0 并标注 error）。")
    if sources.get("keyword"):
        summary["notes"].append(
            f"{sources['keyword']} 条叶子的主题由内置关键词规则派生（keyword_derived），不是官方 rubric 字段。"
        )
    return summary


def parse_count(value):
    if isinstance(value, str) and "/" in value:
        left, right = value.split("/", 1)
        try:
            return int(left), int(right)
        except ValueError:
            return None, None
    return None, None


def merge_repo_summaries(repos, version="", date=None, notes=None):
    """Merge per-repo summaries into one run summary (macro average)."""
    if not repos:
        raise DatasetError("没有可合并的仓库结果")
    by_repo = {}
    scores = []
    covered = total = strict = errors = missing = 0
    pages = chars = duration = tokens = 0
    have_pages = have_chars = have_duration = have_tokens = False
    metric_missing = {"pages": 0, "chars": 0, "duration_s": 0, "tokens": 0}
    theme_buckets = {}
    all_sources = {}
    all_notes = list(notes or [])

    for repo in repos:
        name = repo.get("repo") or "unknown"
        by_repo[name] = repo
        if repo.get("weighted_score") is not None:
            scores.append(repo["weighted_score"])
        for field, counter in (("covered_leaves", "covered"), ("leaves", "total"),
                               ("strict_leaves", "strict"), ("error_leaves", "errors"),
                               ("missing_leaves", "missing")):
            value = repo.get(field)
            if value is None and field in ("covered_leaves", "leaves", "strict_leaves"):
                left, right = parse_count(repo.get("coverage" if field != "strict_leaves" else "strict"))
                value = left if field != "leaves" else right
            if isinstance(value, (int, float)):
                if counter == "covered":
                    covered += int(value)
                elif counter == "total":
                    total += int(value)
                elif counter == "strict":
                    strict += int(value)
                elif counter == "errors":
                    errors += int(value)
                elif counter == "missing":
                    missing += int(value)
        for field, flag in (("pages", "pages"), ("chars", "chars"),
                            ("duration_s", "duration"), ("tokens", "tokens")):
            value = repo.get(field)
            if isinstance(value, (int, float)):
                if field == "pages":
                    pages += int(value); have_pages = True
                elif field == "chars":
                    chars += int(value); have_chars = True
                elif field == "duration_s":
                    duration += float(value); have_duration = True
                else:
                    tokens += int(value); have_tokens = True
            else:
                metric_missing[field] += 1
        for theme, data in (repo.get("by_theme") or {}).items():
            bucket = theme_buckets.setdefault(theme, {
                "weighted_sum": 0.0, "weight_sum": 0.0, "leaves": 0,
                "covered_leaves": 0, "strict_leaves": 0, "error_leaves": 0,
                "missing_leaves": 0, "sources": {},
            })
            weight_sum = data.get("weight_sum")
            weighted = data.get("weighted_score")
            if weight_sum is None:
                weight_sum = data.get("leaves", 0) or 0
            bucket["weight_sum"] += weight_sum
            if weighted is not None:
                bucket["weighted_sum"] += float(weighted) / 100.0 * weight_sum
            for field in ("leaves", "covered_leaves", "strict_leaves", "error_leaves", "missing_leaves"):
                bucket[field] += int(data.get(field, 0) or 0)
            for source, count in (data.get("sources") or {}).items():
                bucket["sources"][source] = bucket["sources"].get(source, 0) + count
                all_sources[source] = all_sources.get(source, 0) + count
        if repo.get("notes"):
            all_notes.extend(f"[{name}] {note}" for note in repo["notes"])

    by_theme = {}
    for theme, bucket in theme_buckets.items():
        weighted = (bucket["weighted_sum"] / bucket["weight_sum"] * 100.0) if bucket["weight_sum"] else None
        by_theme[theme] = {
            "weighted_score": round(weighted, 2) if weighted is not None else None,
            "coverage": f"{bucket['covered_leaves']}/{bucket['leaves']}",
            "strict": f"{bucket['strict_leaves']}/{bucket['leaves']}",
            "leaves": bucket["leaves"],
            "covered_leaves": bucket["covered_leaves"],
            "strict_leaves": bucket["strict_leaves"],
            "error_leaves": bucket["error_leaves"],
            "missing_leaves": bucket["missing_leaves"],
            "weight_sum": round(bucket["weight_sum"], 4),
            "source": _dominant_source(bucket["sources"]),
            "sources": bucket["sources"],
        }

    repos_with_score = [name for name, data in by_repo.items() if data.get("weighted_score") is not None]
    aggregate = round(sum(scores) / len(scores), 2) if scores else None
    if len(repos_with_score) > 1:
        all_notes.append(
            "跨仓总分为各仓官方加权分的等权平均（macro_equal_repo）；仓库得分仍按各自 rubric 的官方分层加权计算。"
        )
    if len(repos) > 1:
        for field, label in (("pages", "页数"), ("chars", "字符数"),
                             ("duration_s", "耗时"), ("tokens", "token")):
            count = metric_missing[field]
            if not count:
                continue
            if count == len(repos):
                all_notes.append(f"未采集到指标 {label}，未做估算。")
            else:
                all_notes.append(f"{count}/{len(repos)} 个仓库缺少指标 {label}，未做估算。")
    if any(data.get("by_theme_status") == "unavailable" for data in by_repo.values()):
        all_notes.append("至少一个仓库没有逐条判分明细，主题维度可能不完整。")

    summary = {
        "schema": SCHEMA_VERSION,
        "skill_version": SKILL_VERSION,
        "version": version,
        "date": date or today(),
        "repos": list(by_repo.keys()),
        "weighted_score": aggregate,
        "coverage": f"{covered}/{total}",
        "strict": f"{strict}/{total}",
        "covered_leaves": covered,
        "leaves": total,
        "strict_leaves": strict,
        "error_leaves": errors,
        "missing_leaves": missing,
        "pages": pages if have_pages else None,
        "chars": chars if have_chars else None,
        "duration_s": round(duration, 1) if have_duration else None,
        "tokens": tokens if have_tokens else None,
        "aggregation": "single_repo" if len(by_repo) == 1 else "macro_equal_repo",
        "by_repo": by_repo,
        "by_theme": by_theme or None,
        "theme_sources": all_sources,
        "notes": all_notes,
    }
    if not by_theme:
        summary["by_theme_status"] = "unavailable"
        summary["by_theme_note"] = "本次结果没有可用的主题聚合数据。"
    return summary


def checkout_info(path, commit):
    if not path:
        return {"path": "", "status": "unconfigured", "head": ""}
    path = Path(path).expanduser()
    if not path.is_dir():
        return {"path": str(path), "status": "missing", "head": ""}
    try:
        head = subprocess.check_output(
            ["git", "-C", str(path), "rev-parse", "HEAD"],
            stderr=subprocess.DEVNULL, text=True,
        ).strip()
    except (subprocess.CalledProcessError, FileNotFoundError):
        return {"path": str(path), "status": "not_git", "head": ""}
    if commit and not (head.startswith(commit) or commit.startswith(head[:len(commit)])):
        return {"path": str(path), "status": "commit_mismatch", "head": head}
    return {"path": str(path), "status": "ok", "head": head}


def expand_command(command, mapping):
    if not command:
        return []
    result = []
    for arg in command:
        text = str(arg)
        for key, value in mapping.items():
            text = text.replace("{" + key + "}", str(value))
        result.append(text)
    return result


def run_command(command, cwd=None):
    print("+", " ".join(command), flush=True)
    subprocess.run(command, check=True, cwd=cwd)


def slugify(name):
    return re.sub(r"[^A-Za-z0-9._-]+", "-", name).strip("-") or "repo"


def docs_metrics(docs_dir):
    docs_dir = Path(docs_dir) if docs_dir else None
    if not docs_dir or not docs_dir.is_dir():
        return {"pages": None, "chars": None}
    pages = 0
    chars = 0
    for path in docs_dir.rglob("*.md"):
        if not path.is_file():
            continue
        pages += 1
        try:
            chars += len(path.read_text(encoding="utf-8", errors="ignore"))
        except OSError:
            pass
    return {"pages": pages, "chars": chars}


def load_metrics_file(path):
    if not path or not Path(path).is_file():
        return {}
    data = load_json(path)
    if not isinstance(data, dict):
        return {}
    allowed = ("pages", "chars", "duration_s", "tokens")
    return {key: data[key] for key in allowed if key in data}
