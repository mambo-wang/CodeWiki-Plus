"""仓库相对路径的唯一计算入口（seam）。

所有语言分析器与 route extractor 的组件 ID 路径部分必须经由
``repo_relative_path`` 计算，禁止各自调用 ``os.path.relpath``。

行为契约（对齐 BUG-21 修复意图）：
  1. ``repo_path`` 为空 → 返回 posix 化的文件路径本身；
  2. 统一 ``os.path.realpath`` 解析符号链接（macOS /tmp → /private/tmp 等），
     避免 ../../.. 伪影；
  3. 统一 posix 归一化（Windows 反斜杠 → 正斜杠），组件 ID 跨平台一致；
  4. 跨盘符等 ``ValueError`` → fallback 返回 posix 化的文件绝对路径。
"""

from __future__ import annotations

import os


def repo_relative_path(file_path: str | os.PathLike, repo_path: str | os.PathLike) -> str:
    """计算 ``file_path`` 相对 ``repo_path`` 的 posix 相对路径。

    Args:
        file_path: 被分析文件的路径（绝对或相对均可）。
        repo_path: 仓库根路径；空串/None 时退化为返回文件路径本身。

    Returns:
        posix 风格（正斜杠）的相对路径；无法计算时返回 posix 化的文件路径。
    """
    file_str = str(file_path)
    repo_str = str(repo_path) if repo_path else ""
    if not repo_str:
        return file_str.replace(os.sep, "/")
    try:
        # BUG-21: normalize symlinks before computing relative paths
        real_file = os.path.realpath(file_str)
        real_repo = os.path.realpath(repo_str)
        return os.path.relpath(real_file, real_repo).replace(os.sep, "/")
    except ValueError:
        # Windows 跨盘符等场景：relpath 无法计算，退化为 posix 化绝对路径
        return file_str.replace(os.sep, "/")
