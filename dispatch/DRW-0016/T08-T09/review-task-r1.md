# DRW-0016 / T08 + T09 自评审 r1（只读审查）

你是评审者。**只读审查，不要运行测试套件**（会挂死），也不要改任何文件。请按 P0/P1/P2
分级给出问题；每条带 `file:line`、判据与可执行的修法。没有问题的项明确写“0”。最后给
一行计数 `P0=… P1=… P2=…`。

## 背景与验收面

- 图纸：`drawings/DRW-0016.md` rev4 的 T08/T09 段（`deliverables[].shape`、`steps`、
  `done_when.fail`、`must_not`）。
- 需求：`prd/PRD-0001.md` 的 REQ-128/AC-153、REQ-129/AC-154、REQ-130/AC-155。
  本轮**不得**新增 `codist.review` 子命令，不得新造拒绝码；时间只从参数/夹具进。
- 本轮改动（只看这些）：
  - `src/codist/review_model.py`（新）
  - `src/codist/review_store.py`（新）
  - `src/codist/review_checks.py`（新）
  - `src/codist/review_schema.py`（升 `codist/review@2`）
  - `src/codist/review.py`（只改“写报告/校验”接线）
  - `tests/test_m6_review.py`（新增 ReviewAxes / ReviewReport / ReviewInput；**既有
    ReviewEntry 未改**）
  - `tests/review_model/`、`tests/review_checks/`（两条永久红探针）
  - `dispatch/DRW-0016/T08/`、`T09/`、`T08-T09/`（收据与证据）

## 必答的五个问题

1. **三轴是否真从注册事实/账本算？** 有没有入口让报告“自证” `mode`/`stage`？检查
   `review_model.axes` 的签名与读盘面（`prd_registry` / `arch_snapshot.load_registry` /
   `drawing_registry` / `milestones.confirmed` / `ledger_store`），确认：
   没有上一版时声明 `delta` 是否必拒；`stage` 的六档是否都能从既有事件推出；注册表/
   账本读不了时是否 fail-closed（不回落默认 baseline）。
2. **`@2` 的上限/排序/逐字节复现是否有真断言？`@1` 是否真被排除在放行之外？** 检查
   `review_schema.validate_report` / `normalize_report` / `serialize_report` /
   `is_release_bearing` / `check_release_basis`：64 KB、40 条、600 字是否**只在一处**
   定义；超限是否拒而不是删条目/截断；同一输入快照的序列化是否真的稳定；`@1` 在
   `parse_report` 可读但在放行判定中是否恒拒。
3. **`bind_inputs` 是否把 stale 降级成 warning、或只绑路径不绑字节？** 检查
   `review_checks.bind_inputs` 与 `review_store.read_registered`：制品/上游 pin/材料
   清单是否都比 **sha256**；读不到已注册产物是否拒（不退回工作稿）；stale 的
   `severity` 是否恒 `block`、结论是否作废；coverage 是否对传入的 `scope` 逐项核，
   而不是信报告自己的 `coverage`；缺 `scope` 是否 fail-closed。
4. **两条探针是否“先真实调用再无条件 fail”且消息逐字一致？** 检查
   `tests/review_model/axes/probe.py` 与 `tests/review_checks/bind_inputs/probe.py`：
   是否先调用真实入口（含异常路径）、是否**无条件** `self.fail`，失败文案是否逐字为
   图纸 `expect` 原文（“三个轴”那条与“缺 input 哈希”那条）。
5. **有没有改 `ReviewEntry` 或其它既有测试？** 对照 `tests/test_m6_review.py` 的
   `ReviewEntry` 四个 case 与 `tests/test_review_channel.py`：报告正文改动后，T02 的
   `_report_channel` 仍能从**第一段** ```json 围栏解析通道 JSON 吗？有没有放宽既有
   断言、删测试、加 skip？

## 额外检查（有则报，没有写 0）

- 是否新造了拒绝码（只在 `code_registry.KNOWN_REJECT_CODES` 与
  `review_schema.CODES` 的并集里取证）；是否新增了 `codist.review` 子命令。
- 判定路径是否出现 `datetime.now()` / 墙钟；`at` 的 `unspecified` 是否被当成放行时点。
- `run` 写报告是否真的走 `review_schema.validate_report`（上限常量没有第二份）。
- `tests/test_m6_review.py` 的新用例是否真断言退出码/码/副作用（不是空断言、不是
  `assertTrue(True)`）；夹具是否用 `tempfile` 且跑完即删。
- 收据（`T08/receipt.md`、`T09/receipt.md`）的数字是否与 `run/gates.log` 的
  `sha256`/退出码对得上。

## 输出格式

```
P0=… P1=… P2=…
## P0
- file:line — 问题 — 判据 — 修法
## P1
…
## P2
…
## 逐项结论
1. …（能/不能，证据 file:line）
…
```
