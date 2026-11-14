# DRW-0016 / T08 + T09 自评审 r4（只读复审）

你是评审者。**只读审查，不要运行测试套件**，不要改任何文件。r3（`codex-r3.md`）给了
`P0=0 P1=3 P2=1`，本轮已按每一条修过；请先逐条确认修复，再独立复查同样的五个面。
按 P0/P1/P2 分级，每条带 `file:line`、判据与修法；没有问题的项写 0；最后给
`P0=… P1=… P2=…`。若全部为 0，请明确写“可以收口”。

## r3 项的修复位置（请逐条核）

| r3 项 | 修复 |
|---|---|
| P1 非法注册版本（bool/0/负数/坏哈希）仍算上一版 | `review_store.py::_strict_entries` 统一校验 prd/drawing 条目（id 形状、正整数 revision 非 bool、64 位哈希）；`_arch_revisions` 校验 `arch_id`；`ReviewAxes.test_c1` 的 `revision=0` 负例 |
| P1 源 pin 缺失/损坏被当成“无上游” | `review_store.py::_pin_or_error` / `_drawing_arch_pin`：`prd` 必填、坏形状拒；`architecture.arch` 可选但坏形状拒（真实形状 `{arch_id,revision,hash}`）；计划 @2 必须带 `arch`；`ReviewInput.test_c1` 的缺 prd pin 负例 |
| P1 drawing pin 由文件自证 | `review_store.py::_verify_content` 的 drawing 分支核对账本 `drawing.validated.json_hash`（快照字节 sha256）与 `drawing_hash`（内容）；`ReviewInput.test_c1` 的“改内容保留 drawing_hash → 拒”负例 |
| 复审发现：注册投影不完整 | 真实 `arch/REGISTRY.json` 只到 rev4、账本到 rev17：`registered_revisions` = 账本注册事实 ∪ 投影；`registered_content_hash` 以账本事件为准并与投影交叉核对；`ReviewInput.test_c4` 用真实 ARCH rev17 / PRD rev31 / DRW-0016 rev4 验证 |
| P2 最终全量证据 | `90h`（最终代码上的 `discover`）与 `91h`…`98h`（`gates.log` 与 `.out` 已在 r4 开始前落盘） |

## 必答的五个问题

1. **三轴是否真从注册事实/账本算？** 有没有入口让报告“自证”？没有上一版声明 delta
   是否必拒；`stage` 六档能否从既有事件推出（含“没有 task.* 但已收口”）；注册表/
   账本读不了、坏条目、非法 revision 是否 fail-closed；投影落后账本时是否以账本为准。
2. **`@2` 的上限/排序/逐字节复现是否有真断言？`@1` 是否真被排除在放行之外？**
   三个上限是否只在一处；超限是否拒而不是删条目/截断；序列化在“核心字段相同、
   extra 不同”和 `exits` 类型不同时是否仍稳定；`@1` 在读入/放行两个入口的行为。
3. **`bind_inputs` 是否把 stale 降级成 warning、或只绑路径不绑字节？** 制品字节
   sha256 与 pin 内容哈希是否分别正确；完整 pin 集合是否从已注册内容取（含
   `architecture.arch` 的真实形状）；删 pin / 逻辑名材料 / 错 rubric / 孤立快照 /
   坏 pin 是否都拒；coverage 是否对传入 `scope` 逐项核；缺 `scope` 是否 fail-closed。
4. **两条探针是否“先真实调用再无条件 fail”且消息逐字一致？**
5. **有没有改 `ReviewEntry` 或其它既有测试？** T02 的 `_report_channel` 是否仍解析
   第一段 ```json 围栏；有没有放宽/删测试/加 skip。

## 额外检查

- 新拒绝码 / 新 `codist.review` 子命令：应为 0。
- 判定路径 `datetime.now()` / 墙钟：应为 0；`at=unspecified` 是否被当放行时点。
- `run` 写报告是否仍走 `review_schema.validate_report`。
- 新用例是否真断言退出码/码/副作用；夹具是否 `tempfile` + `addCleanup`。
- 收据与 `run/gates.log` 的最终 `h` 系列（`01h`…`05h`、`01h`…`03h`、`90h`…`98h`）
  退出码与 sha256；`90h` 的 `Ran NNNN / OK` 与报告数字是否一致。
