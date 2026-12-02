# 代码评审：DRW-0059 rev2 / T04（repair, Round 3）

你是独立只读代码评审者（`gpt-6.2-astra`，read-only，**不要运行测试套件、不要写盘**）。只读代码、图纸、ARCH、R2 回执与测试，输出可复核结论。

## 背景

`dispatch/DRW-0059/T04/astra-r2.md` 判 fail：P0=0 / P1=7 / P2=4。`dispatch/DRW-0059/T04/report-r2.md` 声称 7 条 P1（F02、F04、F05、F08、F10、F12、F11）和 3 条 P2（F13、F14、POSIX 探针）全部修复；F16 仍为已知 P2。工作树 `supervisor_bundle.py` 399、`supervisor_bundle_state.py` 399、`supervisor_wake.py` 400，六条 C 测试 6/6、三条原业务回归 3/3（督导复跑）。

## 权威边界

- `drawings/DRW-0059.md` T04 块：C-12…C-17、`must_not`、`done_when`（尤其 `done_when.fail` 禁放宽 `review*.py`）。
- 写集：`src/codist/supervisor_bundle_state.py`、`src/codist/supervisor_bundle.py`、`src/codist/supervisor_wake.py`、`tests/test_supervisor_bundle_state.py`、`tests/test_supervisor_bundle.py`。
- `review*.py`、`worker.py`、`channel_adapter.py`、`process_tree.py`、`code_bundle.py` 仍禁改；禁增账本事件类型/队列 schema。
- F03/F06/F09 仍是 T04 禁写集内的设计级加固，按督导裁定不计入本轮 verdict；F16 只记 P2 note。

## 必须逐条核实（给 `file:line`，并判断测试是否真的覆盖）

1. **F02**：`check_active_dispatch_ledger` 默认/两入口是否 `require_present=True`；缺账本、缺派工、requested 无 started、ended/reconciled、identity mismatch、非当前 attempt/pin 是否都零通道调用。C-14 夹具是否已补真实 requested+started，而不是靠“未启动”通过。
2. **F04**：`check_round_consistency` 是否在判重/重建/首次领取前统一调用；首绑+报告仍在但 `rd`/`rdc`/回执缺失、只有 `rdc` 无 `rd` 是否都 `E_REVIEW_RECORD_STALE` 且零新增调用。
3. **F05**：`sign_admit_token`/`verify_admit_token` 是否用 `host.key` 绑定 `repo/task/dispatch/run/round/req_sha/at`；复制后改字段是否拒绝；`facts_provider` 是否真的从三个生产入口（`__init__`、`recover`、`wrap_execute`）移除，生产只走 `_collect_default_facts`。
4. **F08**：`backup_publish_targets`/`restore_publish_targets` 是否先验证旧目标、分别恢复两份文件、逐字节回读；恢复失败是否显式报告而不是互相跳过。C-17 的“新旧 diff 不同/多硬链接”用例是否真的走到该分支。
5. **F10**：`produce`/`_produce_with_key` 是否在发布前核对 `rb-*`；同轮不同摘要经 `produce` 与评审入口竞争是否败者 stale、胜者字节不变、调用数 1。
6. **F11**：`_wrapped_poll` 是否在正常 `poll_once` 前按持久记录恢复；C-16 新进程是否保留正常回执并走正常轮询（不是只显式 `process_request`）；恢复是否只发生一次、零新增评审调用。
7. **F12**：`handle_request`/生产桥是否只在成功结果、预期报告、发布摘要、材料绑定、最终回执全部验证后写 `completed`；`None`、exit 0 空输出、无报告 JSON、报告 `BundleError` 是否都只留 claim。
8. **P2**：F13 `allow_uncommitted` 与 `mreg` 恢复；F14 退出后末次输出预算；POSIX 探针不再假绿。是否真的修了，测试是否覆盖。
9. **禁止文件/行数/写集**：`git diff --name-only`、未跟踪文件；三个源文件行数；`tests/test_supervisor_bundle.py` 三条原业务断言是否保留。

## 输出格式

1. 首行 `verdict: pass` 或 `verdict: fail`；**只有写集内 P0/P1 才 fail**，P2 只记账。
2. `P0=N P1=N P2=N P3=N`。
3. Findings：`id | severity | file:line | 问题 | 可执行修法`；无则写 0。
4. 单列 `OUT_OF_SCOPE`：F03/F06/F09/F16；不得写成 P0/P1。
5. 单列“测试证据范围”：每条 C/F finding 的测试是否真实覆盖，还是只测私有实现。
6. 若只能靠部署环境证明，明确写「静态不可证」。
