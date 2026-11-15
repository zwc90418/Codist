# 自评审题目 r2：r1 的 P1/P2 修复复审（FIX-REGISTER-PINS）

你是独立评审者。**只读、不跑测试套件**（工作树仍处于验收前状态：ARCH rev18 未注册、
`reviews/P2-DEBT.json` 有 4 条未清 P2、`docs/PROGRESS.md` 落后于 PRD rev32）。
不要 Git、不要改文件。请先读 `dispatch/FIX-REGISTER-PINS/codex-r1.md`（r1 结论），
再逐条核对下面的修复，并**另外**找新的 P0/P1/P2。输出格式同 r1：每条给
`file:line`、evidence、fix；最后给 `pass` / `pass-with-notes` / `fail` 与计数。

## r1 的 2 条 P1（必须修）

### P1-1 图纸门绑定实际提交的字节（r1：`drawing_arch_pin.py` 未传 path/snapshot）

r1 场景：评审文件 A（`drawings/<id>.md`），从另一个路径 B 提交内容不同的机器块，
门只核 A 的字节却注册 B。

**修复**（`src/codist/drawing_arch_pin.py`）：
- `_review_findings` 把注册路径 `drawings/<id>.md` 与**零参** `snapshot` 函数传给共享门；
- `_reviewed_drawing_bytes()` 只在 `@2` 路径执行：一次 `read_bytes()` → decode →
  `drawing_parse.parse_document` → 要求 `(drawing_id, revision)` 与本次提交一致 →
  要求 `drawing_hash(document) == drawing_hash(block)`；任何不一致抛
  `review_record_gate.GateInputsUnreadable`，转成 `E_FIELD_MISSING` /
  `E_REVIEW_RECORD_STALE`（`/artifact/path`）；
- 共享门把 `snapshot` 也纳入零参求值（与 `pins`/`scope` 同一机制），**legacy 路径
  不求值、不读盘**；
- 新增 `tests/test_review_record_gate.py::test_t8b_submitted_block_must_match_the_reviewed_file`：
  评审 A、提交被改过任务的 B → `E_REVIEW_RECORD_STALE`。

**请判**：这个绑定是否足以关掉 r1 的绕过面？只覆盖“内容不同”的 B；若 B 与 A 的
`drawing_hash` 相同，注册内容是否等价（非机器块正文不进注册产物）？还有没有
“门核 A、提交 B”仍能注册不同内容的路径？`drawing.check_file` 未改（硬规矩 1
不允许写 `drawing.py` / `drawing_checks.py`），这是否足以接受？

### P1-2 ARCH 差集的上一版必须钉回注册内容（r1：只 parse 未核 hash）

**修复**（`src/codist/arch_register.py::_review_scope`）：
- 先 `review_store.registered_content_hash(root, "arch", arch_id, previous)` 复核
  上一版的内容哈希（账本/投影 + 快照字节交叉核对，篡改即 `StoreError`）；
- 再用同一次读入的 `raw` 解析，并要求 `arch_schema.content_digest(previous_block)`
  等于刚复核的注册 hash；不符 → `GateInputsUnreadable`（`/artifact/scope`）；
- 新增 `test_t1c_tampered_previous_snapshot_is_refused`：只改上一版 `title`
  （`req_refs` 不变，旧实现会放过），断言拒绝、无事件、无 rev2 快照。

**请判**：是否还有别的“上一版事实”路径（`registered_revisions` 的投影、快照读取、
`content_digest` 口径）能缩小差集？TOCTOU 是否可接受？

## r1 的 2 条 P2（应修）

### P2-1 CRLF 归一化误报 stale

**修复**：
- `arch_register.load` / `check_file` / `register_file` 改一次 `read_bytes()` + decode，
  原始 bytes 直接作 `snapshot`（`write_snapshot` 收到的 text 保留 CRLF）；
- `milestones.main` 同样 `read_bytes()` + decode，`raw` 传 `_review_gate`；
- 新增 `test_t1b_crlf_source_bytes_are_the_reviewed_bytes`：把 ARCH 文件改成 CRLF，
  报告绑定磁盘字节 → 注册成功。

**请判**：PRD（`read_source` 已是 read_bytes + decode）与图纸（`_reviewed_drawing_bytes`
直接用 raw）是否还有同类归一化？`arch_snapshot.write_snapshot` 的字节口径是否一致？

### P2-2 显式必需 pin 的类型校验

**修复**（`src/codist/review_checks.py`）：
- 新增 `_explicit_pin_problem()`：kind 闭集、id 非空、rev 非 bool 且 ≥1、hash 64 位
  小写十六进制；任一坏形状 → `E_TYPE_MISMATCH /input/pins`，不进集合查找；
- 新增 `test_t4b_explicit_required_pin_shape_is_validated`：`rev=True`、
  `hash=[]`、缺键三种坏 pin 都结构化拒绝且不抛 `TypeError`。

**请判**：`_required_pin_missing` 自己是否还有不可哈希/布尔相等漏洞？注册路径
（`registered_upstream_pins`）的 pin 是否也需要同一形状校验，还是它已由
`review_store._content_pin` 保证？

## 本轮改动清单（相对 r1）

- `src/codist/drawing_arch_pin.py`：P1-1；`_review_scope` 对非 dict `traces` 容错。
- `src/codist/arch_register.py`：P1-2 + P2-1（read_bytes）。
- `src/codist/milestones.py`：P2-1（read_bytes）；打印 findings 容忍无 `fix`。
- `src/codist/review_checks.py`：P2-2。
- `src/codist/review_record_gate.py`：`snapshot` 支持零参函数（只为 P1-1）。
- `tests/test_review_record_gate.py`：t1b/t1c/t4b/t8b（16 条）。

## 仍请复核的总合同（同 r1）

1. 单一判定：`@2` 只经 `review_checks.gates`，无第二张 P0–P3/stale/coverage 表。
2. 死锁：新版本未注册时必需 pin 全部来自本次机器块，无回落。
3. legacy：占位/`@1` 仍走 `require_record`；`@2` 才求值的函数（含 `snapshot`）不得
   在 legacy 路径读盘。
4. fail-closed：快照/路径/上一版/坏 pin/空 scope 都拒。
5. 放行：`pass-with-notes` 债务、P2 owner/due、显式 pin 删除不得被绕过。
6. PRD 行为不变（t1–t7 断言不改）；里程碑未注册 rev 跳过计划绑定的取舍。
7. 范围：没有改 `arch/ARCH-0001.md`、`reviews/ARCH-0001.rev18.review.json`、
   `docs/MILESTONES.draft.md`、`drawings/`、账本、注册表；没有 Git。

## 输出格式

```
P0（阻断）| P1（必须修）| P2（应修）| P3（可选）
- file:line — 问题一句话
  evidence: 具体代码/行为/反例
  fix: 可执行下一步
```

最后给一句总判：`pass` / `pass-with-notes` / `fail`，以及 P0/P1/P2 计数。
