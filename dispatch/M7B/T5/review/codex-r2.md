**复审不通过。** r1 的 9 条 P1 中，6 条闭环，3 条未闭环：**P1-4、P1-5、P1-8**。原 P2-1 已闭环。全量收据确实只有获准的 M6 已知失败，不是本次拒绝原因。本次仅做静态读取，未修改文件、未运行测试套件。

**仍阻断的三项**
- **P1-4｜仍有未声明的状态变更。** F2 已声明 `task.accepted`，F6 明细也证实五个码逐一清除；但 F7a 仍是同一问题的现成反例。`tests/test_gate_liveness.py:1486` 写入 ARCH rev3 时传入 `state_refs=()`，随后两条变更 CLI 手写 argv、没有 `cmd_refs`。追踪器只遍历这些引用，空引用不会失败。`dispatch/M7B/T5/liveness-report.json:1295` 已记下空的 `state_changes`，`dispatch/M7B/T5/liveness-report.json:1341` 则显示手写的 `impact_cone record` 实际清除了 `E_IMPACT_HOLD` 和 `E_ALIGNMENT_REQUIRED`。**修复判据：**将这条实际解除阻塞的路径绑定到声明，并让缺少绑定的变更步骤直接失败。
- **P1-5｜真实的 `E_INPUT` 仍能被判成空集。** F4b 的原反例已修，但 F9 空账本探针在 `tests/test_gate_liveness.py:1713` 允许退出码 `(0, 2, 3)`，随后只保留 `E_LEDGER_EMPTY`。把 `(3, "", "E_INPUT: missing file")` 交给**这处实际配置**：文本解析得到 `E_INPUT`，过滤后活跃集为空，不抛 `ProbeError`。这不是虚构出口：`src/codist/plan.py:125` 的 `E_INPUT` 和 `src/codist/plan.py:134` 的 `E_LEDGER_EMPTY` 都退 3。现有七组负例测的是默认配置，没覆盖这个例外。**修复判据：**F9 只接受退出码 3 与 `E_LEDGER_EMPTY` 的匹配组合；相同退出码搭配 `E_INPUT` 必须抛错。
- **P1-8｜AC-48 已补齐，AC-81 仍未证明替换进入账本和收口报告。** 四字段校验、解析门和运行器负例都在；但 `tests/test_six_ac_tightening_e2e.py:349` 只向调用方的 Python 列表 `append`，随后对同一列表计数。可复核输入就是 `tests/test_six_ac_tightening_e2e.py:478` 的 `events=[]` 和完整 `valid`：它能返回 `recorded, 1`，无需写入隔离仓账本。真实 `closure check/confirm` 在 `tests/test_six_ac_tightening_e2e.py:770` 只断言 `ok/gaps/closed`，不读取替换条数。**修复判据：**同一次替换须能从隔离仓的 `Ledger(root).verified_events()` 回读，并由真实收口报告给出对应计数；被拒的替换不得增加该计数。

**已闭环的七项**

| r1 项 | 静态核验结果 |
|---|---|
| P1-1 | `tests/gate_remedies.py:27` 扫描普通消息及 f-string 首段的 `CODE:`；`tests/test_gate_liveness.py:2055` 覆盖文档串排除及真实 `--fail-on E_MADE_UP`。独立从分类表和冻结清单计得 `30 + 26 + 363 = 419`，无重复，所列 12 个新增码均在其中，与两份收据一致。 |
| P1-2 | `E_PLACEHOLDER_MISSING` 在状态表、不在候选清单。`tests/test_gate_liveness.py:1098` 保存候选原始字节，写匹配摘要占位后复验、注册，并在整个序列结束后再次逐字节比较。 |
| P1-3 | `tests/gate_remedies.py:105` 的八条人工 remedy 已换为可执行操作；`tests/test_gate_liveness.py:2107` 逐条调用，且对 waiver 回读 `review.waived`。原来的缺参和只读诊断反例已消除。 |
| P1-6 | `tests/test_gate_liveness.py:1526` 对真实 `ARCH-0001.rev3.md` 分别删除、篡改，核对对应拒绝码及拒绝时未生成注册表，再恢复原始字节重建。F7 明细列有两个快照码。 |
| P1-7 | `tests/test_six_ac_tightening_e2e.py:224` 在升版前逐图执行 `drawing close`；`tests/test_six_ac_tightening_e2e.py:576` 回读关闭事件，按 `drawing_id` 精确核对四张历史图、关闭原因及无关图对照。原“没有真正关闭受影响图”的反例已消除。 |
| P1-9 | `dispatch/M7B/T5/full-suite.out:189` 是唯一 `FAIL:`，原因为 `E_ARCH_MODULE_UNMAPPED: src/codist/alignment.py`；`dispatch/M7B/T5/full-suite.out:364` 记录 3454 项、1 失败、3 跳过，无第二个失败。 |
| P2-1 | `tests/test_gate_liveness.py:1827` 把函数观测标为 `milestones.arch_gate_report`；F9d、F9e 均在解除前另跑真实 `milestones confirm`，要求退出码 2 及各自的目标码。明细收据同时列出两类观测点。 |

**新增 P2 advisory（不阻断）**
- **在途图收口后的 `stale_drawings` 未再次扫描。** `tests/test_six_ac_tightening_e2e.py:656` 证明四图在对齐前为 stale；对齐后验证的是 `alignment.pending`，而 `tests/test_six_ac_tightening_e2e.py:792` 返回的 `stale_drawings` 来自另一个历史图隔离根。可复现输入：若第二阶段收口后的扫描仍返回 `[{"drawing_id":"DRW-0001"}]`，现有断言不会读取它。建议在同一在途根收口后再扫一次并断言为空，或把收据描述限定为“待对齐集合归零”。

`HEAD` 核实为 `d29dbcc`。工作树另有 `docs/TODO.md`、`drawings/DRW-0016.md` 的已跟踪修改及未跟踪的 `scripts/review.py`；当前快照不足以归因给 T5-FIX1，未将其计作本轮 finding。

P0=0 P1=3 P2=1 P3=0
CONCLUSION: fail