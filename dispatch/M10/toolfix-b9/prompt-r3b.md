# toolfix-b9 · r3b：补完测试夹具迁移 + 修 r3 引入的 3 条 alignment 回归

r3 的设计与 ARCH/PRD 迁移我复跑通过（见下），但**测试树还剩两处没收干净**，且引入了 3 条新回归。
本轮只做这两件事，**不要动 drawing/milestones 的生产路径**（那是 r4）。

## 我的复跑结果（你要复现并在报告里对齐）

| 套件组 | 结果 |
|---|---|
| `test_document_registration_cutover + test_arch_register + test_prd_registration + test_prd_register + test_prd_register_review_gate` | **65 OK** |
| `test_doc_review_run + test_m6_review + test_review_channel + test_review_model + test_m8_review_formal_guard` | **206 OK** |
| `test_arch_ratchet_anchor + test_m10_waiver + test_alignment_flow` | **4 failures + 3 errors**（HEAD 基线是 14 failures + 1 error） |
| `test_supervisor_queue + wake + loop + converge + judge + lease_guard + preview + handover` | **3 failures + 82 errors**（全是我下面说的那一类） |

## 要修的两件事

### 1. 82 个错误：测试夹具还在裸 append 四类注册事件

样本（`tests/test_supervisor_queue.py:79`）：
```
self.append("drawing.validated", "drawing", owner, {...})  →  ledger_store.py:263
CapabilityError: 注册事件需要本次事务的收据核验许可  (E_CAPABILITY /registration)
```
直接 append 点还有 7 处（我 grep 的）：`test_deferred_resume.py:50`、`test_ledger_codes.py:33`、
`test_m10_runtime.py:322`、`test_registration_transaction.py:193/221`（这两处应是**故意**测裸 append 被拒的反例，
保留并在报告里注明）、`test_supervisor_queue.py:79/398`。其余 80 个错误来自这些 helper 被大量调用。

**要**：把这些夹具改为走 r3 已建立的显式入口（`tests/registration_support.py` 的 `fixture_append`），
**不许**放开生产路径、不许在 `src/` 加“测试用放行分支”。迁移只准“append → fixture_append”这一种改法，
**不许顺手改断言**；若某条断言确实必须改，逐条列进报告并说明为什么不属于“放宽判据”。

### 2. r3 引入的 3 条 alignment 回归（必须修）

HEAD 基线里 `test_alignment_flow` 的失败是：`test_c4`、`test_p1_7_and_p2_4_...`、`test_r1_p1_6_p2_2_...`（三条）。
现在多出**三条新的**：
- `AlignmentFlow.test_c1`（新 ERROR）
- `AlignmentFlow.test_c2`（新 ERROR）
- `AlignmentRegres....test_p2_2_existing_drawing_keeps_historical_claim_and_adds_outside_req`（新 FAIL）

同时 `test_arch_ratchet_anchor` 的旧红被你的夹具迁移**治好了**（那是好事，报告里写明）。
**要**：逐条定位这 3 条为什么在 r3 之后变红（大概率是 alignment 用例直接走图纸写路径、被“图纸迁移留到 r4”这一中间态挡住），
用夹具路径修好，保持对齐门槛本身的语义不变（不许为了让用例过而放宽对齐判据）。

## 边界

- 不改 `src/codist/drawing.py` 的注册语义（r4 才迁）、不改 `milestones`。
- 不碰禁写集（`ledger/**`、`**/REGISTRY.json`、`drawings/**`、`arch/ARCH-*`、`prd/PRD-*`、`reviews/**`、`OWNERS.json`、`.codist/agents.json`）；
  不 commit/stash/checkout；测试用临时根与临时账本。
- 行数：`src/` 侧本轮原则上**净 0**（只改 tests/ 与必要的最小 src 修补）；若必须动 `src/`，逐条说明。

## 验收（`run/toolfix-b9-r3b/`）

| # | 命令 | 判据 |
|---|---|---|
| C-1 | `test_supervisor_queue + wake + loop + converge + judge + lease_guard + preview + handover` | **0 error**；failure 只允许 HEAD 基线里已有的那些，逐条列出 |
| C-2 | `test_alignment_flow` | 只有 HEAD 基线那 3 条红（`c4`、`p1_7_*`、`r1_p1_6_*`），**新增的 3 条必须消失** |
| C-3 | `test_arch_ratchet_anchor` + `test_m10_waiver` | 前者若仍全绿则写明“r3 夹具迁移治好了它”；后者按 B18 既有红说明 |
| C-4 | `test_deferred_resume + test_ledger_codes + test_m10_runtime + test_registration_transaction` | 全绿（含故意测裸 append 被拒的两条） |
| C-5 | `test_document_registration_cutover + arch/prd 五套 + doc/m6/channel/model/m8 五套` | 与上表一致（65 / 206 OK） |
| C-6 | `git diff --stat` 里 `src/` 的文件清单 | 若非空，逐条说明原因 |
| C-7 | `git diff --check`、禁写集 `git status` | 0 / 空 |

报告 `dispatch/M10/toolfix-b9/report-r3b.md`（首行 `STATUS: done`）：① 7 处 append 的逐处处置（含 2 处故意反例）；
② 3 条 alignment 回归的根因与修法；③ 各套件前后对比（用我的数字对齐）；④ 有没有改断言（逐条）；⑤ 未做项（drawing/milestones 生产迁移留给 r4）。
