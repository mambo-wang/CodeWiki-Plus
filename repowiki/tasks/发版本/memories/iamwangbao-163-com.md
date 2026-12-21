## 早期记忆（摘要）

「发版本」任务早期进展（2026-09-07 至 2026-09-20）：v5.7.0 ~ v5.11.0 已完整发布（v5.8.0 tag 指向 c0111c7，即 release PR #31）。

**v5.7.0（2026-09-07）**：bump 37a31ba；develop→main PR #30（merge b7d899c）；lightweight tag 已推送；Release 正文显式 UTF-8 防乱码；PyPI 双产物上传成功，JSON API 核对 urls=2。发布内容：skill-creator 技能创建工具链（T1-T6）、技能自动触发提示、工具调用两级消化、consolidate dispositions、stale_evidence 漂移回灌、output_dir→repo_path 收敛、3 项修复。

**v5.9.0（2026-09-10）**：发布前 PyPI latest=5.8.0、HEAD 领先 4 提交且含新 feat → minor bump 到 5.9.0。四处版本引用同步。闸门：全量 pytest 912 passed/2 skipped；dist/ 旧产物先清再 build。GitHub：bump 9c93815 推 develop；PR #32 合入（merge 0b49984）；lightweight tag 指向 merge commit；Release id 385972227（正文走 API + JSON ensure_ascii=False）。PyPI：uv publish 精确指定 dist/codewiki_plus-5.9.0* 双产物，JSON API 核对 latest=5.9.0、urls=2。发布内容：git_sync auto_stage、blog-writing-specialist 与 to-spec 技能、L2 知识聚合批次、repowiki 文档更新。

**v5.11.0（2026-09-20）**：v5.10.1 后 210 个提交含多个 feat（ADR-0011~0015、补蒸馏异步化）→ minor bump 到 5.11.0。闸门：本地 pytest 1126 passed / 2 skipped，ruff 全过；PyPI 上传成功。main/develop 分叉处理：main 停在 v5.9.0，v5.10.x tag 只在 develop 上，PR #34 直接合报大面积 add/add 冲突；决策：本地 git merge -X ours origin/main 进 develop（develop 为权威分支，main 独有提交均为历史 release bump，内容被 develop 覆盖），合并后抽样测试通过再推送。CI 两次失败修复：① tests/conftest.py 无语言固定，i18n 按 OS locale 回退，CI 英文 locale 下中文文案断言失败 → conftest.py 加 autouse fixture _pin_language_zh（CODEWIKI_LANG=zh + i18n.set_lang('zh')）；② conftest.py 缺空行致 ruff format 挂。GitHub：PR #34 合入 main（merge a40c9b7），lightweight tag v5.11.0 打在 merge commit 上，Release 已发布。

**可复用经验与约定**
- uv publish 必须精确指定 dist/codewiki_plus-<版本>*，避免旧产物混入；发布前先清空 dist/ 旧产物再 build。
- 版本引用共四处需同步：pyproject.toml、codewiki/__init__.py、uv.lock、server.py（后者由 __version__ 自动注入）。
- 本机无 gh CLI：PR/Release 走 GitHub REST API + git credential fill 取 token，临时脚本放 %TEMP%。
- Release 正文防乱码：走 API + JSON ensure_ascii=False（或显式 UTF-8 编码）。
- PowerShell 的 Remove-Item 被安全包装器拦截 -Exclude 与管道输入，删文件改用 delete_file 工具逐个删。
- 该仓库 CI 用 GitHub Actions check-runs，不产生 commit status，轮询 commits/{sha}/status 的 combined state 永远 pending——应轮询 commits/{sha}/check-runs。
- 全量 pytest 约 16-17 分钟；test_locked_rmw_across_processes 在 Windows 为环境性 flaky（多进程锁），单独重跑可通过。
- main/develop 长期分叉时：develop 为权威分支，main 独有提交若均为历史 release bump，可本地 git merge -X ours origin/main 收敛进 develop，合并后抽样测试再推送。
- 安全提醒（2026-09-10）：PyPI token 经 UV_PUBLISH_TOKEN 环境变量传入后虽未落盘，但已出现在会话记录中，建议轮换。

**遗留事项**：v5.9.0 的 bump 提交因 auto_stage 特性连带合入 telemetry jsonl 与一条自动生成 note（属该新特性预期行为，已随包入库）；工作区未提交的 repowiki 任务产物（telemetry jsonl、conversation/task 记忆）属正常产物不入库。v5.11.0 发布流程全部完成，无待办。

> 原文归档于 memories-archive/iamwangbao-163-com.md，截至 2026-12-21，共 1 条。

### 2026-09-23 11:31 #kskg

v5.13.0 发布完成（2026-09-23）：PyPI 双产物上传成功（whl 0.96MB + sdist 10.37MB，curl.exe 直传绕过 Python TLS 握手超时）、GitHub Release 已发布、tag v5.13.0 打在 merge commit 3e97d30（PR #35 CI 绿后合并，main 一并带入 v5.12.0）。bump commit 33dcca2 含 ruff 全量修复（F401/F841/E741 + 58 文件格式化），全量测试 1152 passed。教训：本机网络对 upload.pypi.org 的 Python OpenSSL TLS 握手被干扰（requests/twine/uv 全超时），curl.exe（schannel）正常；legacy API 直传需 sha256_digest 字段（非 digests_sha256）+ 从 whl METADATA/sdist PKG-INFO 提取元数据构造完整表单。

### 2026-09-27 19:27 #hjoy

v5.14.0 发布完成（2026-09-27）。版本判定：v5.13.1 后 9 个提交含 2 feat + 1 fix → minor bump 到 5.14.0。四处版本引用同步。闸门：pytest 1199 passed/2 skipped（15:59）；ruff 修复 2 个 F401 + 4 文件格式化（提交 de9183e）。GitHub 侧：bump 22b4d2b 推 develop；PR #37 合入 main（merge commit e5b39e8）；lightweight tag v5.14.0 打在 merge commit 上；Release id 397618991 已创建。PyPI 侧：twine upload --disable-progress-bar 双产物上传成功（whl 1016151 B + sdist 11230141 B），JSON API 核对 urls=2。关键教训：twine 在 Python 3.14 下 rich progress 报错，加 --disable-progress-bar 绕过；本次 TLS 握手未超时，twine 直传成功，未需 curl.exe 绕法。

### 2026-09-28 08:58 #aaoy

v5.14.1 发布完成（2026-09-28）。版本判定：v5.14.0 后 2 个提交含 1 feat（ingest_source 二进制源 markitdown 转换 sidecar，ADR-0018）→ 用户明确要求 patch bump 到 5.14.1（按 semver 应为 5.15.0，但遵从用户显式指定）。四处版本引用同步（pyproject.toml:7 / codewiki/__init__.py:8 / uv.lock:588 / server.py 经 __version__ 注入）。闸门：pytest 1208 passed/2 skipped（14:41）；ruff 修复 3 个 F401（test_source_convert 未用导入）+ 2 文件格式化（提交 3e1e9b0）。GitHub 侧：bump 22b4d2b 推 develop；PR #38 合入 main（merge commit bf74134）；lightweight tag v5.14.1 打在 merge commit 上；Release id 397874757 已创建。PyPI 侧：twine 直传因 TLS 握手超时失败（本机网络对 upload.pypi.org 的 Python OpenSSL TLS 握手被干扰再现），改用 curl.exe --data-binary 直传 legacy API 成功（whl 1017782 B + sdist 11192064 B），JSON API 核对 urls=2。关键教训：本机 curl.exe 版本 7.55.1 太老，不支持 -K 配置文件的 form-string/form-file 长选项（7.84+ 才支持），必须用 Python 构造 multipart body + curl.exe --data-binary 发送；PyPI legacy API 字段名用下划线（metadata_version）不是连字符（metadata-version）。

### 2026-10-15 10:18 #lncd

v5.15.0 发布完成（2026-10-15）。版本判定：v5.14.1 后 20 个提交含 4 feat + 1 fix → minor bump 到 5.15.0。四处版本引用同步（pyproject.toml / codewiki/__init__.py / uv.lock 经 uv lock 刷新 / server.py 经 __version__ 注入）。闸门：pytest 1246 passed/2 skipped（15:13）；ruff check 全过，format 修复 sync_commands.py 与 ide_config.py 两文件（随 bump 提交）。GitHub 侧：bump e06cd5b 推 develop；PR #39 CI 绿后合并（merge commit 7199e84）；lightweight tag v5.15.0 由 Release API 在远端自动创建（本地 git tag 因 merge commit 未 fetch 而失败，Release API 的 target_commitish 方式更省事，无需本地打 tag）；Release id 413348861 已发布。PyPI 侧：uv publish 因 TLS 握手干扰超时，走 curl.exe 直传 legacy API；关键修正——PyPI legacy API 单请求只收一个文件，whl 与 sdist 必须分两次请求各自带 filetype/pyversion/sha256_digest，合在一个 body 会报「.tar.gz invalid for filetype bdist_wheel」400。双产物 HTTP 200，JSON API 核对 latest=5.15.0（whl 1,033,240 B + sdist 12,809,212 B）。本次发布内容：Trae 任务关联弹框通道、TRAE hook 平台快照单解释器、压缩无确认异步派发、Qoder CN 任务管理适配、init-wiki 意愿闸门修复、移除 logfire 依赖、CI 接入 okf_regression_test。

### 2026-10-21 10:25 #c8qa

v5.16.0 发布完成（2026-10-21）。版本判定：v5.15.0 后 2 个提交（1 feat + 1 fix）→ minor bump 到 5.16.0。四处版本引用同步（pyproject.toml / codewiki/__init__.py / uv.lock 经 uv lock 刷新 / server.py 经 __version__ 注入）。闸门：pytest 1289 passed / 3 skipped（14:55）；ruff check + format 全过。GitHub 侧：bump e572fc4 推 develop；PR #40 CI 绿（Lint+Test）后合并（merge commit 622fbea）；Release id 419072405 经 Release API target_commitish=merge commit 创建，tag v5.16.0 远端自动打上。PyPI 侧：uv publish 两次尝试均失败——第一次 keyring-provider subprocess 报 Missing credentials（uv 的 keyring 查找口径与 keyring.get_password('pypi','upload') 不匹配），第二次经环境变量传入后 TLS 握手超时再现；走 curl.exe 直传 legacy API（Python 构造 multipart body，单请求单文件分两次），双产物 HTTP 200，JSON API 核对 latest=5.16.0（whl 1,045,993 B + sdist 12,854,529 B）。发布内容：宿主入口命令薄壳改技能薄壳（ADR-0019）+ codewiki setup 一键装机 + setup 的 MCP 配置口径修复。

### 2026-10-21 20:30 #28ll

v5.16.1 发布完成（2026-10-21）。版本判定：v5.16.0 后 2 个 fix 提交 → patch bump。发布内容：Qoder 采集嵌套 message.role 解析修复（a75f33c）、frontmatter 结束标记整行匹配收敛 find_frontmatter_end + 采集剥离 IDE 注入标签（b1b584f）。四处版本引用同步。闸门：pytest 1294 passed/3 skipped（15:01）；ruff check + format 全过。GitHub 侧：bump 809ac07 推 develop；PR #41 首次 CI Lint 挂在 ruff format（tests/test_frontmatter_roundtrip.py 未格式化，本地全量 --check 竟未报，需逐文件复现 CI 范围），补 style 提交 60d9325 后 CI 绿合并（merge commit 75304de）；Release id 419527606 经 Release API target_commitish 创建，tag v5.16.1 远端自动打上。PyPI 侧：本次 uv publish 直接成功（TLS 未被干扰），token 从 keyring 取经 UV_PUBLISH_TOKEN 环境变量传入；JSON API 核对 latest=5.16.1（whl 1,046,412 B + sdist 13,512,001 B）。教训：CI Lint 只查 PR 变更 py 文件，本地发布闸门应按 CI 同口径逐文件跑 ruff format --check，全量 --check . 可能漏报。

### 2026-10-22 19:14 #yx88

v5.16.2 发布完成（2026-10-22）。版本判定：v5.16.1 后无新提交，发布内容为工作区未提交的 fix（CodeBuddy index 采集 SessionEnd-vs-Finalize 竞态容忍 + hook 捕获失败写入 repowiki/.meta/hook_capture.log 可观测性）→ patch bump。四处版本引用同步（pyproject.toml / codewiki/__init__.py / uv.lock 经 uv lock 刷新 / server.py 经 __version__ 注入）。闸门：pytest 1299 passed/3 skipped（18:17）；ruff check + format 全过。GitHub 侧：fix 提交 b348570 + bump 342023f 推 develop；PR #42 CI 绿（Lint+Test）后合并（merge commit b42da32）；Release id 420621725 经 Release API target_commitish 创建，tag v5.16.2 远端自动打上。PyPI 侧：uv publish 直接成功（TLS 未被干扰），token 从 keyring 取经 UV_PUBLISH_TOKEN 环境变量传入；JSON API 核对 latest=5.16.2（whl 1,047,766 B + sdist 15,850,122 B）。注意：bump 提交混入了一个会话前已暂存的 repowiki/tasks/日常维护/memories 文件（4 行任务记忆，属正常入库产物，未 force-push 修正）。

### 2026-10-26 10:08 #uyzt

v5.16.3 发布完成（2026-10-26）。版本判定：v5.16.2 后 1 个 feat 提交（484b775 技能自动调用）→ 用户指定 patch bump 到 5.16.3。四处版本引用同步（pyproject.toml / codewiki/__init__.py / uv.lock 经 uv lock 刷新 / server.py 经 __version__ 注入）。闸门：pytest 1303 passed/3 skipped（16:35）；ruff check 全过；4 个变更 py 文件 format 全过（全量 format --check . 报 repowiki/conversations/*.md 内嵌代码块，不在 CI Lint 范围，按 CI 同口径逐文件验证）。GitHub 侧：bump 683c129 推 develop；PR #43 CI 绿（Test+Lint）后合并（merge commit 4c2c7d5）；Release id 423793301 经 Release API target_commitish 创建，tag v5.16.3 远端自动打上。PyPI 侧：uv publish 直接成功（TLS 未被干扰），token 从 keyring 取经 UV_PUBLISH_TOKEN 环境变量传入；JSON API 核对 latest=5.16.3（whl 1,048,500 B + sdist 17,858,556 B）。发布内容：7 个知识飞轮技能放开模型自动调用 + sync_skills 再生成的技能文件落地。注意：本次 bump 提交含 52 文件（技能再生成 + repowiki 产物），git add -A 曾误暂存 .scratch/ 与 docs/whitepaper/ 等未跟踪文件（157 文件 8 万行），已 reset 后改用 git add -u + repowiki/conversations/ 精确暂存。

### 2026-10-26 19:43 #n6fp

v5.16.4 发布完成（2026-10-26，按 windows-python-release 技能 v4 SOP 执行）。发布内容：ADR-0020 生成账本与更新路径算子计划（d561097）+ caw 订阅模式移除（2d4e1e0）。过程：步骤 0 判定 tag 区间 2 提交；四处版本同步；bump 提交 ef29ee4（首次提交误带入暂存区遗留的 2 个 repowiki 产物，reset --soft 拆分重提）；闸门 ruff 全过 + 全量 pytest 1359 passed/2 skipped（15:18）；PR #44 CI 绿合并（merge 7d4ae29）；Release id 424177017（target_commitish 自动打 tag）；uv publish 成功（首次调用输出被 PowerShell CLIXML 进度流吞掉且 PyPI 404，重试后成功——第一次可能实际未发出）；JSON API 核对 latest=5.16.4（whl 1,055,359 B + sdist 18,044,488 B，缓存延迟约 1 分钟）。

### 2026-10-30 11:45 #rkpa

v5.16.6 发布完成（2026-10-30）。版本判定：v5.16.5 后 tag 区间无新提交，发布内容为工作区未提交的 feat（sync_skills 技能 frontmatter name 本地化：zh 用中文标题 codewiki-<title>，en 保持 kebab；目录名恒为 codewiki-<kebab>；get_prompt 调用块恒为英文 kebab）→ 用户指定 patch bump 到 5.16.6。四处版本同步（pyproject.toml / codewiki/__init__.py / uv.lock 经 uv lock 刷新 / server.py 经 __version__ 注入）。闸门：聚焦 test_sync_skills 39 passed/1 skipped；ruff check+format 全过；全量 pytest 1362 passed/2 skipped + 1 环境性 flaky（test_knowledge_store.py::test_atomic_write_thread_safe，Windows 多线程文件锁 PermissionError，单独重跑通过，knowledge_store 不在本次改动内）。GitHub 侧：fix 提交 a3eb551（75 文件，含三处 IDE 技能目录再生成）+ bump 3dcfe6c 推 develop；PR #46 CI 绿（Lint+Test）后合并（merge commit 91cc637）；Release id 428632310 经 Release API target_commitish 创建，tag v5.16.6 远端自动打上。PyPI 侧：uv publish 直接成功（TLS 未被干扰），token 从 keyring 取经 UV_PUBLISH_TOKEN 环境变量传入；JSON API 核对 latest=5.16.6（whl 1,056,415 B + sdist 18,338,749 B）。教训：git add ".codebuddy/skills" 会把未跟踪的 openspec-*/brainstorming 等新技能目录全带进来（首次提交 215 文件 1.9 万行），reset --soft 拆分后改用 ".codebuddy/skills/codewiki-*" 通配精确暂存；PowerShell 下 pytest 输出被 CLIXML 吞掉，用 cmd /c 重定向到 %TEMP% 再 type 读取。

### 2026-11-02 18:00 #a9e2

v5.16.7 发布完成（2026-11-02）。版本判定：v5.16.6 后 tag 区间无新提交，发布内容为工作区未提交改动（13 个 Matt Pocock 技能文件适配单上下文布局 CONTEXT.md→GLOSSARY.md + ADR-0019 修订记录 frontmatter name 本地化决策）→ 用户指定 patch bump 到 5.16.7。四处版本同步（pyproject.toml / codewiki/__init__.py / uv.lock 经 uv lock 刷新 / server.py 经 __version__ 注入）。闸门：ruff 全过；全量 pytest 1363 passed/2 skipped（7:45）。GitHub 侧：fix 提交 e66a400（29 文件，含会话前已暂存的 repowiki 笔记产物）+ bump ba8919e 推 develop；PR #49 CI 绿（Test+Lint）后合并（merge commit 70cb278）；Release id 431299319 经 Release API target_commitish 创建，tag v5.16.7 远端自动打上。PyPI 侧：uv publish 直接成功（TLS 未被干扰），token 从 keyring 取经 UV_PUBLISH_TOKEN 环境变量传入；JSON API 核对 latest=5.16.7（whl 1,056,416 B + sdist 18,883,792 B）。教训：write_to_file 写含中文的 Python 脚本到 %TEMP% 后经 uv run 执行，脚本内中文字符串会被 GBK 破坏（PR 正文乱码），须用 \u 转义的纯 ASCII 源码，乱码后可用 PATCH pulls/<n> 修复。

### 2026-11-26 11:39 #4pom

v5.16.8 发布完成（2026-11-26）。版本判定：v5.16.7 后 7 个提交（1 feat 溯源背撑 lint + 2 fix + docs）→ 用户指定 patch bump 到 5.16.8。四处版本同步（pyproject.toml / codewiki/__init__.py / uv.lock 经 uv lock 刷新 / server.py 经 __version__ 注入）。闸门：聚焦 lint 测试 11 passed；ruff 修复 tests/test_job_state.py:341 F841（未跟踪的 .codebuddy/skills/ui-ux-pro-max/ 下 14 个错误不入库不处理）；全量 pytest 1403 passed/2 skipped（12:46）。GitHub 侧：bump 4d911754 + style d8ef71b1 推 develop；PR #50 CI 绿（Lint+Test）后合并（merge commit d8dd440）；Release id 458920736 经 Release API target_commitish 创建，tag v5.16.8 远端自动打上。PyPI 侧：uv publish 直接成功（TLS 未被干扰），token 从 keyring 取经 UV_PUBLISH_TOKEN 环境变量传入；JSON API 核对 latest=5.16.8（whl 1,067,233 B + sdist 19,037,430 B）。发布内容：续接会话避免重复选择任务、溯源背撑 lint（provenance_backstop 第 27 项）+ 两处 submit 源目标存在性校验、场景块 frontmatter 修复、README 一键装机入口。

### 2026-11-28 13:17 #jyqz

v5.17.0 发布完成（2026-11-28）。版本判定：v5.16.8 后 13 个提交（2 feat 多语言分析扩展+增量缓存加固、Rust/Ruby 分析器薄适配 + 3 fix + docs）+ 工作区未提交 fix → minor bump 到 5.17.0。四处版本同步（pyproject.toml / codewiki/__init__.py / uv.lock 经 uv lock 刷新 / server.py 经 __version__ 注入）。闸门：聚焦测试 83+19 passed、OKF 回归 127 通过 0 失败（此前 6 条失败断言已随本次改动修复）、ruff 修复 3 个测试文件格式化（style 提交 7b061658）、全量 pytest 1902 passed/12 skipped（10:52）。GitHub 侧：bump 569c4fed 推 develop（feature 分支 feat/codewiki-upstream-b1-b5-c2-c3 先快进合入 develop 再推）；PR #51 CI 绿（Test+Lint）后合并（merge commit bf855f02）；Release id 461319311 经 Release API target_commitish 创建，tag v5.17.0 远端自动打上。PyPI 侧：uv publish 直接成功（TLS 未被干扰），token 从 keyring 取经 UV_PUBLISH_TOKEN 环境变量传入；JSON API 核对 latest=5.17.0（whl 4,461,940 B + sdist 22,587,832 B）。发布内容：多语言分析器（Dart/Go/Lean/Scala/Zig/Vue）、artifact_facts/clustering_validator/ownership/reference_index/tree_repair/write_guard 新工具、分析器组件 ID 与产物路径统一正斜杠（Windows 兼容）、safe_write Windows 文件锁重试、get_prompt 显式 output_dir 定位符。教训：Release API target_commitish 用短 sha 会报 422 tag_name is not a valid tag，须用完整 40 位 sha。

### 2026-11-30 20:08 #dz4i

v5.17.1 发布完成（2026-11-30）。版本判定：v5.17.0 后 3 个提交（1 feat 单仓与多仓统一 setup 141fd5ee + 1 docs + 1 style）→ 用户指定 patch bump 到 5.17.1。四处版本同步（pyproject.toml / codewiki/__init__.py / uv.lock 经 uv lock 刷新 / server.py 经 __version__ 注入）。闸门：聚焦测试 114 passed（22s）；ruff check + format 全过；全量 pytest 1938 passed/12 skipped（11:23）。GitHub 侧：feature 分支与 develop 真分叉（两边各有一个内容完全相同的 style 提交 7b061658/a07ea314，cherry-pick 重复），普通 merge 自动解决；合并前 repowiki 自动产物冲突用 git stash push -- <具体文件> 暂存、合并后 stash pop 恢复；bump 986caeb1 推 develop；PR #52 CI 绿（Test+Lint）后合并（merge commit 748bc340）；Release id 463318283 经 Release API target_commitish=完整 40 位 sha 创建，tag v5.17.1 远端自动打上。PyPI 侧：uv publish 直接成功（TLS 未被干扰），token 从 keyring 取经 UV_PUBLISH_TOKEN 环境变量传入；JSON API 核对 latest=5.17.1（whl 4,470,289 B + sdist 17,075,598 B）。

### 2026-11-30 20:09 #zt0s

v5.17.1 发布完成（2026-11-30）。版本判定：v5.17.0 后 3 个提交（1 feat 单仓与多仓统一 setup 141fd5ee + 1 docs + 1 style）→ 用户指定 patch bump 到 5.17.1。四处版本同步（pyproject.toml / codewiki/__init__.py / uv.lock 经 uv lock 刷新 / server.py 经 __version__ 注入）。闸门：聚焦测试 114 passed（22s）；ruff check + format 全过；全量 pytest 1938 passed/12 skipped（11:23）。GitHub 侧：feature 分支 feat/codewiki-upstream-b1-b5-c2-c3 与 develop 真分叉（develop 独有 7b061658 style 提交，与 feature 的 a07ea314 内容完全相同，系 cherry-pick 重复），普通 merge 自动合并（merge commit 5302722f）；bump 986caeb1 推 develop；PR #52 CI 绿（Test+Lint）后合并（merge commit 748bc340）；Release id 463318283 经 Release API target_commitish=完整 40 位 sha 创建，tag v5.17.1 远端自动打上。PyPI 侧：uv publish 直接成功（TLS 未被干扰），token 从 keyring 取经 UV_PUBLISH_TOKEN 环境变量传入；JSON API 核对 latest=5.17.1（whl 4,470,289 B + sdist 17,075,598 B）。发布内容：单仓与多仓统一 setup（持久化工作区模式与布局、幂等续跑、业务仓安全克隆、托管内容冲突保护）。

### 2026-12-01 10:04 #mrds

v5.17.1 发布后收尾（2026-12-01）：① 构建分支核实——包在 develop@986caeb1（bump 提交）上 uv build，tag v5.17.1 指向 main merge commit 748bc340，git diff 986caeb1 v5.17.1 -- codewiki pyproject.toml uv.lock 为空，三点同源无漂移。② 蒸馏竞态教训：同一会话内对同一任务重复派发蒸馏 worker（我误判「新积压」worker 已关停而重派「积压重派」），两个 worker 并行蒸馏同一条 v5.17.1 对话，产出重复草稿——处置：保留合并版笔记（发版合并 feature→develop 时 --ff-only 失败的三步排查）+ workaround 笔记（repowiki 产物冲突定向 stash），reject 内容被完全覆盖的第三条；教训：派发后台 worker 前先确认旧 worker 真实状态（shutdown_response 到达才算关停），同任务同积压只派一个 worker。③ AGENTS.md 已修正：OKF 回归描述从「126 项断言 / 120 通过 6 失败」更新为「127 项断言 / 127 通过 0 失败，continue-on-error 可考虑移除」（实测验证）。

### 2026-12-01 14:26 #jua9

v5.17.2 发布完成（2026-12-01）。版本判定：v5.17.1 后 11 个提交（1 feat 检索分页/工具遥测/文档质量治理 + 2 fix + 3 refactor）+ 工作区未提交改动 → 用户指定 patch bump。四处版本同步。闸门：聚焦测试 31+85+43 passed；ruff 全过；全量 pytest 2064 passed/13 skipped（12:31）。GitHub 侧：fix 提交 5b57dead（codewiki-setup 静态资产 name 恒为 kebab，配合技能市场独立发布；同步测试断言与 ADR-0019 修订记录 2026-12-01 例外条款）+ bump 4968cdcf 推 develop；PR #53 首跑 CI Test 失败——test_analyzer_correctness.py monkeypatch 的 _analyze_javascript_file 已被 e7c4adc0 注册表重构移除（Windows 无 SIGALRM skip 未暴露，CI Linux 才执行），改为 patch registry._REGISTRY["javascript"] 工厂（提交 df4142be），复跑全绿合并（merge commit 9fbe4a7d）；Release id 464362701 经 target_commitish=完整 40 位 sha 创建，tag v5.17.2 远端自动打上。PyPI 侧：uv publish 直接成功（TLS 未被干扰），token 从 keyring 取经 UV_PUBLISH_TOKEN 传入；JSON API 核对 latest=5.17.2（whl 4,505,903 B + sdist 18,677,023 B）。三点同源核实：tag v5.17.2 = origin/main = 9fbe4a7d。教训：①发布期间并行会话抢先提交了工作区 fix 改动（d24ed356），重查 git log 后确认内容一致无需重做；②CI-only 测试（依赖 SIGALRM 等 Linux 特性）在 Windows 本地永远 skip，重构删除被 patch 的方法名时本地闸门无法暴露，须留意测试对内部方法名的耦合。

### 2026-12-01 16:05 #9ap3

v5.17.3 发布完成（2026-12-01，用户指定跳过全量测试）。版本判定：v5.17.2 后 4 个提交，核心是 b5b46fae feat(mcp)——reject_note 拒绝即软删除入 .trash/（写入 reject_reason + confidence_level=shadow 供审计），新增 retire_note 工具承接聚合退役语义（保留 notes/ 标记 deprecated），聚合 prompt/技能/locales/schema 模板退役指引全部切换到 retire_note；其余为 docs/chore。按 semver 本应 minor，用户指定 patch 5.17.3。闸门：聚焦 test_confidence_lifecycle 13 passed + okf 回归 128 通过 + ruff 全过，全量 pytest 按用户要求跳过（CI 上仍跑了全量并绿）。GitHub：bump 3f89d174 推 develop；PR #54 CI 绿（Lint+Test）合并，merge commit 769df858；Release id 464446255，tag v5.17.3 经 target_commitish 打在 merge commit。PyPI：uv publish 直接成功，JSON API 核对 5.17.3（whl 4,505,903→4,507,526 B + sdist 18,077,987 B）。三点同源：tag = origin/main = 769df858。

### 2026-12-04 21:59 #zji2

v5.17.4 发布完成（2026-12-04）。版本判定：v5.17.3 后 8 个提交（3 feat：依赖摘要注入与健康度维护队列 6e629bfa、setup 自动补齐 schema 配置 4ed69c62、codewikibench regression skill v3.0 8ec19262 + docs/chore）→ 用户指定 patch bump 到 5.17.4。四处版本同步。闸门：聚焦测试 115 passed/1 skipped；ruff format 修复 4 文件（doc_writer/prompt_template/test_dependency_summary_injection/wiki_lint，style 提交 3bd7b00e）；全量 pytest 2096 passed/13 skipped（10:30）。GitHub：bump 2347672c 推 develop（首次提交误带入暂存区 repowiki/tasks/发版本 记忆产物，reset --soft 后用 restore --staged -- repowiki/tasks 目录通配拆分重提）；PR #55 CI 绿（Test+Lint）合并，merge commit b8b67cfc；Release id 469233936 经 target_commitish=完整 40 位 sha 创建，tag v5.17.4 远端自动打上。PyPI：uv publish 直接成功（TLS 未被干扰），token 从 keyring 取经 UV_PUBLISH_TOKEN 传入；JSON API 核对 latest=5.17.4（whl 4,515,732 B + sdist 18,137,628 B）。三点同源：tag = origin/main = b8b67cfc。发布内容：依赖摘要注入与健康度维护队列、setup 自动补齐 schema 配置、codewikibench regression skill v3.0、竞品调研文档与 README 更新。

### 2026-12-21 14:40 #qooe

v5.17.5 发布完成（2026-12-21）。版本判定：v5.17.4 后 3 个提交（S1 分析基准指纹与重放闸门 a5f30b6、S2-B 发布闸门与回滚日志 d8baf80、S2-B 复核整改 7d061e5）+ 工作区未提交 feat（文档导入诚实性增强 P0-P3：PDF 扫描件检测闸门 allow_scan、retract 引用回看 affected_pages、pptx/msg 格式扩展）→ 用户指定 patch bump 到 5.17.5。四处版本同步。闸门：聚焦 23 passed；ruff 全过；全量 pytest 2152 passed/13 skipped（16:07）。GitHub：fix 提交 dbd06b7 + bump 0f2f761 + CI 修复 8e2ae22 + 测试断言补提交 d66f0b2 推 develop；PR #57 两次 CI Test 失败后全绿合并（merge commit 2a81281）；Release id 490796817 经 target_commitish=完整 40 位 sha 创建，tag v5.17.5 远端自动打上。PyPI：uv publish 直接成功（TLS 未被干扰），token 从 keyring 取经 UV_PUBLISH_TOKEN 传入；JSON API 核对 latest=5.17.5（whl 4,535,250 B + sdist 19,975,446 B）。三点同源：tag = origin/main = 2a81281。CI 两次失败根因与修复：① `uv run pytest`（脚本入口）不把仓库根放进 sys.path，`from tests.conftest import PY_B/page_body` 解析到依赖携带的 site-packages/tests 顶层包（caio 0.12.2 的 RECORD 含 tests/），收集 ImportError；本地绿是因为 `uv run python -m pytest` 把 CWD 放进 sys.path。修复：ci.yml 测试命令改为 `uv run python -m pytest`。② test_source_convert.py::test_convertible_suffixes 断言旧格式集——工作区改动漏提交（只 add 了 registry/source_ingest/test_source_honesty 三个文件），补提交 d66f0b2。教训：工作区多文件改动时提交前用 git status 逐文件核对，配套测试文件的断言更新容易漏。

### 2026-12-21 16:18 #ot2r

蒸馏草稿确认与方案 B 落地（2026-12-21）：① 两条蒸馏草稿笔记经用户确认落盘（stable）：P0 扫描件闸门 empty_output 覆盖缺口（pitfall）+ OCR 委托评审默认排除 tests 目录（lesson）。② empty_output 处置用户选 B：保持 fail-open，空文本层 PDF 在返回体附加 convert_hint 提示语（可能是扫描件、建议 OCR），非 PDF 保持原行为；实现落 source_ingest.py（convert_hint 字段透出），新增 2 测试用例，聚焦测试 25 passed，ruff 全过，提交 ccd79f6 已推 develop。注意：该提交在 v5.17.5 tag 之后，属下一版本内容。③ 过程踩坑：git commit 时后台 worker 写的 repowiki 产物（蒸馏笔记/记忆压缩文件）混入提交（7 文件），已 reset --soft 拆分重提（2 文件）——后台 worker 运行期间提交前必须逐文件核对 git status，与既有教训笔记 2026-10-29 一致。
