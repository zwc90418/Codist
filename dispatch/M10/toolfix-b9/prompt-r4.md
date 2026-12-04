# toolfix-b9 · r4：把图纸与里程碑两条生产写路径也迁进事务（b9 收尾轮）

r3/r3b 已把「注册许可」立起来（`registration_transaction` + `ledger_store` 纵深防御），ARCH 与 PRD 已迁完，
测试夹具也迁完（`fixture_append`）。**当前中间态**：`drawing.validated` 与 `milestones.confirmed` 的真实生产写
会被账本拒绝（`E_CAPABILITY /registration`），图纸/里程碑只剩只读能用。本轮把它们迁完，b9 收口。

设计依据：`dispatch/M10/toolfix-b9/investigation-r4.md` §1 入口普查表的「图纸」「里程碑」「督导代签」各行，
以及 §4.2（apply 候选身份）、§4.3（代签授权）、§5 反例矩阵里 drawing/milestones 的行。

## 要做的五块

### 1. 图纸写路径全部迁进事务
`drawing.py`：`register`（含 `check_file(register=True)` 默认分支——**它的默认值就是写路径**，不许靠调用方自觉）、
`amend_file` 的 `repair`/`scope`/`align` 三种、`_commit`、`_amend_commit`；
`drawing_rituals.amend_apply`。
要求：锁内取一次 `moment`，候选路径与字节从**本次读取**传给 `tx.verify_receipt`，`tx.append` 时才写事件；
幂等重放沿用原事件 `at`；归档与正本替换用**最终核过的那份字节**。

### 2. `amend --apply` 的误拒（调查 §4.2、外审 P1-1）
现状：`drawing_arch_pin.py:580` 固定读 `drawings/<id>.md` 正本，于是用 rev1 正本去核 rev2 的收据 → 必然版本不符。
要求：把**候选路径与字节**传到收据门（`review_checks.py:1184` 还会按 path 复读，所以只改 snapshot 不够）；
预检与锁内最终检查用各自那次读取的同一实际候选；归档/替换用最终核过的字节。
**正例必须有**：生效后持有效收据的 `amend --apply --reason repair` 成功（先造收据再 apply）。

### 3. `milestones confirm` 与督导计划代签
`milestones.py`：判门与追加用同一锁内 `moment`（现在 `--now` 只用于选 legacy 证据，append 另取墙钟 → 可跨切点）。
`supervisor.py:158` 的代签要传**预期 PLAN rev + 原 grant 引用**，不能只传 tick；
`supervisor_queue.py` 侧按锁内事件复核 grant（ARCH 已有 `:147` 的先例，照做）。
反例：`--now` 取切点前、锁内时点在切点后 → 拒。

### 4. B20：最终许可必须独立核收据，不采信裁决降级
图纸的通用裁决（`finding.adjudicated` / `gate_adjudication.py:240、:256`）能把「缺文档收据」的阻断降成 `adjudicated`。
要求：`tx.verify_receipt` 这一层**独立**判定——裁决结果可以消掉“普通 finding”，但**不能**替代收据核验；
缺收据时无论裁决如何都必须 stale（`E_REVIEW_RECORD_STALE /input/doc_receipt`）。
反例：造一条同码同 hash 的有效裁决 + 缺收据 → 仍然拒。

### 5. 归档字节（Windows）
`drawing.py:415`、`drawing_archive.py:12` 归档的是“拿到的字节”。签稿路径 r3 已改按字节拼；
本轮确认 `amend`/`register` 的归档与正本都不经过文本模式，`\r\n` 不被二次翻译。

## 反例（本轮必须覆盖，含调查 §5 对应行）

| # | 反例 | 期望 |
|---|---|---|
| G1 | 图纸 `register` 生效后缺收据 | `E_REVIEW_RECORD_STALE /input/doc_receipt`，无 `drawing.validated`、无 JSON |
| G2 | 同上但生效前 | 成功（合法兼容路径），留可复核标记 |
| G3 | 普通 `amend --reason repair`：`--now` 切点前、锁内切点后 | 拒，且候选 rev2 JSON 不落盘 |
| G4 | `amend --reason scope` / `--reason align` 同 G3 | 拒，`scope_change`/reason 映射不得成为绕过口 |
| G5 | `amend --apply --reason repair` 生效后 + **有效收据** | **成功**（正例，防误杀）；对照：缺收据 → 拒 |
| G6 | `amend --apply` 候选路径在别处、机器块相同但 Markdown 正文不同 | 拒（受评路径/身份不一致） |
| G7 | `milestones confirm`：`--now` 切点前、锁内切点后 | 拒 |
| G8 | 计划代签只给 tick、不给预期 rev/grant | 拒（授权不成立） |
| G9 | B20：有效裁决降级 + 缺收据 | 仍 stale（裁决不能替代收据） |
| G10 | 裸 `ledger.append("drawing.validated"/"milestones.confirmed")` | `E_CAPABILITY /registration` |
| G11 | Windows：图纸注册后归档字节 | 无 `\r\r\n`，块外行尾原样 |

变异：≥5 条，其中 ≥3 条打在新迁路径的门判据上；每条 `expected_red=True`。

## 预算（硬）

`drawing.py` ≤1676、`drawing_rituals.py` ≤400、`drawing_arch_pin.py` ≤713、`milestones.py` ≤900（当前 874，
**超了先 propose**）、`supervisor.py` ≤400、`supervisor_queue.py` ≤400、`registration_transaction.py` ≤400（现 170）。
不许压行、不许删注释凑额度；真要超就回来 propose 并给测算。

## 禁令

不碰真实 `ledger/**`、`**/REGISTRY.json`、`drawings/**`、`arch/ARCH-*`、`prd/PRD-*`、`reviews/**`、`OWNERS.json`、
`.codist/agents.json`；不 commit/stash/checkout；测试一律临时根 + 临时账本 + `fixture_append` 造历史。

## 验收（`run/toolfix-b9-r4/`）

| # | 命令 | 判据 |
|---|---|---|
| C-1 | `test_document_registration_cutover + arch_register + prd_registration + prd_register + prd_register_review_gate` | 65 OK |
| C-2 | `test_doc_review_run + m6_review + review_channel + review_model + m8_review_formal_guard` | 206 OK |
| C-3 | `test_drawing_amend + test_drawing_lifecycle + test_drawing_lifecycle_e2e + test_drawing_registry_rebuild + test_drawing_archive + test_drawing_reopen + test_drawing_arch_pin` | 全绿 |
| C-4 | `test_milestones + test_milestones_confirm + test_milestones_propose_prd + test_milestone_arch_gate` | 全绿 |
| C-5 | supervisor 八套 | 只允许 HEAD 基线那 26F+2E（我把名字集合存了：`run/toolfix-b9-r3b/supervisor/E1-head.out`），**不得新增** |
| C-6 | G1–G11 新用例 | 逐条绿，含 G5 正例 |
| C-7 | 变异 ≥5 条 | `expected_red=True` |
| C-8 | `arch check` / `drawing check --stage full` / `git diff --check` | 0 / pass / 0 |
| C-9 | 行数表 | 满足预算 |
| C-10 | `git status` 禁写集 | 空 |

报告 `dispatch/M10/toolfix-b9/report-r4.md`（首行 `STATUS: done`）：五块各改了哪些 file:line、
G1–G11 怎么造、变异证据、行数表、C-1…C-10、以及**“生产路径已无裸 append”**的自检命令与输出
（例如 `grep -rn 'append("drawing.validated"' src/` 应为空）。
