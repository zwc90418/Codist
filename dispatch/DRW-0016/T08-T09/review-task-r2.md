# DRW-0016 / T08 + T09 自评审 r2（只读复审）

你是评审者。**只读审查，不要运行测试套件**，不要改任何文件。r1（`codex-r1.md`）给了
`P0=0 P1=6 P2=3`，本轮已按每一条修过；请先逐条确认修复是否成立，再独立复查同样的
五个面。按 P0/P1/P2 分级，每条带 `file:line`、判据与修法；没有问题的项写 0；最后给
`P0=… P1=… P2=…`。

## r1 项的修复位置（请逐条核）

| r1 项 | 修复后的代码/证据 |
|---|---|
| P1 ARCH 注册表不可读误算 baseline | `review_store.py::registered_revisions` / `_arch_revisions`（严格解析同一 schema，坏掉抛 `StoreError`）；`review_model.py::_registered_revisions` 转 `AxisError`；`tests/test_m6_review.py::ReviewAxes.test_c1` 末尾的坏注册表负例 |
| P1 无归属任务/收口事件当成被评图纸进度 | `review_model.py::stage` 的 `strict_scope` 分支 + `_completed(..., strict_scope)`；`ReviewAxes.test_c2` 的无 `drawing_id` 任务事件与 `M9` 收口负例 |
| P1 文件名像快照就算已注册 | `review_store.py::read_registered` 先核 `registered_revisions`；`ReviewInput.test_c1` 的孤立 `.rev9.json` 负例 |
| P1 删 pin 绕过上游 stale | `review_checks.py::_artifact_upstream_pin` / `_required_pin_missing`（从已注册字节取权威 pin）；`ReviewInput.test_c2` 的清空 pins / 删 PRD pin 负例 |
| P1 材料/rubric 只信声明 | `review_checks.py::_check_materials`（label 必须是可复核路径）与 `bind_inputs` 的 rubric 版本核对；`ReviewInput.test_c1` 的逻辑名材料、错 rubric 负例 |
| P1 `is_release_bearing` 两套条件 | `review_schema.py::is_release_bearing` 改成 `not check_release_basis(report)` |
| P2 里程碑版本口径 | `review_store.py::_milestone_revisions` / `latest_revision` / `review_model.py::previous_revisions,target_revision` 统一取 `milestones.confirmed` 条数 |
| P2 64 KB 含换行边界 | `review_schema.py::validate_report` 用 `len(canonical)+1 > MAX_REPORT_BYTES` |
| P2 `test_review_channel` 缺证据 | `dispatch/DRW-0016/T08-T09/run/98f-review-channel.out`（退出 0） |

## 必答的五个问题（与 r1 相同）

1. **三轴是否真从注册事实/账本算？** 有没有入口让报告“自证” `mode`/`stage`？没有上一版
   时声明 `delta` 是否必拒；`stage` 六档能否从既有事件推出；注册表/账本读不了时是否
   fail-closed。特别注意：`stage` 在**真实账本没有 `task.*` 事件**时会给
   `已出图未开工`（见 `T08/receipt.md` §4），这是数据缺口还是判定漏洞？
2. **`@2` 的上限/排序/逐字节复现是否有真断言？`@1` 是否真被排除在放行之外？** 三个上限
   是否只在一处定义；超限是否拒而不是删条目/截断；序列化是否稳定；`@1` 在读入/放行
   两个入口的行为。
3. **`bind_inputs` 是否把 stale 降级成 warning、或只绑路径不绑字节？** 制品/pin/材料是否
   都比 sha256；读不到已注册产物是否拒；stale 的 `severity` 是否恒 `block`；coverage 是否
   对传入 `scope` 逐项核；缺 `scope` 是否 fail-closed；**删 pin / 逻辑名材料 / 错 rubric /
   孤立快照**四个绕过口是否都堵上。
4. **两条探针是否“先真实调用再无条件 fail”且消息逐字一致？** 见
   `tests/review_model/axes/probe.py`、`tests/review_checks/bind_inputs/probe.py`。
5. **有没有改 `ReviewEntry` 或其它既有测试？** 报告正文改动后 T02 的 `_report_channel`
   是否仍解析第一段 ```json 围栏；有没有放宽/删测试/加 skip。

## 额外检查

- 新拒绝码 / 新 `codist.review` 子命令：应为 0。
- 判定路径 `datetime.now()` / 墙钟：应为 0；`at=unspecified` 是否被当放行时点。
- `run` 写报告是否仍走 `review_schema.validate_report`。
- 新用例是否真断言退出码/码/副作用；夹具是否 `tempfile` + `addCleanup`。
- 收据数字与 `run/gates.log` 的 `sha256`/退出码是否对得上（最终以 `f` 系列为准）。
