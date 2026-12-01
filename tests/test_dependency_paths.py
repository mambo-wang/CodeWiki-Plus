"""repo_relative_path seam 的行为矩阵测试。

覆盖：posix 归一化、realpath 符号链接解析、空 repo_path 退化、
跨盘符 ValueError fallback、与主分析器组件 ID 的一致性。
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from codewiki.src.be.dependency_analyzer.utils.repo_paths import repo_relative_path


class TestRepoRelativePath:
    def test_basic_relative(self, tmp_path: Path):
        repo = tmp_path / "repo"
        (repo / "src").mkdir(parents=True)
        file = repo / "src" / "main.py"
        file.write_text("x = 1")

        result = repo_relative_path(file, repo)
        assert result == "src/main.py"

    def test_posix_normalization_on_windows(self, tmp_path: Path):
        """Windows 下反斜杠必须归一化为正斜杠——本次修复的核心 bug。"""
        repo = tmp_path / "repo"
        repo.mkdir()
        file = repo / "a.py"
        file.write_text("x = 1")

        result = repo_relative_path(str(file), str(repo))
        assert "\\" not in result
        assert result == "a.py"

    def test_empty_repo_path_returns_posix_file_path(self, tmp_path: Path):
        file = tmp_path / "a.py"
        file.write_text("x = 1")

        result = repo_relative_path(file, "")
        assert result == str(file).replace(os.sep, "/")
        assert "\\" not in result

    def test_none_repo_path(self, tmp_path: Path):
        file = tmp_path / "a.py"
        file.write_text("x = 1")

        result = repo_relative_path(file, None)
        assert result == str(file).replace(os.sep, "/")

    def test_realpath_resolves_symlinks(self, tmp_path: Path):
        """BUG-21：符号链接必须先解析再算相对路径。"""
        real_dir = tmp_path / "real"
        real_dir.mkdir()
        link_dir = tmp_path / "link"
        try:
            link_dir.symlink_to(real_dir)
        except OSError:
            pytest.skip("symlink 不可用")

        file = real_dir / "a.py"
        file.write_text("x = 1")

        # 通过 symlink 路径访问文件，结果不应出现 ../../ 伪影
        result = repo_relative_path(link_dir / "a.py", real_dir)
        assert result == "a.py"

    @pytest.mark.skipif(sys.platform != "win32", reason="Windows 跨盘符场景")
    def test_cross_drive_fallback(self, tmp_path: Path):
        """Windows 跨盘符 ValueError → fallback 返回 posix 化绝对路径。"""
        # tmp_path 通常在 C:，找一个其他盘符；若只有一个盘则跳过
        other_drives = [
            f"{d}:\\" for d in "DEFGHIJKLMNOPQRSTUVWXYZ" if Path(f"{d}:\\").exists()
        ]
        if not other_drives:
            pytest.skip("只有一个盘符，无法测试跨盘符")
        other = Path(other_drives[0]) / "codewiki_test_tmp"
        other.mkdir(exist_ok=True)
        try:
            file = other / "a.py"
            file.write_text("x = 1")
            result = repo_relative_path(file, tmp_path)
            assert "\\" not in result
            assert result == str(file).replace(os.sep, "/")
        finally:
            for p in other.iterdir():
                p.unlink()
            other.rmdir()

    def test_string_and_pathlib_inputs(self, tmp_path: Path):
        repo = tmp_path / "repo"
        repo.mkdir()
        file = repo / "a.py"
        file.write_text("x = 1")

        # str 与 Path 输入产出一致
        assert repo_relative_path(str(file), str(repo)) == repo_relative_path(
            file, repo
        )

    def test_component_id_consistency_between_analyzer_and_extractor(self, tmp_path: Path):
        """主分析器与 route extractor 的组件 ID 路径部分必须一致。"""
        from codewiki.src.be.dependency_analyzer.analyzers.python import (
            PythonASTAnalyzer,
        )
        from codewiki.src.be.dependency_analyzer.analyzers.route_extractors.python_routes import (
            extract_python_routes,
        )

        repo = tmp_path / "repo"
        (repo / "app").mkdir(parents=True)
        file = repo / "app" / "main.py"
        file.write_text(
            "from fastapi import FastAPI\n"
            "app = FastAPI()\n"
            "@app.get('/items')\n"
            "def list_items():\n"
            "    return []\n"
        )

        analyzer = PythonASTAnalyzer(str(file), file.read_text(), str(repo))
        analyzer.analyze()
        route_nodes = extract_python_routes(
            str(file), file.read_text(), repo.name, str(repo)
        )

        assert route_nodes, "route extractor 应识别出 FastAPI 路由"
        route_component_id = route_nodes[0].component_id
        # 组件 ID 形如 "app/main.py::list_items"
        route_path = route_component_id.split("::")[0]
        assert route_path == "app/main.py"
        assert "\\" not in route_component_id

        # 主分析器的函数节点路径部分与 route extractor 一致
        func_paths = {
            n.id.split("::")[0] for n in analyzer.nodes if n.id and "::" in n.id
        }
        assert "app/main.py" in func_paths
