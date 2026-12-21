---
type: pitfall
title: PowerShell 下命令输出与临时文件的四个编码/语法坑：%TEMP% 不展开、utf8NoBOM 不支持、重定向是 UTF-16 LE、管道输出可能为空
tags:
- pitfall
- powershell
metadata:
  date: 2026-10-30
  confidence_level: weak
  task_id: 发版本
  source_session: 5dee23d20a5649afa4429fdc1594bc07
  severity: medium
  source_ref: conversations/conv-@command-windows-python-release-发布版本5.16.3.md
  scene: 发版本
status: stable
author: iamwangbao-163-com
generated:
  by: codewiki/5.16.5
  at: 2026-10-30 03:28:47+00:00
stale_after: '2027-04-28'
origin: conversation
verified:
- by: human:iamwangbao-163-com
  at: '2026-10-30T05:59:32Z'
source_conversations: ['conversations/conv-@command-windows-python-release-发布5.17.2版本.md', 'conversations/conv-user_command-commands-codewiki-更新单仓代码-Wiki-请增量更新代码仓库的-Wiki-文.md']

---

## 现象与正确做法（Windows PowerShell 发版/测试流程实测）

1. `%TEMP%` 是 cmd 语法，PowerShell 中不展开——`python -c "open(r'%TEMP%\\x.txt','w')..."` 会写向字面名为 `%TEMP%` 的路径，后续 git commit -F 静默不生效。PowerShell 中用 `$env:TEMP`。
2. 旧版 PowerShell 的 `Set-Content -Encoding utf8NoBOM` 报编码参数不兼容。写 commit message 等临时文件改用 Python：`python -X utf8 -c "open(path,'w',encoding='utf-8').write(...)"`。
3. PowerShell `>` 重定向产生的日志是 UTF-16 LE 编码，Python 按 utf-8 解码会得到乱码或空统计，须 `.decode('utf-16')`。
4. 长时命令（如全量 pytest 约 16 分钟）直接管道取尾部输出可能为空（缓冲问题），应重定向落盘日志文件后再读。

## Rationale

四个坑的共同特征是「命令看似执行了但结果拿不到/文件没写成」，在发版闸门等关键流程中属静默失败，排查成本高，值得固化为 Windows 环境标准做法。

## PowerShell 下 2>$null 重定向会创建字面 $null 文件：统一用 cmd /c 包裹并重定向到日志文件

> 合并自蒸馏候选：PowerShell 下 2>$null 重定向会创建字面 $null 文件：统一用 cmd /c 包裹并重定向到日志文件

## 第五坑：`2>$null` 重定向会创建字面 `$null` 文件（2026-12-01 v5.17.2 发版实测）

PowerShell 下执行 `git commit -F "%TEMP%\commit_msg_5172.txt" 2>$null` 后，仓库根目录出现一个名为 `$null` 的字面文件，须手动删除避免误入库（git status 显示为未跟踪文件，混入 git add 会进入发布产物）。

- 根因：`2>$null` 中的 `$null` 未被 PowerShell 展开为空值，被当作字面文件名成为 stderr 重定向目标写盘；命令经 cmd 等中间层执行时尤其易触发。
- 正确做法：需要丢弃/捕获 stderr 时统一用 `cmd /c "... > %TEMP%\xxx.log 2>&1"` 包裹——本仓发布流程的既有惯例（pytest、轮询脚本均落日志文件后 type 查看）。
- 与坑 4 同族：命令看似执行了但产生意外副作用，属静默失败，排查成本高。

## PowerShell 内联 python -c 多行脚本输出会被吞：复杂检查改写临时脚本文件落盘执行

> 合并自蒸馏候选：PowerShell 内联 python -c 多行脚本输出会被吞：复杂检查改写临时脚本文件落盘执行

## 第六坑：内联 `python -c` 多行脚本输出会被吞（2026-12-20 增量更新实测）

PowerShell 下用 `python -X utf8 -c "<多行脚本>"` 做 JSON 结构检查（读 module_tree.json、按模式统计组件归属）时，stdout 经常拿不到结果——命令看似执行但输出为空或被截断，同一命令反复重试连续失败 5 次以上，浪费多轮请求。

- 正确做法：把脚本写成临时 .py 文件（如 `.scratch/tree_check.py`）再 `python -X utf8 <脚本路径>` 执行，输出重定向到 txt 后读取。实测改写脚本文件后一次成功。
- 与前几坑同族：命令看似执行了但结果拿不到，属静默失败。复杂检查一律落盘脚本文件，内联 `-c` 只用于单表达式。
