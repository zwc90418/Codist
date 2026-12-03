# DRW-0056/T02 R35 收口阻塞

10 项合同回归定向跑通。M6 整套 66 项与五套关联回归的全绿收据仍缺。

| 对象 | 卡住的规则 | 已验证 |
| --- | --- | --- |
| ReviewArgue.test_cli_requires_evidence_ref | [review._publish_no_clobber](../../../src/codist/review.py#L113) 使用 os.link 原子发布反证，不得覆盖已有文件 | 改动前后均在发布 .pending 时收到 WinError 5 |
| ReviewEntry.test_c2、test_c3 | [review_report.probe_publication](../../../src/codist/review_report.py#L52) 必须先证实同目录支持硬链接，再允许发布 | test_c2 报 E_CAPABILITY /publish。test_c3 在进入目录替换断言前就被发布探针挡住。两项改动前后均复现 |
| review_channel、review_run_path | 评审发布探针和夹具需要硬链接，目录链接用例需要 Windows junction | 合跑为 15 失败、3 错误。直接建硬链接的用例收到 WinError 5，junction 夹具的 mklink /J 退出 1 |

按合同将 TEMP 与 TMP 设为 F:\codist\.tmp 后，独立 Python 探针在该目录新建临时文件。os.link 返回 PermissionError，winerror=5。同一个源文件执行 os.replace 成功。发布门禁、链接断言和产品发布代码保持原样。

下一步是在允许同目录硬链接和 junction 的本地 Windows 工作区，用合同中的同一解释器及 TEMP/TMP 设置复跑 tests.test_m6_review 和五套关联回归。补齐 Ran 66 tests → OK 和 Ran 93 tests → OK 的收据后再收口。

全仓 git diff --check 的首次检查退出 0，最终复查因 AGENTS.md 的并行改动退出 2。涉及第 41、42、102、108、109 行。本轮路径检查退出 0。由该文件的改动者处理 Markdown 行尾空格后，复跑全仓检查。
