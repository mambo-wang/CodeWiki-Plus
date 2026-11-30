---
name: codewiki-一键安装或升级CodeWiki并接线当前项目
description: "手动升级 codewiki-plus 并刷新技能，幂等接线单仓或多仓工作区（模式确认、hook、MCP、技能与业务仓登记）"
disable-model-invocation: true
---

# codewiki-setup

安装或升级 `codewiki-plus`，完成单仓或多仓工作区接线。本技能不生成 Wiki 内容，不调用 LLM。

## 1. 确认工作区模式

1. 在目标根目录读取 `repowiki/.meta/workspace.json`。
2. 已保存 `setup.mode` 时自动沿用，不再次询问；用户请求与已保存模式或布局冲突时停止，不原地切换。
3. 文件不存在或 `setup.mode` 缺失时，调用宿主结构化提问工具一次，让用户明确选择 `single`（当前仓库）或 `multi`（多仓根工作区）。未获选择即停止，不猜默认值。
4. 选择 `multi` 时：新工作区默认 `centralized`；存量多仓若没有布局配置，默认 `colocated` 并保持原布局，不迁移。已保存布局自动沿用。
5. 配置无法读取或字段非法时停止，报告路径与原因。

## 2. 安装或升级包

```
pip install --upgrade codewiki-plus
```

`pip` 不可用时改用 `python -m pip install --upgrade codewiki-plus`。安装失败即停止，修复前不执行 setup。

包升级后必须继续执行下一步的 `codewiki setup`，由其技能阶段把新版本的技能快照刷新到各智能体目录。各智能体目录下的 `codewiki-*` 技能是生成产物，不手工维护。

## 3. 执行 setup

在目标根目录执行，按用户明确选择追加参数：

```
codewiki setup --mode <single|multi> [--layout <centralized|colocated>] [--ide <host>] [--capture <on|off>] [--lang <zh|en>] [--repo <URL> --repo <URL> ...]
```

- 已保存模式可省略 `--mode`；`--layout` 仅用于 `multi`。
- `--repo` 仅用于 `multi`，可重复传入，用于登记并克隆业务仓。
- `codewiki` 不在 PATH 时改用 `python -m codewiki setup`。
- setup 保存模式与布局，接线 hook/会话采集，创建或合并 `.mcp.json`，同步技能；`multi` 还初始化根工作区并处理业务仓。

## 4. 开关语义

- `--workspace-only`：仅用于 `multi`；只做工作区初始化、业务仓登记与克隆，跳过 hook、`.mcp.json` 和技能同步。
- `--dry-run`：预览全部计划，不写盘、不克隆、不初始化 Git。
- `--update`：仅用于 `multi`；只对干净的已登记业务仓执行 `git fetch origin` 和 `git merge --ff-only @{upstream}`。默认不更新；setup 不执行 pull、reset、rebase 或切分支。
- `--force`：仅覆盖被手工修改的 CodeWiki 托管内容；不删除目录、不重置 Git、不切换布局、不 commit、不 push。仅在用户明确接受覆盖时追加。

## 5. 重跑与安全边界

- 重复执行保持幂等，只补未完成或失败的步骤；成功后保留结果，失败原因修复后重跑同一命令，不回滚成功步骤。
- 新成员拉取多仓根仓后，直接重跑 `codewiki setup`，或在根仓运行 `./bootstrap.sh` / `.\bootstrap.ps1`，自动克隆已登记业务仓。
- 普通非空单仓不得原地升级为 `multi`；改用空父目录或独立多仓根目录。
- 复用 SSH agent 或 Git credential helper；URL、登记表和日志不得保存 token/密码，日志须脱敏用户信息与敏感查询参数。
- 取消业务仓登记只移除登记与相关引用，保留本地目录。
- 需要 Wiki 时另行明确执行初始化或生成；setup 不自动触发。

本技能为手动触发入口（`disable-model-invocation: true`），由用户显式调用。`codewiki-setup` 自身由技能市场独立发布和升级；包内同步只负责刷新各项目中的 `codewiki-*` 技能快照。
