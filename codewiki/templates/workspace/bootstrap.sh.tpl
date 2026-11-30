#!/usr/bin/env bash
# bootstrap.sh — 从登记表补齐多仓工作区的业务仓克隆
# 用法：在本仓根目录执行 ./bootstrap.sh [--update] [--force]
# 默认只校验已有克隆；--update 仅对干净工作区执行快进更新。
# 注意：登记表骨架行 `declare -A repos=(` 与配对的 `)` 由 CodeWiki 的
# init_workspace / add_workspace_repo 工具定位维护，请勿改动这两行的结构
# （表内条目内容可自由增删改）。
set -euo pipefail

root="$(cd "$(dirname "$0")" && pwd)"

# 业务仓登记表：目录名 -> 仓库 URL（Python 权威入口读取并执行）
# 新增业务仓时同步更新 .gitignore 与 repowiki/wiki/repo-map.md
declare -A repos=(
{{REPO_TABLE_SH}}
)

if command -v python3 >/dev/null 2>&1; then
    py=python3
elif command -v python >/dev/null 2>&1; then
    py=python
else
    echo "未找到 Python；请先安装 CodeWiki 及其 Python 运行环境。" >&2
    exit 1
fi

exec "$py" -m codewiki setup --mode multi --workspace-only --repo-path "$root" "$@"
