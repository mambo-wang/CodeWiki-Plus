"""与具体仓库无关的文档深度契约和检查工具。

本模块定义 CodeWiki 模块页面的“详细”标准、项目 schema 对内置骨架的覆盖方式，
以及写后自检和 lint 如何在不理解目标仓库语义的前提下检查页面。
"""

from __future__ import annotations

import re
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any, Iterable

from codewiki.src.frontmatter import find_frontmatter_end


@dataclass(frozen=True)
class DepthSection:
    """模块文档契约中的一个语义章节。"""

    key: str
    title: str
    aliases: tuple[str, ...]
    description: str
    evidence: str | None = None
    mermaid: bool = False


DEFAULT_LEAF_SECTIONS: tuple[DepthSection, ...] = (
    DepthSection(
        key="positioning",
        title="Positioning and Boundaries",
        aliases=("Module Positioning", "Scope and Boundaries", "定位与边界"),
        description=(
            "State the module's responsibility, explicit non-responsibilities, runtime "
            "entry points, and the boundary it shares with adjacent modules."
        ),
    ),
    DepthSection(
        key="responsibilities",
        title="Component Responsibilities",
        aliases=("Responsibilities", "组件职责"),
        description=(
            "Explain each non-trivial component's concrete behaviour, inputs, outputs, "
            "side effects, and collaboration rules; avoid restating names."
        ),
    ),
    DepthSection(
        key="architecture",
        title="Architecture and Data Flow",
        aliases=("Architecture Overview", "Data Flow", "架构与数据流"),
        description=(
            "Describe the internal structure and trace data or control through the module, "
            "including persistence, messaging, and external boundaries when present."
        ),
    ),
    DepthSection(
        key="call_chain",
        title="Key Call Chains",
        aliases=("Call Chain", "Call Chains", "关键调用链"),
        description=(
            "Trace at least one end-to-end path from entry point through downstream calls, "
            "naming the functions or methods and the conditions that select each branch."
        ),
        evidence="source_range",
    ),
    DepthSection(
        key="implementation",
        title="Detailed Implementation",
        aliases=("Implementation Details", "Implementation", "详细实现"),
        description=(
            "Explain the mechanisms that implement the module's behaviour: algorithms, "
            "state transitions, transaction boundaries, retries, and important edge cases."
        ),
        evidence="source_range",
    ),
    DepthSection(
        key="failure_modes",
        title="Constraints and Failure Modes",
        aliases=("Failure Modes", "Constraints", "约束与失败模式"),
        description=(
            "Document enforceable constraints, invalid states, error paths, fallbacks, and "
            "the observable consequence of each failure mode."
        ),
        evidence="source_range",
    ),
    DepthSection(
        key="testing",
        title="Testing and Validation",
        aliases=("Tests", "Test Coverage", "测试与验证"),
        description=(
            "Name the tests that verify key behaviour and what they assert. If no test exists, "
            "explicitly mark the behaviour as not covered instead of inventing evidence."
        ),
        evidence="test",
    ),
    DepthSection(
        key="dependencies",
        title="Dependencies and Known Limitations",
        aliases=("Dependencies", "Known Limitations", "依赖与已知局限"),
        description=(
            "List required modules and external dependencies, why they are needed, and any "
            "known limitation or unsupported case grounded in the current implementation."
        ),
    ),
)

CONDITIONAL_LEAF_SECTIONS: tuple[DepthSection, ...] = (
    DepthSection(
        key="development",
        title="Development and Extension",
        aliases=("Development", "Extension", "开发与扩展"),
        description=(
            "Include only when public extension points, plugin interfaces, or stable "
            "configuration APIs exist; show how to extend them safely."
        ),
    ),
    DepthSection(
        key="troubleshooting",
        title="Troubleshooting",
        aliases=("Troubleshooting Guide", "排障", "故障排查"),
        description=(
            "Include only when explicit error paths, retries, degradation, or operational "
            "commands exist; map symptoms to causes and verification steps."
        ),
    ),
    DepthSection(
        key="performance",
        title="Performance",
        aliases=("Performance Notes", "性能"),
        description=(
            "Include only for caching, batching, concurrency, complexity hotspots, or "
            "measured benchmarks; state conditions and evidence, not generic advice."
        ),
    ),
)

_KNOWN_SECTIONS = DEFAULT_LEAF_SECTIONS + CONDITIONAL_LEAF_SECTIONS

_HEADING_RE = re.compile(r"^(#{1,6})\s+(.+?)\s*#*\s*$", re.MULTILINE)
_FENCE_OPEN_RE = re.compile(r"^[ \t]*(`{3,}|~{3,})")

_SOURCE_RANGE_PATTERNS = (
    re.compile(r"\[\^src:[^:\]]+:\d+(?:-\d+)?\]"),
    re.compile(r"(?:repo://)?[\w./\\-]+\.[A-Za-z0-9]+#L\d+(?:-L\d+)?"),
    re.compile(r"(?<![\w.-])[\w./\\-]+\.[A-Za-z0-9]+:\d+(?:-\d+)?"),
)
_SOURCE_FILE_PATTERN = re.compile(r"(?:repo://[\w./\\-]+|(?<![\w.-])[\w./\\-]+\.[A-Za-z0-9]+)")
_SYMBOL_REFERENCE_RE = re.compile(
    r"\b(?:[A-Za-z_]\w*(?:\.[A-Za-z_]\w*)+|[A-Za-z_]\w*::[A-Za-z_]\w*|[A-Za-z_]\w*\s*\()"
)
_TEST_EVIDENCE_PATTERNS = (
    re.compile(r"(?:^|[/\\])(?:tests?|specs?)(?:[/\\]|$)", re.IGNORECASE),
    re.compile(r"\b(?:test|spec)_[A-Za-z0-9_]+\b"),
    re.compile(r"\b[A-Za-z0-9_]+\.(?:test|spec)\.[A-Za-z0-9_]+\b", re.IGNORECASE),
    re.compile(r"\b(?:describe|it|test)\s*\(", re.IGNORECASE),
)
_UNCOVERED_RE = re.compile(r"未覆盖|无测试|测试缺失|not covered|no tests?|untested", re.IGNORECASE)
_LINE_UNAVAILABLE_RE = re.compile(
    r"行号不可用|无法提供行号|line numbers? (?:are )?unavailable", re.IGNORECASE
)


def _normalise_heading(value: str) -> str:
    text = value.strip().lstrip("#").strip()
    text = re.sub(r"^(?:\d+[.)、]|[一二三四五六七八九十]+[、.])\s*", "", text)
    text = text.rstrip(":：").strip()
    return re.sub(r"\s+", " ", text).casefold()


def _match_known_section(title: str) -> DepthSection | None:
    normalised = _normalise_heading(title)
    for section in _KNOWN_SECTIONS:
        candidates = (section.title, *section.aliases)
        if any(_normalise_heading(candidate) == normalised for candidate in candidates):
            return section
    return None


def _parse_required_sections(value: Any) -> list[DepthSection] | None:
    """解析 schema 章节列表；``None`` 表示缺失或非法，``[]`` 表示关闭结构要求。"""
    if not isinstance(value, list):
        return None

    parsed: list[DepthSection] = []
    for item in value:
        mermaid = False
        if isinstance(item, str):
            title = item.strip()
        elif isinstance(item, dict):
            title = str(item.get("title", "")).strip()
            mermaid = bool(item.get("mermaid_diagram", False))
        else:
            continue
        if not title:
            continue
        known = _match_known_section(title)
        if known is None:
            known = DepthSection(
                key=f"custom:{_normalise_heading(title)}",
                title=title,
                aliases=(),
                description=(
                    "Project-defined section: add concrete, source-grounded facts and avoid boilerplate."
                ),
            )
        parsed.append(replace(known, title=title, mermaid=mermaid))
    return parsed


def resolve_required_sections(schema: dict[str, Any] | None) -> list[DepthSection] | None:
    """按“项目配置优先于内置默认值”解析模块章节骨架。

    ``page_types.module.required_sections`` 是权威配置；顶层
    ``required_sections`` 仅作为旧版回退。配置缺失时使用内置骨架；显式空列表
    关闭结构章节要求，但证据和反凑字数规则仍然生效。
    """
    if not isinstance(schema, dict):
        schema = {}
    page_types = schema.get("page_types", {})
    module_cfg = page_types.get("module", {}) if isinstance(page_types, dict) else {}
    if isinstance(module_cfg, dict) and "required_sections" in module_cfg:
        return _parse_required_sections(module_cfg.get("required_sections"))
    if "required_sections" in schema:
        return _parse_required_sections(schema.get("required_sections"))
    return None


def effective_required_sections(schema: dict[str, Any] | None) -> list[DepthSection]:
    resolved = resolve_required_sections(schema)
    return list(DEFAULT_LEAF_SECTIONS if resolved is None else resolved)


def render_required_section_constraints(schema: dict[str, Any] | None) -> str:
    """只渲染项目自定义的章节约束，供 user prompt 使用。"""
    required = resolve_required_sections(schema)
    if required is None:
        return ""
    if not required:
        return (
            "Required sections: none configured. Organize the module document freely, "
            "but keep evidence, mechanism, and anti-padding rules."
        )
    lines = ["Required sections in every module doc:"]
    lines.extend(
        f"  - {section.title}" + (" (must include Mermaid diagram)" if section.mermaid else "")
        for section in required
    )
    return "\n".join(lines)


def load_depth_prompt_contracts(docs_path: str | Path) -> tuple[str, str]:
    """为旧式 agent 加载项目 schema，并返回通用契约与项目约束。"""
    import yaml  # type: ignore[import-untyped]

    from codewiki.src.config import SCHEMA_FILENAME

    schema: dict[str, Any] = {}
    try:
        loaded = yaml.safe_load((Path(docs_path) / SCHEMA_FILENAME).read_text(encoding="utf-8"))
        if isinstance(loaded, dict):
            schema = loaded
    except Exception:
        pass
    return render_depth_contract(), render_required_section_constraints(schema)


def documentation_depth_settings(schema: dict[str, Any] | None) -> tuple[bool, str]:
    """解析 lint 与写后自检共用的启用状态和严重级别。"""
    if not isinstance(schema, dict):
        return True, "warning"
    lint_cfg = schema.get("lint", {})
    depth_cfg = lint_cfg.get("documentation_depth", {}) if isinstance(lint_cfg, dict) else {}
    if not isinstance(depth_cfg, dict):
        return True, "warning"
    severity = depth_cfg.get("severity", "warning")
    if severity not in ("info", "warning", "error"):
        severity = "warning"
    return bool(depth_cfg.get("enabled", True)), str(severity)


def render_depth_contract() -> str:
    """渲染与项目无关的 system prompt 深度契约。"""
    lines = [
        "Documentation depth contract:",
        "- Depth means traceable factual density and mechanism explanation, not line count.",
        "- Write in the repository's documentation language; section titles may be localized.",
        "- Every sentence must add a fact, decision, constraint, example, or failure mode; remove repeated boilerplate.",
        "- Project-specific required sections are supplied in the user prompt and replace or disable this default skeleton.",
        "- Explicit caller custom_instructions override project schema constraints and doc-type hints when they conflict.",
        "",
        "Default section skeleton (project schema may replace or disable it):",
    ]
    for index, section in enumerate(DEFAULT_LEAF_SECTIONS, start=1):
        evidence = ""
        if section.evidence == "source_range":
            evidence = " Ground key claims with source path, symbol, and line range when available."
        elif section.evidence == "test":
            evidence = (
                " Cite test file and test name, or explicitly mark the behaviour as not covered."
            )
        lines.append(f"{index}. {section.title}: {section.description}{evidence}")

    lines.extend(
        [
            "",
            "Evidence rules:",
            "- For key implementation claims, cite source path + symbol + line range when available.",
            "- If line numbers are unavailable, cite the file and symbol and explicitly say 'line numbers unavailable'.",
            "- For key behaviour claims, cite test file + test name; if no test exists, say 'not covered'.",
            "- Use git history only to explain why a design exists or what constraints shaped it; cite the commit hash.",
            "- Verify current behaviour in current source. Never use historical code as evidence of current behaviour.",
            "- Mark inference as [candidate] with confidence <= 0.5; never fabricate evidence.",
            "",
            "Mechanism and diagram rules:",
            "- For a non-trivial leaf, explain at least one complete call chain and one failure mode.",
            "- When no other explicit prompt, project schema, or caller requirement applies, require a diagram only for multi-step flows, state transitions, or interactions among three or more components.",
            "- Do not add a diagram to a simple module merely to increase length.",
            "",
            "Conditional sections:",
            "- Development and Extension: only when public extension points, plugin interfaces, or stable configuration APIs exist.",
            "- Troubleshooting: only when explicit error paths, retries, degradation, or operational commands exist.",
            "- Performance: only for caching, batching, concurrency, complexity hotspots, or measured benchmarks.",
            "- Omit a conditional section when there is no evidence for it; do not write an empty 'not applicable' section.",
            "",
            "Context budget:",
            "- Use the provided component code first, then read dependencies selectively.",
            "- For large modules, group components and request targeted source reads; never silently truncate evidence.",
            "- State any evidence gap explicitly instead of guessing.",
        ]
    )
    return "\n".join(lines)


def render_overview_depth_contract() -> str:
    """渲染简洁的仓库总览深度契约。"""
    return "\n".join(
        [
            "Overview depth contract:",
            "- Keep the overview concise; do not repeat leaf-module implementation details.",
            "- Add a key cross-module call-chain section only when real cross-module interactions exist.",
            "- Add a key-decisions table only when confirmed decision notes or visible code-level trade-offs exist.",
            "- Link to leaf pages for detail and preserve the configured overview line limit.",
            "- Ground architectural claims in current source or confirmed notes; mark inference explicitly.",
        ]
    )


def _strip_frontmatter(content: str) -> tuple[str, str | None]:
    if not content.startswith("---"):
        return content, None
    try:
        end = find_frontmatter_end(content)
    except ValueError:
        return content, None
    if end < 0:
        return content, None
    frontmatter = content[3:end]
    return content[end + 3 :], frontmatter


def _frontmatter_language(frontmatter: str | None) -> str | None:
    if not frontmatter:
        return None
    try:
        import yaml  # type: ignore[import-untyped]

        data = yaml.safe_load(frontmatter)
    except Exception:
        return None
    if not isinstance(data, dict):
        return None
    value = data.get("language") or data.get("locale")
    return str(value).strip().lower() if value else None


def _blank_fenced_blocks(body: str) -> str:
    """将 fenced code block 替换为等行数空白，避免把代码示例当章节。"""
    visible: list[str] = []
    fence_char = ""
    fence_len = 0
    for line in body.splitlines(keepends=True):
        blank = "\n" if line.endswith(("\n", "\r")) else ""
        if fence_char:
            visible.append(blank)
            if re.fullmatch(
                rf"[ \t]*{re.escape(fence_char)}{{{fence_len},}}[ \t]*",
                line.rstrip("\r\n"),
            ):
                fence_char = ""
            continue
        match = _FENCE_OPEN_RE.match(line)
        if match:
            fence = match.group(1)
            fence_char = fence[0]
            fence_len = len(fence)
            visible.append(blank)
        else:
            visible.append(line)
    return "".join(visible)


def _iter_sections(body: str) -> Iterable[dict[str, Any]]:
    visible = _blank_fenced_blocks(body)
    headings = list(_HEADING_RE.finditer(visible))
    for index, match in enumerate(headings):
        level = len(match.group(1))
        start = match.end()
        end = len(visible)
        for next_match in headings[index + 1 :]:
            if len(next_match.group(1)) <= level:
                end = next_match.start()
                break
        title = match.group(2).strip()
        section_text = _HEADING_RE.sub("", visible[start:end]).strip()
        yield {
            "title": title,
            "level": level,
            "line": visible.count("\n", 0, match.start()) + 1,
            "text": section_text,
        }


def _has_source_range(text: str) -> bool:
    return any(pattern.search(text) for pattern in _SOURCE_RANGE_PATTERNS)


def _has_source_reference(text: str) -> bool:
    return _has_source_range(text) or bool(_SOURCE_FILE_PATTERN.search(text))


def _has_symbol_reference(text: str) -> bool:
    """识别源码符号，避免把文件路径、文件名或常见缩写误判为符号。"""
    masked = list(text)
    for match in _SOURCE_FILE_PATTERN.finditer(text):
        token = match.group(0)
        suffix = token.rsplit(".", 1)[-1].lower()
        if (
            "/" in token
            or "\\" in token
            or suffix
            in {
                "c",
                "cc",
                "cpp",
                "cs",
                "go",
                "h",
                "hpp",
                "java",
                "js",
                "jsx",
                "kt",
                "kts",
                "md",
                "php",
                "py",
                "rb",
                "rs",
                "scala",
                "sh",
                "swift",
                "ts",
                "tsx",
                "vue",
                "yaml",
                "yml",
                "zig",
            }
        ):
            masked[match.start() : match.end()] = " " * len(token)
    for match in _SYMBOL_REFERENCE_RE.finditer("".join(masked)):
        candidate = match.group(0).rstrip("(").strip()
        if candidate.lower() not in {"e.g", "i.e"}:
            return True
    return False


def _has_test_evidence(text: str) -> bool:
    return any(pattern.search(text) for pattern in _TEST_EVIDENCE_PATTERNS)


def inspect_document(
    content: str,
    schema: dict[str, Any] | None = None,
    *,
    page_type: str = "module",
) -> list[dict[str, Any]]:
    """检查一个 Markdown 页面，返回不阻塞写入的深度告警。"""
    if page_type != "module":
        return []

    body, frontmatter = _strip_frontmatter(content)
    sections = list(_iter_sections(body))
    by_key: dict[str, dict[str, Any]] = {}
    for candidate in sections:
        known = _match_known_section(candidate["title"])
        if known is not None:
            by_key.setdefault(known.key, candidate)
    required = effective_required_sections(schema)
    for spec in required:
        if spec.key not in by_key:
            for candidate in sections:
                if _normalise_heading(candidate["title"]) == _normalise_heading(spec.title):
                    by_key[spec.key] = candidate
                    break

    issues: list[dict[str, Any]] = []

    def add(section: str | None, line: int, message: str, suggestion: str) -> None:
        issue: dict[str, Any] = {
            "severity": "warning",
            "message": message,
            "suggestion": suggestion,
        }
        if section:
            issue["section"] = section
        issue["line"] = max(1, line)
        issues.append(issue)

    language = _frontmatter_language(frontmatter)
    check_section_names = language in (None, "en", "en-us", "en-gb", "zh", "zh-cn", "zh-tw")
    section: dict[str, Any] | None

    if check_section_names:
        for spec in required:
            section = by_key.get(spec.key)
            if section is None:
                add(
                    spec.key,
                    1,
                    f"Missing required section: {spec.title}",
                    f"Add a '{spec.title}' section with concrete, source-grounded content.",
                )
            elif not section["text"]:
                add(
                    spec.key,
                    section["line"],
                    f"Required section is empty: {spec.title}",
                    "Explain the mechanism with evidence, or remove the heading if the section is genuinely not applicable.",
                )

    for spec in _KNOWN_SECTIONS:
        section = by_key.get(spec.key)
        if not section or not section["text"]:
            continue
        text = section["text"]
        if spec.evidence == "source_range":
            if not _has_source_range(text) and not _LINE_UNAVAILABLE_RE.search(text):
                add(
                    spec.key,
                    section["line"],
                    f"Section '{spec.title}' lacks a source line range",
                    "Cite the relevant source path, symbol, and line range; if unavailable, cite the file and symbol and say 'line numbers unavailable'.",
                )
            elif _has_source_range(text) and not _has_symbol_reference(text):
                add(
                    spec.key,
                    section["line"],
                    f"Section '{spec.title}' cites a source range without a symbol",
                    "Name the function, method, class, or other symbol that owns the cited line range.",
                )
        elif spec.evidence == "test":
            if not _has_test_evidence(text) and not _UNCOVERED_RE.search(text):
                add(
                    spec.key,
                    section["line"],
                    f"Section '{spec.title}' makes validation claims without test evidence",
                    "Cite a test file and test name, or explicitly mark the behaviour as not covered.",
                )

    return issues
