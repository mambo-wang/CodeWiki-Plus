"""确定性的页内退化检查：重复正文、无标点循环与异常膨胀。"""

from __future__ import annotations

import re
import unicodedata
from collections import Counter, defaultdict
from typing import Any

_DEFAULTS: dict[str, int | float] = {
    "min_repeated_chars": 200,
    "paragraph_repeat_ratio": 0.05,
    "sentence_repeat_ratio": 0.10,
    "short_line_repeat_ratio": 0.20,
    "short_line_min_occurrences": 9,
    "growth_min_chars": 16000,
    "growth_multiplier": 4,
}

_FENCE_OPEN_RE = re.compile(r"^[ \t]*(`{3,}|~{3,})")
_HEADING_RE = re.compile(r"^[ \t]{0,3}#{1,6}[ \t]+")
_TABLE_SEPARATOR_RE = re.compile(
    r"^[ \t]*\|?[ \t]*:?-{3,}:?[ \t]*(?:\|[ \t]*:?-{3,}:?[ \t]*)+\|?[ \t]*$"
)
_SENTENCE_SPLIT_RE = re.compile(r"(?<=[。！？!?；;])\s*|(?<=\.)\s+")


def page_degeneration_settings(
    schema: dict[str, Any] | None,
) -> tuple[bool, str, dict[str, int | float]]:
    """解析 lint 与写后自检共用的启用状态、严重级别和阈值。"""
    enabled = True
    severity = "warning"
    options = dict(_DEFAULTS)
    if not isinstance(schema, dict):
        return enabled, severity, options
    lint = schema.get("lint")
    config = lint.get("page_degeneration") if isinstance(lint, dict) else None
    if not isinstance(config, dict):
        return enabled, severity, options

    enabled = bool(config.get("enabled", True))
    configured_severity = config.get("severity", "warning")
    if configured_severity in ("info", "warning", "error"):
        severity = str(configured_severity)

    for key, default in _DEFAULTS.items():
        if key not in config or isinstance(config[key], bool):
            continue
        value = config[key]
        if not isinstance(value, (int, float)) or value < 0:
            continue
        if key.endswith("_ratio") and value > 1:
            continue
        if key in {"min_repeated_chars", "short_line_min_occurrences", "growth_min_chars"}:
            if value < 1:
                continue
            options[key] = int(value)
        elif key == "growth_multiplier":
            if value < 1:
                continue
            options[key] = value
        else:
            options[key] = value
    return enabled, severity, options


def _blank_line(line: str) -> str:
    return "\n" if line.endswith(("\n", "\r")) else ""


def _mask_ignored_markdown(content: str) -> str:
    lines = content.splitlines(keepends=True)
    frontmatter_end = -1
    if lines and lines[0].strip() == "---":
        for index in range(1, len(lines)):
            if lines[index].strip() == "---":
                frontmatter_end = index
                break

    table_lines: set[int] = set()
    for index, line in enumerate(lines):
        if not _TABLE_SEPARATOR_RE.match(line.rstrip("\r\n")):
            continue
        start = index - 1 if index > 0 and "|" in lines[index - 1] else index
        end = index + 1
        while end < len(lines) and "|" in lines[end] and lines[end].strip():
            end += 1
        table_lines.update(range(start, end))

    visible: list[str] = []
    fence_char = ""
    fence_len = 0
    for index, line in enumerate(lines):
        stripped = line.rstrip("\r\n")
        if index <= frontmatter_end:
            visible.append(_blank_line(line))
            continue
        if fence_char:
            visible.append(_blank_line(line))
            if re.fullmatch(rf"[ \t]*{re.escape(fence_char)}{{{fence_len},}}[ \t]*", stripped):
                fence_char = ""
                fence_len = 0
            continue
        fence = _FENCE_OPEN_RE.match(line)
        if fence:
            marker = fence.group(1)
            fence_char = marker[0]
            fence_len = len(marker)
            visible.append(_blank_line(line))
            continue
        if (
            index in table_lines
            or _HEADING_RE.match(line)
            or stripped.lstrip().startswith("|")
            or stripped.rstrip().endswith("|")
        ):
            visible.append(_blank_line(line))
        else:
            visible.append(line)
    return "".join(visible)


def _normalize(text: str) -> str:
    normalized = unicodedata.normalize("NFKC", text).casefold()
    return "".join(char for char in normalized if char.isalnum())


def _iter_paragraphs(text: str):
    lines = text.splitlines()
    paragraph: list[str] = []
    start = 0
    for line_number, line in enumerate(lines, start=1):
        if line.strip():
            if not paragraph:
                start = line_number
            paragraph.append(line.strip())
        elif paragraph:
            yield start, " ".join(paragraph)
            paragraph = []
    if paragraph:
        yield start, " ".join(paragraph)


def _issue(
    kind: str,
    severity: str,
    line: int,
    message: str,
    suggestion: str,
    **details: Any,
) -> dict[str, Any]:
    return {
        "kind": kind,
        "severity": severity,
        "line": line,
        "message": message,
        "suggestion": suggestion,
        **details,
    }


def _repetition_issue(
    kind: str,
    severity: str,
    line: int,
    label: str,
    occurrences: int,
    repeated_chars: int,
    ratio: float,
    suggestion: str,
) -> dict[str, Any]:
    return _issue(
        kind,
        severity,
        line,
        f"{label}出现 {occurrences} 次，重复 {repeated_chars} 字符（占正文 {ratio:.1%}）",
        suggestion,
        occurrences=occurrences,
        repeated_chars=repeated_chars,
        ratio=round(ratio, 4),
    )


def inspect_page_degeneration(
    content: str,
    schema: dict[str, Any] | None = None,
    *,
    source_char_count: int | None = None,
) -> list[dict[str, Any]]:
    """返回页内退化告警；未知源长度时不判定相对膨胀。"""
    enabled, severity, options = page_degeneration_settings(schema)
    if not enabled:
        return []

    visible = _mask_ignored_markdown(content)
    paragraphs = list(_iter_paragraphs(visible))
    normalized_paragraphs = [(_line, _normalize(text)) for _line, text in paragraphs]
    total_chars = sum(len(text) for _, text in normalized_paragraphs)
    if total_chars == 0:
        return []

    issues: list[dict[str, Any]] = []
    paragraph_groups: dict[str, list[int]] = defaultdict(list)
    for line, text in normalized_paragraphs:
        if len(text) >= 40:
            paragraph_groups[text].append(line)
    for text, occurrences in paragraph_groups.items():
        if len(occurrences) < 2:
            continue
        repeated_chars = len(text) * (len(occurrences) - 1)
        ratio = repeated_chars / total_chars
        if repeated_chars >= int(options["min_repeated_chars"]) and ratio >= float(
            options["paragraph_repeat_ratio"]
        ):
            issues.append(
                _repetition_issue(
                    "repeated_paragraph",
                    severity,
                    occurrences[1],
                    "正文重复段落",
                    len(occurrences),
                    repeated_chars,
                    ratio,
                    "合并或删减重复段落，只保留一次完整说明。",
                )
            )

    if not any(issue["kind"] == "repeated_paragraph" for issue in issues):
        sentence_groups: dict[str, list[int]] = defaultdict(list)
        for line_number, line in enumerate(visible.splitlines(), start=1):
            for sentence in _SENTENCE_SPLIT_RE.split(line):
                normalized = _normalize(sentence)
                if len(normalized) >= 40:
                    sentence_groups[normalized].append(line_number)
        for text, occurrences in sentence_groups.items():
            if len(occurrences) < 2:
                continue
            repeated_chars = len(text) * (len(occurrences) - 1)
            ratio = repeated_chars / total_chars
            if repeated_chars >= int(options["min_repeated_chars"]) and ratio >= float(
                options["sentence_repeat_ratio"]
            ):
                issues.append(
                    _repetition_issue(
                        "repeated_sentence",
                        severity,
                        occurrences[1],
                        "正文长句",
                        len(occurrences),
                        repeated_chars,
                        ratio,
                        "删除重复长句，或把第二次出现改为对首次说明的引用。",
                    )
                )

    short_groups: dict[str, list[int]] = defaultdict(list)
    for line_number, line in enumerate(visible.splitlines(), start=1):
        normalized = _normalize(line)
        if 8 <= len(normalized) <= 39:
            short_groups[normalized].append(line_number)
    ignored_occurrences = int(options["short_line_min_occurrences"]) - 1
    for text, occurrences in short_groups.items():
        extra_occurrences = max(0, len(occurrences) - ignored_occurrences)
        if extra_occurrences == 0:
            continue
        repeated_chars = len(text) * extra_occurrences
        ratio = repeated_chars / total_chars
        if repeated_chars >= int(options["min_repeated_chars"]) and ratio >= float(
            options["short_line_repeat_ratio"]
        ):
            issues.append(
                _repetition_issue(
                    "repeated_short_line",
                    severity,
                    occurrences[ignored_occurrences],
                    "正文短行",
                    len(occurrences),
                    repeated_chars,
                    ratio,
                    "合并重复短行；合法枚举应保留各自不同的键、值或条件。",
                )
            )

    for line_number, line in enumerate(visible.splitlines(), start=1):
        if any(unicodedata.category(char).startswith("P") for char in line):
            continue
        normalized = _normalize(line)
        if len(normalized) < 1024:
            continue
        blocks = [normalized[index : index + 64] for index in range(0, len(normalized) - 63, 64)]
        counts = Counter(blocks)
        repeated_chars = sum(64 * (count - 2) for count in counts.values() if count > 2)
        if repeated_chars >= 512 and repeated_chars * 2 > len(normalized):
            issues.append(
                _issue(
                    "looping_text",
                    severity,
                    line_number,
                    f"检测到无标点循环文本，重复 {repeated_chars} 字符"
                    f"（占该行 {repeated_chars / len(normalized):.1%}）",
                    "终止循环并补回缺失的事实、约束或结束条件。",
                    repeated_chars=repeated_chars,
                    ratio=round(repeated_chars / len(normalized), 4),
                )
            )
            break

    if (
        isinstance(source_char_count, int)
        and not isinstance(source_char_count, bool)
        and source_char_count > 0
        and total_chars > int(options["growth_min_chars"])
        and total_chars > float(options["growth_multiplier"]) * source_char_count
    ):
        issues.append(
            _issue(
                "abnormal_growth",
                severity,
                1,
                f"正文 {total_chars} 字符，是已知来源 {source_char_count} 字符的"
                f" {total_chars / source_char_count:.1f} 倍，超过异常膨胀阈值",
                "核对来源覆盖与生成范围，删除无来源的扩写；无法取得来源长度时不要启用此判定。",
                output_chars=total_chars,
                source_chars=source_char_count,
                growth_ratio=round(total_chars / source_char_count, 4),
            )
        )

    return issues
