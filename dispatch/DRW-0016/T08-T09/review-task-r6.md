# DRW-0016 / T08 + T09 自评审 r6（只读复审）

你是评审者。**只读审查，不要运行测试套件**，不要改任何文件。r5（`codex-r5.md`）给了
`P0=0 P1=3 P2=1`，本轮已按每一条修过；请先逐条确认修复，再独立复查同样的五个面。
按 P0/P1/P2 分级，每条带 `file:line`、判据与修法；没有问题的项写 0；最后给
`P0=… P1=… P2=…`。若全部为 0，请明确写“可以收口”。

## r5 项的修复位置（请逐条核）

| r5 项 | 修复 |
|---|---|
| P1 合法里程碑报告必被判 stale | `review_store.py::_milestone_content_hash` + `registered_content_hash` 的 `milestones` 分支：计划正文 + `milestones.confirmed` 的 `object.rev` / `prd` / `arch` pin 对账；`ReviewInput.test_c4` 增加计划完整绑定成功（`ok=True`）断言 |
| P1 收口后重开被降成“已出图未开工” | `review_model.py::_closure` 返回 `(closed_seq, reopened_seq)`，`stage` 用 `started = closed_seq >= 0`（重开撤销完工、保留开工）；`ReviewAxes.test_c2` 断言“已完工 → 已开工 → 已完工”，并断言把档位写低被拒 |
| P1 ARCH 注册表路径是目录时静默通过 | `review_store.py::_arch_revisions` 只在路径不存在时返回 `[]`，存在但非普通文件抛 `StoreError`；`ReviewAxes.test_c1` 目录负例 |
| P2 畸形 scope 项被静默删除 | `review_checks.py::_scope_view` 校验四个面为字符串数组，坏项 `E_TYPE_MISMATCH: /scope/<field>`；`ReviewInput.test_c3` 的 `[None]` 负例 |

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
- 收据与 `run/gates.log` 的最终 `j` 系列（`01j`…`05j`、`01j`…`03j`、`90j`…`98j`）
  退出码与 sha256；`90j` 的 `Ran NNNN / OK` 与即将写的报告数字是否一致。
