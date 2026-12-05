# toolfix-b9 · r3：注册事务模块 + ARCH/PRD 收口 + 撤掉 r2 的两处问题改动

**设计依据**：`dispatch/M10/toolfix-b9/investigation-r4.md`（独立调查，138 行，六节齐全）。
先读它的 §1 入口普查表、§3 最小形态、§4 撤与留、§5 反例矩阵。本轮只做下面的 A/B/C 三块，
**不要把 drawing/milestones 的迁移也塞进来**（那是 r4，避免又变成一轮大改）。

ARCH 已先升好：**rev72 注册完成**，新增模块 `registration_transaction`（component `review`、layer `service`、
status `planned`），并列入 M10 `target_state`。所以你现在可以新建 `src/codist/registration_transaction.py`。

## A. 撤掉 r2 的两处问题改动（先做这一步，别叠在坏基座上）

1. **日期短路**：`drawing.py:189`、`drawing.py:782`、`drawing_checks.py:127` 三处 `today or verdict_day(now, None)`
   放宽了日期一致性检查。按调查 §4.4 恢复：
   - 只读调用仍按 `arch_impact.py:105` 的历史 `now`/`today` 规则；两者都给时必须代表**同一当地日**；
   - **写路径**从锁内 `moment` 派生当地日，禁止只给一个历史 `today` 就改写债务判定（`RUN-DEBT`）；
   - 三处都要改，只改一处没用（其他公共函数仍可进入）。
2. **Windows 临时签稿**：`supervisor_queue.py:181/187` 用默认文本模式写临时签稿，把块外 `\r\n` 写成 `\r\r\n`，
   注册后进归档。按调查 §4.5：**以字节为单位签署**（保留块外原始字节，`supervisor_queue.py:160` 的 `keepends=True` 保留），
   需要暂存也用 `write_bytes`；不要把所有行统一成 LF（那会改被评原文）。

## B. 新模块 `src/codist/registration_transaction.py`（service 层，≤400 行，目标 150–220）

按调查 §3 落地「几何上绕不过」的形态，最小要求：

1. 一个**持锁事务**对象：`with registration_transaction.begin(root, ledger) as tx:` —— 进入时取**唯一 `moment`**，
   `tx.moment` 之后所有判定/写事件都用它；调用方**无法**传入自己的时点。
2. `tx.verify_receipt(...)`（或等价的显式步骤）必须在**拿到本次候选的真实路径与字节**后调用文档收据门；
   缺候选路径/字节 → 直接阻断（`E_FIELD_MISSING /artifact/path`），**不得**因为“没有路径”就跳过门。
3. `tx.append(event_type, ...)` 只接受四类注册事件（`arch.registered` / `prd.registered` /
   `drawing.validated` / `milestones.confirmed`），并且**必须**在 `verify_receipt` 成功之后；未核过就 append → 阻断（拟 `E_CAPABILITY /registration`）。
4. 生效点判定**复用** `review_inputs` 的既有解析（`document_review_effective` / `resolve_document_policy`），不许另写时间比较。
5. `ledger_store` 侧加一道**纵深防御**：这四类事件若没有 `tx` 产出的许可（一个不可伪造的令牌对象/参数），
   裸 `append` 一律拒绝（拟 `E_CAPABILITY /registration`）；同时保留既有测试与夹具可用的**显式受控入口**
   （例如 `registration_transaction.fixture_append(...)`，仅在显式调用时放行，并在事件里留标记）。
   **注意**：`tests/` 里有既有夹具直接 append（调查 §1 末行），迁移方式必须让它们走显式入口，不许放开生产路径。

## C. 把 ARCH 与 PRD 两条写路径迁进来

1. **ARCH**：`arch_register._commit_registration` 收窄成事务适配器（调查 §3 表：483→约 474 行）：
   要求合法 `path`、锁内捕获原文、按事务判门、用同一 `moment` 写快照与事件；
   删掉「用可选 path 推断是否执行写门」这条控制流。`supervisor_bundle.py:221` 的无路径**只读**解析保持不变。
2. **PRD**：`prd._commit_registration` / `_ensure_event` 拆成「找旧事件 + 生成投影（只读）」与「新增注册（事务）」；
   `_ensure_event` 不得在“没找到”时直接 append（调查 §5 的对应反例）。
3. **代签**：ARCH 已由 `supervisor_queue.py:147` 在锁内复核原 grant，保留；PRD/图纸的代签迁移留到 r4。

## 反例与变异（本轮必须覆盖，来自调查 §5 的对应行）

| # | 反例 | 期望 |
|---|---|---|
| E1 | 裸 `ledger.append("arch.registered"/"prd.registered"/…)` 不带事务许可 | 拒（`E_CAPABILITY /registration`），四类事件均不新增 |
| E2 | ARCH 事务入口缺候选路径（`path=None`） | `E_FIELD_MISSING /artifact/path`，快照与事件写入 0 次 |
| E3 | ARCH 生效后 `--no-placeholder` | `E_REVIEW_RECORD_MISSING /review`，无快照；生效前必须成功且见 warning |
| E4 | PRD 无 `arch@3` 但有生效事件、缺收据 | `E_REVIEW_RECORD_STALE /input/doc_receipt`，无 `prd.registered` |
| E5 | PRD `_ensure_event` 无匹配项、无许可 | 拒；已有同版只读返回原 seq/at |
| E6 | 日期一致性：只给历史 `today` 的写路径 | 拒（不得改写债务判定日）；只读路径历史值仍按 `arch_impact.py:105` |
| E7 | Windows 签稿字节：块外 `\r\n` 必须原样保留 | 注册后归档字节中无 `\r\r\n` |

变异：至少 5 条（改生产代码），每条 `expected_red=True`；至少 3 条要打在**新模块**的许可/门判据上。
**不许误杀**：`test_document_registration_cutover` 的 16 例、生效前合法夹具注册、`test_arch_ratchet_anchor` 的既有正例（若本就红则按 B18 排除并注明）。

## 预算（硬，净增 ≤0 的都要守住）

`drawing.py` ≤1676、`drawing_checks.py`、`arch_register.py` ≤489、`prd.py` ≤816、`supervisor_queue.py` ≤400、
`ledger_store.py` ≤422（净 −4~0）、新模块 ≤400（目标 150–220）。不许压行、不许删注释凑额度。

## 禁令

不碰 `ledger/**`（真实账本）、`**/REGISTRY.json`、`drawings/**`、`arch/ARCH-*`、`prd/PRD-*`、`reviews/**`、`OWNERS.json`、
`.codist/agents.json`；不 commit/stash/checkout；测试用临时根与临时账本。

## 验收（`run/toolfix-b9-r3/`）

C-1 `test_document_registration_cutover`（16 例）· C-2 `test_arch_register + test_prd_registration + test_prd_register +
test_prd_register_review_gate` · C-3 E1–E7 新用例 · C-4 变异 ≥5 条 `expected_red=True` ·
C-5 `test_doc_review_run + test_m6_review + test_review_channel + test_review_model`（T03 遗产不得回退）·
C-6 `arch check` 0（**注意 ARCH 已到 rev72**）· C-7 `drawing check --stage full` pass · C-8 `git diff --check` 0 ·
C-9 行数表 · C-10 `git status` 不含禁写集。

报告 `dispatch/M10/toolfix-b9/report-r3.md`（首行 `STATUS: done`）：A 撤了哪两处（前后对照）、
B 的事务 API 形态（签名 + 为什么绕不过）、C 的两条迁移、E1–E7 与变异证据、行数表、C-1…C-10、未做项（明确写“drawing/milestones 迁移留给 r4”）。
