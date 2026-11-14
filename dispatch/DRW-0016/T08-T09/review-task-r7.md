# DRW-0016 / T08 + T09 自评审 r7（只读复审）

你是评审者。**只读审查，不要运行测试套件**，不要改任何文件。r6（`codex-r6.md`）给了
`P0=0 P1=1 P2=1`，本轮已按每一条修过；请先逐条确认修复，再独立复查同样的五个面。
按 P0/P1/P2 分级，每条带 `file:line`、判据与修法；没有问题的项写 0；最后给
`P0=… P1=… P2=…`。若全部为 0，请明确写“可以收口”。

## r6 项的修复位置（请逐条核）

| r6 项 | 修复 |
|---|---|
| P1 里程碑正文可“修改 + 重绑哈希”自证 | `review_store.py::_milestone_content_hash` 增加计数对账：`milestones` / `requirement_milestone` 长度必须等于 `milestones.confirmed` 的 `milestone_count` / `requirement_count`（真实账本 10/10、139/139 对得上）；`ReviewInput.test_c4` 增加“保持 prd/arch pin、改正文（多一个里程碑）、重绑字节哈希 → stale”的配对断言；夹具事件计数与正文对齐（0/0） |
| P2 scope 字段显式 `null` 被当成空范围 | `review_checks.py::_scope_view` 区分“缺字段”与“显式 null”：null → `E_TYPE_MISMATCH: /scope/<field>`；`ReviewInput.test_c3` 对四个面各有一个 null 负例 |

**必须知道的能力边界**：里程碑计划没有账本级正文摘要——`milestones.confirmed` 的
payload 只有 `prd`/`arch` pin 与两个计数，没有 plan hash；`ledger_shapes.py` /
`ledger_core.py` 不在本任务允许写入的文件内（任务书硬规矩第 1 条），本轮也不能新增
事件类型/键。因此计划正文只能核到“pin + 计数 + 字节哈希（报告绑定）”；**更强的 plan
正文摘要需要 T10+ 的账本 schema 变更**。如果你认为这一层不够、必须在本轮解决，请把它
标成 P1 并在修法里明确“需要先写 `dispatch/DRW-0016/T08-T09/propose.md`（schema 变更）
再停”，不要按“本轮可改代码”计。

## 必答的五个问题

1. **三轴是否真从注册事实/账本算？** 有没有入口让报告“自证”？没有上一版声明 delta
   是否必拒；`stage` 六档能否从既有事件推出（含“没有 task.* 但已收口”“收口后重开”
   与“再收口”）；注册表/账本读不了、坏条目、非法 revision（含里程碑 `object.rev`、
   注册表路径是目录）是否 fail-closed；投影落后账本时是否以账本为准。
2. **`@2` 的上限/排序/逐字节复现是否有真断言？`@1` 是否真被排除在放行之外？**
3. **`bind_inputs` 是否把 stale 降级成 warning、或只绑路径不绑字节？** 被评制品本身的
   内容是否从注册事实复核；完整 pin 集合是否从已注册内容取（含 `architecture.arch`
   真实形状与里程碑计划）；删 pin / 逻辑名材料 / 错 rubric / 孤立快照 / 坏 pin /
   改快照后重绑 / 畸形 scope 是否都拒；coverage 是否对传入 `scope` 逐项核。
4. **两条探针是否“先真实调用再无条件 fail”且消息逐字一致？**
5. **有没有改 `ReviewEntry` 或其它既有测试？** T02 的 `_report_channel` 是否仍解析
   第一段 ```json 围栏；有没有放宽/删测试/加 skip。

## 额外检查

- 新拒绝码 / 新 `codist.review` 子命令：应为 0。
- 判定路径 `datetime.now()` / 墙钟：应为 0；`at=unspecified` 是否被当放行时点。
- `run` 写报告是否仍走 `review_schema.validate_report`。
- 新用例是否真断言退出码/码/副作用；夹具是否 `tempfile` + `addCleanup`。
- 收据与 `run/gates.log` 的最终 `k` 系列（`01k`…`05k`、`01k`…`03k`、`90k`…`98k`）
  退出码与 sha256；`90k` 的 `Ran NNNN / OK` 与报告数字是否一致。
