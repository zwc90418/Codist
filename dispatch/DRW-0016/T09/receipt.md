# DRW-0016 / T09 回执：输入绑定、coverage 与 stale

任务：T09（AC-154 / REQ-129）。
依赖：T07（`codist.review`）+ T08 的三轴 / `@2` 模型。
证据目录：`dispatch/DRW-0016/T09/run/`；`gates.log` 每行带 `out=` 与 64 位 sha256
（由 `run/_gate.py` 按落盘字节重算）。

## 1. 逐条命令 → 退出码 → AC case

`01`…`03`、`01f`…`03f`、`01g`…`03g`、`01h`…`03h`、`01i`…`03i`、`01j`…`03j` 是 r1…r6 自评审**之前**的捕获（代码随后按 P0/P1/P2 修过），最终证据以
`01k`…`03k` 为准；多批 `.out` 与日志行都保留，`gates.log` 有 `ANNOTATION` 说明关系。

| # | 命令 | 退出 | 证据 | 对应 case |
|---|---|---|---|---|
| 01k | `py -m unittest tests.review_checks.bind_inputs.probe` | **1（期望）** | `run/01k-bind-probe.out` | AC-154/c1 的**红色收据**：失败在 `probe.py:68 self.fail(RECEIPT)`，文案逐字 `AssertionError: test_c1 期待缺 input 哈希被拒，review_checks#bind_inputs 尚未实现，AC-154/c1` |
| 02k | `py -m unittest tests.test_m6_review.ReviewInput -v` | 0 | `run/02k-review-input.out` | AC-154/c1（缺 input / 缺字节哈希被拒）、c2（评审后改制品/上游判 stale 并拒）、c3（coverage 缺 scope 的一条 AC 被拒）、c4（完整覆盖放行） |
| 03k | `py dispatch/DRW-0016/T09/run/_stale.py` | 0 | `run/03k-stale-repro.out` | AC-154/c2 的哈希对照（见 §2）与 AC-154/c4 的 coverage 对照（见 §3） |

## 2. 评审前后制品哈希（真实 `bind_inputs` 调用）

| 时点 | 文件 | 字节 | sha256 | `bind_inputs` |
|---|---|---|---|---|
| 评审时 | `drawings/DRW-0001.rev1.json` | 479 | `2468eebe6ffe475dfff14ea65fafaf23c2d0086171a6863f9673634d7016f6aa` | `ok=True` / `stale=False` |
| 评审后改字节 | 同一路径 | 488 | `79a3986739a9a731b43ee4763836c79310ec3d190943f798fca68708e6eec613` | `ok=False` / `stale=True` / `code=E_REVIEW_RECORD_STALE` |

`ReviewInput.test_c2` 另外覆盖：上游 PRD 升到 rev2（pin 的 rev/hash 与当前注册版本
不符）、材料文件被改（`input.materials` 的 sha256 对不上）、以及**删 pin**（把
`pins` 清空或删掉 PRD pin）——三种都按 `E_REVIEW_RECORD_STALE` / `E_FIELD_MISSING`
拒，**没有 warning 出口**。`ReviewInput.test_c1` 另证：文件名像快照但没有注册记录的
孤立 `.rev9.json` 不能被绑定。

## 3. coverage 对照（`scope` 逐项核，不拿报告自证）

夹具 root：已注册 PRD-0001 rev1、ARCH-0001 rev1、DRW-0001 rev1，材料
`docs/material.md`；`scope` 四个面全部由报告之外传入 `bind_inputs(root, report, scope)`。

| scope 面 | scope 项 | 报告 coverage | 结果 |
|---|---|---|---|
| anchors | `codist/2026-11-11-m6-review#03` | 同项 | 覆盖 |
| req_refs | `REQ-128`、`REQ-129` | 同两项 | 覆盖 |
| ac_refs | `AC-153`、`AC-154` | 同两项 | 覆盖 |
| tasks | `DRW-0001/T01` | 同项 | 覆盖 |

缺项负例（`ReviewInput.test_c3`）：报告只写 `AC-153`（再加一个 scope 外的 `AC-999`），
`scope` 里的 `AC-154` 未被覆盖 → `E_FIELD_MISSING: /coverage/ac_refs` 拒，并点名
`AC-154`。`scope=None` 时直接拒（`E_FIELD_MISSING: /scope`），不允许用报告里的
`coverage` 自证。

## 4. 实现要点（一处判定，供 T12 三道门复用）

- `src/codist/review_checks.py::bind_inputs(root, report, scope)` 返回固定结构
  `{ok, stale, code, findings, input, coverage}`；`review.py` / `dispatch.py` /
  `prd_registration.py` / `closure.py` 直接 import 同一个函数，CLI 层不再写第二份。
- 绑定的是**字节哈希**：`review_store.read_registered(root, kind, id, rev)` 按
  `prd/<id>.rev<n>.json`、`arch/<id>.rev<n>.md`、`drawings/<id>.rev<n>.json` 读
  **已注册产物**并重算 sha256/bytes_len；**先核该版本有注册记录**（
  `registered_revisions` 严格读三张注册表），孤立快照/工作稿一律拒。
- 上游 pin 的**完整性**：`review_store.registered_upstream_pins` 从已注册内容取完整
  集合——图纸 `prd` + `architecture.arch`、ARCH `prd`、里程碑计划 `prd` + `arch`；
  报告 `pins` 里缺任一条即拒（删 pin 不能绕过 stale）。
- **两种哈希分开**：`input.artifact.sha256` 是已注册制品的**文件字节** sha256；
  `pins[].hash` 是 `prd_hash` / `arch_hash` / `drawing_hash` 这类**内容哈希**，
  由 `review_store.registered_content_hash` 从已注册字节重算并与注册表值交叉核对
  （PRD 快照是带 `machine` 的封套、ARCH 快照是 markdown，两者文件字节与内容哈希
  天然不同）。`ReviewInput.test_c4` 用真实 `ARCH-0001` / `PRD-0001` 产物验证。
- pin 必须对上**当前注册版本**：`review_store.latest_revision` 与
  `registered_revisions` 同一份事实（milestones 用 `object.rev`，不是事件条数）；
  pin.rev 不是最新或内容哈希不符都判 stale。
- 材料清单：每个 label 都必须是仓库相对路径并重新读字节核对；逻辑名（如
  `channel`）不算绑定。rubric 必须等于 `review_schema.RUBRIC`。
- 只读、纯函数式（不写盘、不取墙钟）；拒绝码只用已登记码
  `E_FIELD_MISSING` / `E_FIELD_OUT_OF_RANGE` / `E_REVIEW_RECORD_STALE` / `E_TYPE_MISMATCH`。

### r2 复审的修复（与本任务相关）

| r2 项 | 修复 |
|---|---|
| P1 必需 pin 集合不完整 | `registered_upstream_pins` 覆盖图纸的 `prd` + `architecture.arch`、ARCH 的 `prd`、计划 `prd` + `arch`；`ReviewInput.test_c2` 增加删 ARCH pin 负例；`test_c4` 增加计划 pin 提取断言 |
| P1 pin 内容哈希/文件字节哈希混用 | 新增 `registered_content_hash`（PRD 封套 `machine` 重算、ARCH 机器块 `content_digest`、图纸 json `drawing_hash`），与注册表值交叉核对；`test_c4` 用真实产物验证 |
| P1 ARCH 注册表坏条目静默过滤 | `_arch_revisions` 逐条校验，坏条目抛 `StoreError`（T08 的 `ReviewAxes.test_c1` 有负例） |
| P2 里程碑版本口径 | `_milestone_revisions` 改用 `object.rev`（与 `milestones.next_rev` 同口径） |

### r3 复审的修复（与本任务相关）

| r3 项 | 修复 |
|---|---|
| P1 非法注册版本（bool/0/负数/坏哈希） | `_strict_entries` 统一校验 prd/drawing 条目；`_arch_revisions` 校验 id 形状；`ReviewAxes.test_c1` 的 `revision=0` 负例 |
| P1 源 pin 缺失/损坏被当“无上游” | `_pin_or_error` / `_drawing_arch_pin`：`prd` 必填、`architecture.arch` 可选但坏形状拒、计划 @2 必须带 `arch`；`ReviewInput.test_c1` 的缺 prd pin 负例 |
| P1 drawing pin 由文件自证 | `registered_content_hash` 的 drawing 分支核对账本 `json_hash`（字节）与 `drawing_hash`（内容）；`ReviewInput.test_c1` 的 tamper 负例 |
| 复审发现：注册投影不完整 | 真实 `arch/REGISTRY.json` 只到 rev4、账本到 rev17：`registered_revisions` = 账本注册事实 ∪ 投影，`registered_content_hash` 以账本事件为准并与投影交叉核对；`ReviewInput.test_c4` 用真实 ARCH rev17 / PRD rev31 / DRW-0016 rev4 验证 |

### r4 复审的修复（与本任务相关）

| r4 项 | 修复 |
|---|---|
| P1 被评制品可由当前文件自证 | `bind_inputs` 在 `_check_artifact` 之后调用 `_check_artifact_content`，用 `registered_content_hash` 把当前文件钉回注册内容；`ReviewInput.test_c2` 增加“改快照 + 重绑字节哈希 + 删 ARCH pin → stale”负例 |
| P1 里程碑账本非法 revision | `_milestone_revisions` 对非法 `object.rev` 抛 `StoreError`（T08 的 `ReviewAxes.test_c4` 有负例） |
| P2 收据 `cmd=` 与实际执行不一致 | `_gate.py` 按实际 argv 记录；`03k` 不再出现 `py py` |

### r5 复审的修复（与本任务相关）

| r5 项 | 修复 |
|---|---|
| P1 合法里程碑报告必被判 stale | `registered_content_hash("milestones")` 用计划正文 + `milestones.confirmed` 的 `object.rev` / `prd` / `arch` pin 对账；`ReviewInput.test_c4` 增加计划完整绑定成功断言（`ok=True`） |
| P1 收口后重开被降成“已出图未开工” | `review_model._closure` + `started = closed_seq >= 0`（T08 的 `ReviewAxes.test_c2` 覆盖） |
| P1 ARCH 注册表路径是目录时静默通过 | `_arch_revisions` 只在路径不存在时返回 `[]`，否则 `StoreError`（T08 的 `ReviewAxes.test_c1` 有负例） |
| P2 畸形 scope 项被静默删除 | `_scope_view` 校验四个面为字符串数组，坏项 `E_TYPE_MISMATCH: /scope/<field>`；`ReviewInput.test_c3` 的 `[None]` 负例 |

### r6 复审的修复（与本任务相关）

| r6 项 | 修复 |
|---|---|
| P1 里程碑正文可“修改 + 重绑哈希”自证 | `_milestone_content_hash` 用确认事件的 `milestone_count` / `requirement_count` 对账计划正文长度；`ReviewInput.test_c4` 增加“保持 pin、改正文、重绑字节 → stale”的配对断言（夹具计数与正文对齐） |
| P2 scope 字段显式 `null` | `_scope_view` 对显式 null 返回 `E_TYPE_MISMATCH: /scope/<field>`；`ReviewInput.test_c3` 四个面各一个 null 负例 |

**边界（如实记录）**：计划没有账本级正文摘要，正文只能核到“pin + 计数”；更强的
plan digest 需要 T10+ 的账本 schema 变更（`ledger_shapes` 不在本轮写入面）。

## 5. 已知边界

- `review_store` 的 ARCH 已注册字节是 `arch/<id>.rev<n>.md` 快照（仓库里的实际产物；
  任务书写的 `arch/ARCH-0001.rev17.json` 不存在），`.json` 只作兼容候选；
  `kind=milestones` 的计划是单文件 `docs/plan.milestones.json`（id=`PLAN`）。
- pin 一律要求最新已注册 revision：历史 pin 不参与放行（评审输入必须绑当前上游），
  这与“历史图纸钉旧 PRD 原样有效”是两条不同的门。
- 真实 `arch/REGISTRY.json` 只到 rev4、账本到 rev17：“已注册”以账本为准、投影只作
  交叉核对；投影坏掉直接拒。
- `bind_inputs` 只判输入/覆盖/stale，不重算 rubric 质量；质量结论归后续评审任务。

## 6. 自评审

见 `dispatch/DRW-0016/T08-T09/codex-r1.md` / `codex-r2.md` / `codex-r3.md` /
`codex-r4.md` / `codex-r5.md` / `codex-r6.md` / `codex-r7.md` 与两份 `report.md`
的“评审计数”段。

r7 的最终计数是 **P0=0 / P1=1 / P2=0**：唯一 P1 是里程碑计划正文的不可变摘要，
需要账本 schema 变更（`propose.md`），不在本任务写入面；PRD / ARCH / 图纸的输入
绑定（字节哈希 + 内容哈希 + 账本事件）已闭合并有用例。
