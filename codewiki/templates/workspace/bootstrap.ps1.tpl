# bootstrap.ps1 — 从登记表补齐多仓工作区的业务仓克隆
# 用法：在本仓根目录执行 .\bootstrap.ps1 [-Update] [-Force]
# 默认只校验已有克隆；-Update 仅对干净工作区执行快进更新。
# 注意：登记表骨架行 `$repos = [ordered]@{` 与配对的 `}` 由 CodeWiki 的
# init_workspace / add_workspace_repo 工具定位维护，请勿改动这两行的结构
# （表内条目内容可自由增删改）。

[CmdletBinding()]
param(
    [switch]$Update,
    [switch]$Force
)

$ErrorActionPreference = "Stop"
$root = $PSScriptRoot

# 业务仓登记表：目录名 -> 仓库 URL（Python 权威入口读取并执行）
# 新增业务仓时同步更新 .gitignore 与 repowiki/wiki/repo-map.md
$repos = [ordered]@{
{{REPO_TABLE_PS}}
}

$python = (Get-Command python -ErrorAction SilentlyContinue).Source
if (-not $python) { $python = (Get-Command python3 -ErrorAction SilentlyContinue).Source }
if (-not $python) {
    Write-Error "未找到 Python；请先安装 CodeWiki 及其 Python 运行环境。"
    exit 1
}

$codeWikiArgs = @("-m", "codewiki", "setup", "--mode", "multi", "--workspace-only", "--repo-path", $root)
if ($Update) { $codeWikiArgs += "--update" }
if ($Force) { $codeWikiArgs += "--force" }

& $python @codeWikiArgs
exit $LASTEXITCODE
