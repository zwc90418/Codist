合同指定的 10 项回归全部通过。`test_doc_review_run` 仍是 12 个失败、0 错误，失败名称和顺序与基线逐行一致。

- M6 整套跑了 66 项，仍有改动前就存在的 3 个失败。工作区内的独立探针确认 `os.link` 返回 `WinError 5`。
- 五套关联回归中，三个套件共 45 项通过。另两个套件受硬链接和 junction 权限限制，合跑结果为 15 个失败、3 个错误。
- 本轮文件的 `git diff --check` 通过。全仓复查因 `AGENTS.md` 并行改动中的 5 处行尾空白退出 2。

修复夹具后，我还恢复了两条原有判据：PRD delta 遇到坏注册表或缺 ARCH pin 时阻断，里程碑入口将坏 JSON 报为「计划读不了」。未改账本、图纸、ARCH、`reviews/` 或 0058/0059 文件，未提交。

[施工报告](F:/codist/dispatch/DRW-0056/T02/report-r35.md) · [阻塞与复验步骤](F:/codist/dispatch/DRW-0056/T02/blocked-r35.md)