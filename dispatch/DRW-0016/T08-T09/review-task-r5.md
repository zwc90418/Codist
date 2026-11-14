# DRW-0016 / T08 + T09 自评审 r5（只读复审）

你是评审者。**只读审查，不要运行测试套件**，不要改任何文件。r4（`codex-r4.md`）给了
`P0=0 P1=3 P2=1`，本轮已按每一条修过；请先逐条确认修复，再独立复查同样的五个面。
按 P0/P1/P2 分级，每条带 `file:line`、判据与修法；没有问题的项写 0；最后给
`P0=… P1=… P2=…`。若全部为 0，请明确写“可以收口”。

## r4 项的修复位置（请逐条核）

| r4 项 | 修复 |
|---|---|
| P1 被评制品用当前文件自证（改快照 + 重绑字节哈希 + 删 ARCH pin 可绕过） | `review_checks.py::_check_artifact_content` 在取必需 pin 之前先 `registered_content_hash` 把当前文件钉回注册内容；`ReviewInput.test_c2` 末尾的“改快照 + 重绑字节哈希 + 删 ARCH pin → stale”负例 |
| P1 里程碑账本非法 revision 被静默过滤 | `review_store.py::_milestone_revisions` 对缺 object / 非法 `object.rev` 抛 `StoreError`；`ReviewAxes.test_c4` 的 `object.rev=0` 负例 |
| P1 收口后重开仍判“已完工” | `review_model.py::_completed` 折叠 `closed_seq`/`reopened_seq`（最后一次归属得上的收口晚于重开才算已完工）；`ReviewAxes.test_c2` 的“收口 → 重开 → 再收口”断言 |
| P2 收据 `cmd=` 与实际执行不一致 | 三个 `run/_gate.py` 的非 module 分支按实际 argv 记录；`05i`/`03i` 的 `cmd=` 不再出现 `py py`；旧行与旧 `.out` 保留，`gates.log` 有 `ANNOTATION` |

## 必答的五个问题

1. **三轴是否真从注册事实/账本算？** 有没有入口让报告“自证”？没有上一版声明 delta
   是否必拒；`stage` 六档能否从既有事件推出（含“没有 task.* 但已收口”与“收口后重开”）；
   注册表/账本读不了、坏条目、非法 revision（含里程碑 `object.rev`）是否 fail-closed；
   投影落后账本时是否以账本为准。
2. **`@2` 的上限/排序/逐字节复现是否有真断言？`@1` 是否真被排除在放行之外？**
3. **`bind_inputs` 是否把 stale 降级成 warning、或只绑路径不绑字节？** 被评制品本身的
   内容是否也从注册事实复核（不是只看报告里的字节哈希）；完整 pin 集合是否从已注册
   内容取；删 pin / 逻辑名材料 / 错 rubric / 孤立快照 / 坏 pin / 改快照后重绑是否都拒；
   coverage 是否对传入 `scope` 逐项核；缺 `scope` 是否 fail-closed。
4. **两条探针是否“先真实调用再无条件 fail”且消息逐字一致？**
5. **有没有改 `ReviewEntry` 或其它既有测试？** T02 的 `_report_channel` 是否仍解析
   第一段 ```json 围栏；有没有放宽/删测试/加 skip。

## 额外检查

- 新拒绝码 / 新 `codist.review` 子命令：应为 0。
- 判定路径 `datetime.now()` / 墙钟：应为 0；`at=unspecified` 是否被当放行时点。
- `run` 写报告是否仍走 `review_schema.validate_report`。
- 新用例是否真断言退出码/码/副作用；夹具是否 `tempfile` + `addCleanup`。
- 收据与 `run/gates.log` 的最终 `i` 系列（`01i`…`05i`、`01i`…`03i`、`90i`…`98i`）
  退出码与 sha256；`90i` 的 `Ran NNNN / OK` 与报告数字是否一致（`report.md` 尚未写，
  按“评审产物落盘后才写报告”的流程不算缺陷）。
