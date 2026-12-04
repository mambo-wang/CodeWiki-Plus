#!/usr/bin/env bash
# CodeWiki-Plus 发版回归：按用户选定的仓库执行 生成 -> 转换 -> 判分 -> 汇总 -> 对比 -> 存档
set -euo pipefail
cd "$(dirname "$0")/.."

VERSION=${1:?用法: scripts/run_regression.sh <version> --repos "ml-agents,OpenHands" [--no-generate] [--skip-existing] [--no-archive]}
shift

REPOS=""
NO_GENERATE=""
SKIP_EXISTING=""
NO_ARCHIVE=0
while [[ $# -gt 0 ]]; do
  case "$1" in
    --repos|-r)
      REPOS=${2:?--repos 需要逗号分隔的仓库名}
      shift 2
      ;;
    --no-generate)
      NO_GENERATE=1
      shift
      ;;
    --skip-existing)
      SKIP_EXISTING=1
      shift
      ;;
    --no-archive)
      NO_ARCHIVE=1
      shift
      ;;
    *)
      echo "[!] 未知参数: $1" >&2
      exit 2
      ;;
  esac
done

if [[ -z "$REPOS" ]]; then
  echo "[!] 必须先让用户选择仓库。" >&2
  echo "    1) python3 scripts/list_repos.py --checkouts" >&2
  echo "    2) 用户多选后：scripts/run_regression.sh <version> --repos \"ml-agents,OpenHands\"" >&2
  exit 2
fi

: "${DEEPSEEK_API_KEY:?请先 export DEEPSEEK_API_KEY}"

CMD=(python3 scripts/pipeline.py --version "$VERSION" --repos "$REPOS" --compare)
[[ -n "$NO_GENERATE" ]] && CMD+=(--no-generate)
[[ -n "$SKIP_EXISTING" ]] && CMD+=(--skip-existing)
"${CMD[@]}"

if [[ "$NO_ARCHIVE" -eq 0 ]]; then
  mkdir -p baselines
  cp "runs/${VERSION}/score.json" "baselines/${VERSION}.json"
  cp "runs/${VERSION}/score.json" "baselines/latest.json"
  echo "[ok] 基线已存档 baselines/${VERSION}.json 与 baselines/latest.json"
fi
