# C4-r16：注册后测试基线迁移（26 处失败，**不许放宽断言**）

ARCH-0001 rev20 已注册（账本 seq283），新门禁（`@4` 的完整性/时钟/驱动/棘轮）已生效。
全量套件（`dispatch/C4/run/12-full-suite.out`）现在 **3099 tests / 26 failures / 1 skipped**。
失败都是「夹具还按 rev19 事实写」或「新码没进文档」，不是新门禁判错。逐条迁移，**不许删/放宽断言**。

## 失败清单（自己复现，别只信这段）

| 模块 | 失败测试 | 根因方向 |
|---|---|---|
| `tests/test_impact_matrix.py` | `MatrixTest.test_real_prd_and_arch_registration_in_every_cell` 15 个 subTest 全挂 | 临时根里没有 `src/codist`，`@4` 的 `E_ARCH_MODULE_UNREADABLE` + `E_ARCH_CLOCK_READ` 把它们挡住了；要么在夹具里造出源码树，要么用 `status=planned` + 真 module 目录 |
| `tests/test_drawing_codes_have_fix.py` | `test_document_is_a_projection_of_the_constants` | `docs/DRAWING-CODES.md` 没登记 `@4` 新增的 `E_ARCH_*` / `W_ARCH_*` 码；把文档补齐（与 `drawing_codes.py` 常量一一对应） |
| `tests/test_m5b_checks.py` | `ComponentReqRefs.test_missing_req_refs_rejected` / `test_uncovered_req_warned` / `test_unknown_req_rejected`、`Legacy.test_arch_check_warning_does_not_exit_2` | 断言里写死了 rev19 时代的告警/拒绝集合；按**当前真实事实**更新期望（例如 14 条未承载已归零），并确认每个用例仍在验它原本要验的东西 |
| `tests/test_m6_review.py` | `ReviewInput.test_c4`、`test_m6_check_adds_no_prd_resigned_to_copy_ledger` | 依赖 ARCH 最新注册版/评审记录的既有事实；改成读当前事实（最新 rev20） |
| `tests/test_arch_register.py` | `test_arch_register_path_uses_component_reqs` | 组件 req_refs 的语义没变，但夹具可能缺源码树或少了 `drivers/rejects/status` |
| `tests/test_review_record_gate.py` | `test_t1_review2_pass_registers_an_unregistered_revision`、`test_t12_review2_path_calls_the_single_gate_once`、`test_t1b_crlf_source_bytes_are_the_reviewed_bytes` | `@2` 注册门现在要求 ARCH 的 `scope`（=组件 REQ 差集）非空且被报告覆盖；夹具要按新语义给非空 scope（或改成用图纸/PRD 的路径），**不许**为了让它们变绿去放宽门的断言 |

## 硬规矩

1. **先跑失败模块**：`python -m unittest tests.test_impact_matrix tests.test_drawing_codes_have_fix tests.test_m5b_checks tests.test_m6_review tests.test_arch_register tests.test_review_record_gate`，逐个修到 OK。
2. 修夹具时优先「造出真实前置条件」（临时根里写 `src/codist/*.py`、写 `arch/ratchet.json`、写 `arch/clock-allowlist.json`、写 `drivers`），而不是把断言改弱。
3. 只有**事实本身变了**才改期望值，并在 `report-r16.md` 里逐条写「旧期望 → 新期望 → 为什么这是事实变化」。
4. 不许改 `src/codist/**`（除非某条确实是新门禁的实现 bug——那就停下来写 `blocked.md` 指到行号）。
5. 不许改 `arch/ARCH-0001.md`、`reviews/`、`ledger/`、`drawings/`、`prd/`。
6. 修完再跑一遍**全部 `tests.test_arch_*`** + 上述六个模块 + `tests.test_drawing_*` + `tests.test_plan*`，必须全 OK；
   不要求你跑全量套件（督导跑）。

## 收据

`dispatch/C4/report-r16.md`：`STATUS`、六个模块的修复前后失败数、逐条「旧期望 → 新期望 → 事实依据」、
`docs/DRAWING-CODES.md` 新增了哪些码（与 `drawing_codes.py` 的对应关系）、以及你**没有**改动任何断言语义的声明
（若改了期望值，逐条列在表里）。
