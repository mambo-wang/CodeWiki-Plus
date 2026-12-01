"""语言分析器注册表——call graph 分析的语言分发唯一入口。

每语言注册一个工厂，工厂返回 ``(functions, relationships)``；
语言特有的副作用（Go 可见域、Lean 文件域、Python 外部 import 根）
通过 :class:`AnalyzerContext` 显式传递，不藏在闭包里。

新增语言支持只需在本模块 ``_REGISTRY`` 加一行注册，
``call_graph_analyzer`` 的分发逻辑零改动。
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional, Tuple

from codewiki.src.be.dependency_analyzer.models.core import CallRelationship, Node


@dataclass
class AnalyzerContext:
    """语言分析器的执行上下文——跨文件状态与仓库级选项的显式载体。

    语义与原 ``CallGraphAnalyzer`` 实例属性一一对应：
      - ``python_project_modules``: 仓库内全部 Python 点分模块路径；
      - ``python_external_import_roots``: 分析过程中收集的第三方 import 根；
      - ``go_visible``: Go 文件 → 可见目录映射（供包级 callee 解析）；
      - ``lean_files/scopes/aliases/private/protected``: Lean 仓库级解析状态；
      - ``rust_impls``: Rust impl 块索引（跨文件方法归属）。
    """

    python_project_modules: set = field(default_factory=set)
    python_external_import_roots: set = field(default_factory=set)
    go_visible: Dict[str, set] = field(default_factory=dict)
    lean_files: dict = field(default_factory=dict)
    lean_scopes: dict = field(default_factory=dict)
    lean_aliases: Dict[str, list] = field(default_factory=lambda: defaultdict(list))
    lean_private: set = field(default_factory=set)
    lean_protected: set = field(default_factory=set)
    rust_impls: list = field(default_factory=list)  # list[tuple[str, str, int]]


# 每语言工厂签名: (file_path, content, repo_dir, ctx) -> (functions, relationships)
AnalyzerFactory = Callable[
    [str, str, str, "AnalyzerContext"], Tuple[List[Node], List[CallRelationship]]
]


def _analyze_python(file_path: str, content: str, repo_dir: str, ctx: AnalyzerContext):
    from codewiki.src.be.dependency_analyzer.analyzers.python import analyze_python_file

    functions, relationships, external_import_roots = analyze_python_file(
        file_path,
        content,
        repo_path=repo_dir,
        project_modules=ctx.python_project_modules,
    )
    ctx.python_external_import_roots.update(external_import_roots)
    return functions, relationships


def _analyze_javascript(file_path: str, content: str, repo_dir: str, ctx: AnalyzerContext):
    from codewiki.src.be.dependency_analyzer.analyzers.javascript import (
        analyze_javascript_file_treesitter,
    )

    return analyze_javascript_file_treesitter(file_path, content, repo_path=repo_dir)


def _analyze_typescript(file_path: str, content: str, repo_dir: str, ctx: AnalyzerContext):
    from codewiki.src.be.dependency_analyzer.analyzers.typescript import (
        analyze_typescript_file_treesitter,
    )

    return analyze_typescript_file_treesitter(file_path, content, repo_path=repo_dir)


def _analyze_java(file_path: str, content: str, repo_dir: str, ctx: AnalyzerContext):
    from codewiki.src.be.dependency_analyzer.analyzers.java import analyze_java_file

    return analyze_java_file(file_path, content, repo_path=repo_dir)


def _analyze_kotlin(file_path: str, content: str, repo_dir: str, ctx: AnalyzerContext):
    from codewiki.src.be.dependency_analyzer.analyzers.kotlin import analyze_kotlin_file

    return analyze_kotlin_file(file_path, content, repo_path=repo_dir)


def _analyze_csharp(file_path: str, content: str, repo_dir: str, ctx: AnalyzerContext):
    from codewiki.src.be.dependency_analyzer.analyzers.csharp import analyze_csharp_file

    return analyze_csharp_file(file_path, content, repo_path=repo_dir)


def _analyze_c(file_path: str, content: str, repo_dir: str, ctx: AnalyzerContext):
    from codewiki.src.be.dependency_analyzer.analyzers.c import analyze_c_file

    return analyze_c_file(file_path, content, repo_path=repo_dir)


def _analyze_cpp(file_path: str, content: str, repo_dir: str, ctx: AnalyzerContext):
    from codewiki.src.be.dependency_analyzer.analyzers.cpp import analyze_cpp_file

    return analyze_cpp_file(file_path, content, repo_path=repo_dir)


def _analyze_php(file_path: str, content: str, repo_dir: str, ctx: AnalyzerContext):
    from codewiki.src.be.dependency_analyzer.analyzers.php import analyze_php_file

    return analyze_php_file(file_path, content, repo_path=repo_dir)


def _analyze_go(file_path: str, content: str, repo_dir: str, ctx: AnalyzerContext):
    from codewiki.src.be.dependency_analyzer.analyzers.go import TreeSitterGoAnalyzer

    analyzer = TreeSitterGoAnalyzer(str(file_path), content, repo_path=repo_dir)
    ctx.go_visible[analyzer.relative_path] = analyzer.visible_dirs
    return analyzer.nodes, analyzer.call_relationships


def _analyze_scala(file_path: str, content: str, repo_dir: str, ctx: AnalyzerContext):
    from codewiki.src.be.dependency_analyzer.analyzers.scala import analyze_scala_file

    return analyze_scala_file(file_path, content, repo_path=repo_dir)


def _analyze_dart(file_path: str, content: str, ref_dir: str, ctx: AnalyzerContext):
    from codewiki.src.be.dependency_analyzer.analyzers.dart import analyze_dart_file

    return analyze_dart_file(file_path, content, repo_path=ref_dir)


def _analyze_zig(file_path: str, content: str, repo_dir: str, ctx: AnalyzerContext):
    from codewiki.src.be.dependency_analyzer.analyzers.zig import analyze_zig_file

    return analyze_zig_file(file_path, content, repo_path=repo_dir)


def _analyze_lean(file_path: str, content: str, repo_dir: str, ctx: AnalyzerContext):
    from codewiki.src.be.dependency_analyzer.analyzers.lean import TreeSitterLeanAnalyzer

    analyzer = TreeSitterLeanAnalyzer(str(file_path), content, repo_path=repo_dir)
    ctx.lean_files[analyzer.relative_path] = analyzer.scan
    ctx.lean_scopes.update(analyzer.scopes)
    for alias, node_id in analyzer.aliases.items():
        ctx.lean_aliases[alias].append(node_id)
    ctx.lean_private.update(analyzer.private_ids)
    ctx.lean_protected.update(analyzer.protected_ids)
    return analyzer.nodes, analyzer.call_relationships


def _analyze_rust(file_path: str, content: str, repo_dir: str, ctx: AnalyzerContext):
    from codewiki.src.be.dependency_analyzer.analyzers.rust import analyze_rust_file

    return analyze_rust_file(
        file_path, content, repo_path=repo_dir, impl_bases=ctx.rust_impls
    )


def _analyze_ruby(file_path: str, content: str, repo_dir: str, ctx: AnalyzerContext):
    from codewiki.src.be.dependency_analyzer.analyzers.ruby import analyze_ruby_file

    return analyze_ruby_file(
        file_path, content, repo_path=repo_dir, defer_implicit=True
    )


def _analyze_vue(file_path: str, content: str, repo_dir: str, ctx: AnalyzerContext):
    from codewiki.src.be.dependency_analyzer.analyzers.vue import analyze_vue_file

    return analyze_vue_file(file_path, content, repo_path=repo_dir)


# 语言名 → 工厂。新增语言在此注册一行即可。
_REGISTRY: Dict[str, AnalyzerFactory] = {
    "python": _analyze_python,
    "javascript": _analyze_javascript,
    "typescript": _analyze_typescript,
    "java": _analyze_java,
    "kotlin": _analyze_kotlin,
    "csharp": _analyze_csharp,
    "c": _analyze_c,
    "cpp": _analyze_cpp,
    "php": _analyze_php,
    "go": _analyze_go,
    "scala": _analyze_scala,
    "dart": _analyze_dart,
    "zig": _analyze_zig,
    "lean": _analyze_lean,
    "rust": _analyze_rust,
    "ruby": _analyze_ruby,
    "vue": _analyze_vue,
}


def get_language_analyzer(language: str) -> Optional[AnalyzerFactory]:
    """按语言名取分析器工厂；未注册语言返回 None。"""
    return _REGISTRY.get(language)
