# 代码评审：DRW-0059 rev2 / T04「宿主准入凭证与生产桥单次调用接缝」（repair, Round 2）

你是独立只读代码评审者（`gpt-6.2-astra`，read-only，**不要运行测试套件、不要写盘**）。只读代码、图纸、ARCH 与测试，输出可复核的结论。

## 本轮背景

`dispatch/DRW-0059/T04/agy-r1.md` 报告：R1 的 12 条写集内 P1（F01、F02、F04、F05、F07、F08、F10、F11、F12、F13、F14、F15）已修复；R1 的 4 条 boundary findings（F03、F06、F09、F16）因 `DRW-0059 rev2 / T04` 的 `must_not` / `done_when.fail` 无法在本任务内修复，已写 `blocked.md`。督导已裁定：**F03/F06/F09 是 T04 禁止写集内的设计级加固，明确不在本轮验收范围；F16 是写集登记遗漏，按 P2 记账，由下一次图纸修订或后续任务补登。** 本轮评审不要求也不允许建议修改 `review*.py`、`worker.py`、`channel_adapter.py`、`process_tree.py`，也不要求新增账本事件类型。

## 权威边界（只读）

- `drawings/DRW-0059.md` 的 T04 块：C-12…C-17、`must_not`、`done_when`，特别是 `done_when.fail` 的「不得放宽 review*.py 禁写」。
- `arch/ARCH-0001.md`：`supervisor_bundle`、`supervisor_wake` 为 existing/service；`supervisor_bundle_state` 为 planned/service；通用上限 400。
- `dispatch/M10/investigation-supervisor-bundle.md` 第 3、6 节。
- 本任务写集：`src/codist/supervisor_bundle_state.py`、`src/codist/supervisor_bundle.py`、`src/codist/supervisor_wake.py`、`tests/test_supervisor_bundle_state.py`、`tests/test_supervisor_bundle.py`（最后一个为测试适配，已知未登记，见 F16）。

## 必须核实的事实（逐条给 `file:line`）

1. **禁止文件未改**：`git diff --name-only` 相对 `HEAD` 是否只有上述 5 个文件；`review*.py`、`worker.py`、`channel_adapter.py`、`process_tree.py`、`code_bundle.py` 是否为零改动；是否新增账本事件类型或改队列 schema。
2. **12 条写集内修复是真的**，不是只改测试或只改注释：
   - F01 缺账本/链尾不一致判 `CONFLICT`，零回退；
   - F02 两个入口共用活动派工授权（requested + started + 当前 attempt + pin），未启动/已结束零调用；
   - F04 首绑、`rd-*`/`rdc-*`、回执/报告的孤立或回滚一律 `E_REVIEW_RECORD_STALE`；
   - F05 `produce` 只接受宿主签发 `AdmittedRequest`，拒绝调用方自报 `code_facts`/裸摘要/跨仓库 state；
   - F07 材料键与门禁实际输入来自同一冻结副本；
   - F08 发布前新增路径阻断且失败回滚旧 `task.diff` / `code-bundle.json`；
   - F10 发布前排他绑定轮次，败者不能覆盖胜者清单；
   - F11 冷重启保留回执仍按宿主记录重建，零二次评审；
   - F12 `built_only` 不伪造 `completed`，结果未知只留调用 claim；
   - F13 `mreg-*` 最终提交点，半成品可一致重试；
   - F14 门禁输出有界读取/预算；
   - F15 POSIX 可执行位保留。
3. **六条 C 测试**（`tests/test_supervisor_bundle_state.py`）是否真实覆盖 C-12…C-17 的业务断言：受管错 run/task、冷启动无 producer、首绑回滚、同 diff 不同基线/pin、真实桥冷重启、门禁只读 + 独立输出 + 发布前新增路径。是否用 mock 代替了真实 `code_bundle.verify_bundle` / `HostReview` / 子进程。
4. **假绿**：退出 0 但 auto-denied / 空输出 / 只改自报字段是否仍会判失败；POSIX 分支是否在未验证隔离时打印 `ISOLATED_OK`（若是，作为 P2 记 note，不阻断本轮；但请明确指出）。
5. **行数与写集**：三个源文件行数（≤400，`supervisor_wake.py` 净增 ≤0）；`tests/test_supervisor_bundle.py` 原有 3 条业务断言是否保留。
6. **F16**：确认 `tests/test_supervisor_bundle.py` 确实不在 rev2 T04 `declarations.writes`；只记 P2 note，不要求本轮修。

## 输出格式

1. 首行 `verdict: pass` 或 `verdict: fail`。**只有在写集内存在 P0/P1 时才 fail**；F03/F06/F09 以及 F16 按上述裁定不计入 fail。
2. `P0=N P1=N P2=N P3=N`（P2 仅记账，不改变 verdict）。
3. Findings 按严重度列出：`id | severity | file:line | 问题 | 可执行修法`。无则写 0。
4. 单列 `OUT_OF_SCOPE` 段：F03、F06、F09、F16 的现状与为什么不在本轮写集；不要把它们写成 P0/P1。
5. 若认为某条只能靠部署环境证明，明确写「静态不可证」，不要用代码形状冒充已证。
