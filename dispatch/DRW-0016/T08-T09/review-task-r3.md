# DRW-0016 / T08 + T09 自评审 r3（只读复审）

你是评审者。**只读审查，不要运行测试套件**，不要改任何文件。r2（`codex-r2.md`）给了
`P0=0 P1=4 P2=2`，本轮已按每一条修过；请先逐条确认修复，再独立复查同样的五个面。
按 P0/P1/P2 分级，每条带 `file:line`、判据与修法；没有问题的项写 0；最后给
`P0=… P1=… P2=…`。若全部为 0，请给出“可以收口”的结论。

## r2 项的修复位置（请逐条核）

| r2 项 | 修复 |
|---|---|
| P1 ARCH 注册表坏条目被静默过滤 | `review_store.py::_arch_revisions` 逐条校验 `arch_id`/`revision`/`arch_hash`，坏条目抛 `StoreError`；`tests/test_m6_review.py::ReviewAxes.test_c1` 的 `revision` 类型坏负例 |
| P1 无 `task.*` 事件屏蔽已有收口 | `review_model.py::stage` 先判 `_completed`，再看 task 事件；`ReviewAxes.test_c2` 的“无 task 事件但 M1 已收口 → 已完工” |
| P1 必需 pin 集合不完整 | `review_store.py::registered_upstream_pins`：图纸 `prd` + `architecture.arch`、ARCH `prd`、计划 `prd` + `arch`；`ReviewInput.test_c2` 删 ARCH pin 负例、`test_c4` 计划 pin 断言 |
| P1 pin 内容哈希/文件字节哈希混用 | `review_store.py::registered_content_hash`（PRD 封套 `machine` 重算 / ARCH 机器块 `content_digest` / 图纸 json `drawing_hash`），与注册表值交叉核对；`ReviewInput.test_c4` 用真实 `ARCH-0001`/`PRD-0001` 产物验证 |
| P2 里程碑三套版本 | `review_store.py::_milestone_revisions` 改用 `milestones.confirmed.object.rev`；`latest_revision`/`previous_revisions`/`target_revision` 同一份事实；`ReviewAxes.test_c4` 断言 `[1,2]`/latest=2/previous=[1]/mode=delta |
| P2 排序键不完整 | `review_schema.py::_finding_key`/`_exit_key`/pins 排序以整条 canonical 兜底，`exits` 用类型标签区分 `"{}"` 与 `{}`；`ReviewReport.test_c3` 的反序同字节断言 |

## 必答的五个问题

1. **三轴是否真从注册事实/账本算？** 有没有入口让报告“自证”？没有上一版声明 delta
   是否必拒；`stage` 六档能否从既有事件推出（含“没有 task.* 但已收口”）；注册表/
   账本读不了或坏条目是否 fail-closed。
2. **`@2` 的上限/排序/逐字节复现是否有真断言？`@1` 是否真被排除在放行之外？**
   三个上限是否只在一处；超限是否拒而不是删条目/截断；序列化在“核心字段相同、
   extra 不同”和 `exits` 类型不同时是否仍稳定；`@1` 在读入/放行两个入口的行为。
3. **`bind_inputs` 是否把 stale 降级成 warning、或只绑路径不绑字节？** 制品字节
   sha256 与 pin 内容哈希是否分别正确；完整 pin 集合是否从已注册内容取；删 pin /
   逻辑名材料 / 错 rubric / 孤立快照是否都拒；coverage 是否对传入 `scope` 逐项核；
   缺 `scope` 是否 fail-closed。
4. **两条探针是否“先真实调用再无条件 fail”且消息逐字一致？**
5. **有没有改 `ReviewEntry` 或其它既有测试？** T02 的 `_report_channel` 是否仍解析
   第一段 ```json 围栏；有没有放宽/删测试/加 skip。

## 额外检查

- 新拒绝码 / 新 `codist.review` 子命令：应为 0。
- 判定路径 `datetime.now()` / 墙钟：应为 0；`at=unspecified` 是否被当放行时点。
- `run` 写报告是否仍走 `review_schema.validate_report`。
- 新用例是否真断言退出码/码/副作用；夹具是否 `tempfile` + `addCleanup`。
- 收据与 `run/gates.log` 的最终 `g` 系列（`01g`…`05g`、`01g`…`03g`、`90g`…`98g`）
  退出码与 sha256；`90g` 的 `Ran NNNN / OK` 与报告数字是否一致。
