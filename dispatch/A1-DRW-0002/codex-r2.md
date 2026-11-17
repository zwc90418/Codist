VERDICT: changes-requested; P0=0 P1=2 P2=1 P3=1

- **P1 — W-23/W-24 的接线证据仍不成立。** [drawings/DRW-0002.md:1428](/F:/codist/drawings/DRW-0002.md:1428)、[1443](/F:/codist/drawings/DRW-0002.md:1443)：`plan_model.load_events()` 实际调用 `ledger_store.events()`，后者明确不验证哈希链，并不经过 `verify_chain`。W-23 的负例又运行 `milestones`，无法证明 plan 接线。W-24 的正常调用链成立，但所用夹具只有 `HEAD.json`、缺少 `current.jsonl`，会在 `ledger_store._segments()` 提前报错，尚未进入 `verify_chain`。应按真实调用链声明，并使用确实到达目标函数的负例。

- **P1 — 干跑及重签尚未闭合。** [dispatch/DRW-0002/dry-run.md:510](/F:/codist/dispatch/DRW-0002/dry-run.md:510)、[drawings/DRW-0002.md:5557](/F:/codist/drawings/DRW-0002.md:5557)：最终复查仍没有结果表，只有八份旧输出；C-04 仍记录退出 1，C-05/C-06 为 `DEFERRED`。确认时间仍为 `23:59+08:00`，晚于本次复核时刻。副本中正在执行不等于已交付收据；需补齐结果、处置失败后按实际时刻重签。

- **P2 — C-16 尚未逐个断言两个用例成功。** [tests/test_negative_cli.py:132](/F:/codist/tests/test_negative_cli.py:132)：目前只检查两个名称出现，以及输出任意位置存在一次 ` ... ok`。一个用例 `ok`、另一个 `expected failure` 时，退出码仍为 0，也没有 `FAILED/ERROR/skipped`，包装会错误通过。应分别绑定完整测试标识与其 `ok` 状态。

- **P3 — “全部负例检查 stdout 首行”的说明不准确。** [drawings/DRW-0002.md:606](/F:/codist/drawings/DRW-0002.md:606)、[tests/test_negative_cli.py:98](/F:/codist/tests/test_negative_cli.py:98)：T06 检查的是 stdout 任意行出现 `E_PORT_*`；portability 的既有首行是计数。这保留了原负例语义，但应在正文及交付物说明中明确例外。

逐项闭合核对：

- 上轮 P1①：管道及 stdout 混流问题已修；C-16 仍有上述 P2。
- 上轮 P1②：未闭合，见接线 finding。
- 上轮 P1③：代码修复成立，五个原测试及核心断言保留；`do`、引用接线及孤立引用清理属于降版适配，`@6 → @7` 属当前态更新。通过收据仍待补。
- 上轮 P1④：未闭合，见干跑 finding。
- 上轮 P2：受影响正文命令表与机器步骤已对齐，已闭合。

12 个任务、86 个步骤及 scope 未删；负例内层命令保留。T09 新增 `authority_of` 是符号引用，未改变 `ledger_core → DRW-0003/T01` 的写权移交。

全程只读，未运行测试、未写盘。