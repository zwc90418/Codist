VERDICT: changes-requested; P0=0 P1=4 P2=1 P3=0

P0: none

P1:

- **F-01/F-02 的外层断言不可被收口器执行。** [drawings/DRW-0002.md:4016](/F:/codist/drawings/DRW-0002.md:4016)、[4993](/F:/codist/drawings/DRW-0002.md:4993)、[5366](/F:/codist/drawings/DRW-0002.md:5366)：收口器使用 `cmd.split()` 后直接执行参数数组，不解释管道。按其解析方式只读复核 T07/C-03，实际退出 **3**，管道被报为非法参数。即使手工用 shell 执行，负例包装也没有检查内层退出码，且 `2>&1` 无法证明码来自 stdout。**修法：**改用可直接执行的测试入口，在内部捕获子进程退出码和独立 stdout，精确断言 `returncode == 2` 与首行码；C-16 同时断言成功、两个用例各自通过、无 skip。同步 `expected` 与正文。

- **新增 W-23/W-24 声明了不存在的调用链。** [drawings/DRW-0002.md:1424](/F:/codist/drawings/DRW-0002.md:1424)、[1439](/F:/codist/drawings/DRW-0002.md:1439)：plan 使用 `ledger_store.events()`；milestones 使用 `verified_events()` → `verify_chain()`，均不调用 `envelope_report()`。负例却另跑 `ledger verify --schema`，不能证明这两个入口的接线。**修法：**按真实读取链路声明依赖，负例通过对应入口验证；若当前 schema 无法诚实表达引用入口，应登记规则缺口，不能用虚构接线消除门禁。

- **迁移破坏了保留的 T01/C-04。** [drawings/DRW-0002.md:1683](/F:/codist/drawings/DRW-0002.md:1683)：既有干跑已记录退出 **1**；`tests/test_declaration_at2.py:57` 的降版转换未清除 @7 专属 `do`。只做内存结构核对即可重现 **86 条 `E_FIELD_UNKNOWN`**，与步骤要求退出 0 冲突。**修法：**安排兼容转换修复，完整处理降版字段及引用接线，保留原测试目标和 case，再补通过收据；不能仅声明迁移完成。

- **干跑未完成，却已填写确认。** [dispatch/DRW-0002/dry-run.md:506](/F:/codist/dispatch/DRW-0002/dry-run.md:506)、[drawings/DRW-0002.md:5535](/F:/codist/drawings/DRW-0002.md:5535)：rev26 只有说明，没有承诺的结果表；仅八份输出，其中 C-02 退出 2、C-04 退出 1、C-05/C-06 为 `DEFERRED`。确认时间 `23:59+08:00` 虽晚于文件 mtime `19:32:36+08:00`，却也晚于本次核对时刻约 `21:06+08:00`。**修法：**完成该稿干跑、逐项处置失败和缺口后，以实际确认时间重新签署。

P2:

- **F-04 仍未完全闭合。** [drawings/DRW-0002.md:216](/F:/codist/drawings/DRW-0002.md:216)、[297](/F:/codist/drawings/DRW-0002.md:297)：正文负例表仍列原命令及退出 2，机器块已改成包装命令及退出 0；T07/C-03、C-04 正文还遗漏 `--stage list`。C-16 表也没有可执行的完整断言命令。**修法：**最终命令确定后同步全部受影响表行，明确内外层退出码。T01 表行、十二任务概览、T10/C-01 和 C-18/C-19 已对齐。

P3: none

非阻断核对说明：

- F-03、F-05、F-06 已落实；指定四模块层级与 ARCH rev19 一致，声明依赖方向合法。
- 12 个任务、86 个步骤及 scope 均保留；追溯仅在 T10 补 REQ-49/AC-65。66 个交付物都有 infrastructure，新增 19 个均为现有测试或夹具。
- 只读 `drawing check --stage list` 仅报 `E_PLACEHOLDER_MISSING`，未再报 @7 迁移规则错误；当前没有并发图纸导致的外部 finding。评审落盘后仍需复核。
- confirmation 四键及重算 hash 一致：`61a05558…38d1576`。工作区其他图纸、账本等改动在评审开始时已存在，无法仅凭工作树归因于本轮；PRD、ARCH、rev25 评审记录未见修改。
- 全程未写文件、未跑测试套件。