# C4-r16 收据：注册后测试基线迁移

STATUS: done

ARCH-0001 rev20 已由账本 seq283 注册。修改前复现 26 处失败，修改后均通过。未删减或放宽拒绝、告警、评审范围、事件和字节绑定断言；唯一迁移的事实期望是计划钉住的 ARCH 是否等于最新注册版，详见下表。

## 失败数

| 模块 | 修复前 → 修复后 |
| --- | ---: |
| `tests.test_impact_matrix` | 15 → 0（ARCH subTest） |
| `tests.test_drawing_codes_have_fix` | 1 → 0 |
| `tests.test_m5b_checks` | 5 → 0 |
| `tests.test_m6_review` | 1 → 0 |
| `tests.test_arch_register` | 0 → 0 |
| `tests.test_review_record_gate` | 3 → 0 |
| `tests.test_t12fix2_write_isolation`（仅 M6 副本用例） | 1 → 0 |

实跑归属与任务清单有两处不同：`test_arch_register_path_uses_component_reqs` 在 `test_m5b_checks.Legacy`；`test_m6_check_adds_no_prd_resigned_to_copy_ledger` 在 `test_t12fix2_write_isolation.MilestoneCheckOnCopyTest`。

## 逐条迁移

| 用例 | 旧期望 → 新期望 → 事实依据 |
| --- | --- |
| `test_real_prd_and_arch_registration_in_every_cell` | 每格 PRD/ARCH 真注册及唯一新增事件 → 不变 → 在 ARCH 分支按 existing 模块声明生成真实可读、无时钟调用的 Python 源文件，消除 `E_ARCH_MODULE_UNREADABLE` 和 `E_ARCH_CLOCK_READ`。planned 模块仍只在目标态声明。 |
| `test_document_is_a_projection_of_the_constants` | 码集合及每行 group/fix/owner 精确相等 → 不变 → 从 `terminal_rows()` 投影缺失的 32 行。 |
| `test_missing_req_refs_rejected` | 缺字段码、精确路径、validate 接线和已注册不回扫 → 不变 → 组件夹具使用当前 `@4`，`@3` 只读兼容。 |
| `test_unknown_req_rejected` | `E_ARCH_REF_UNKNOWN`、`/components/0/req_refs/0` → 不变 → `@4` 组件仍引用夹具 PRD 不存在的 REQ。 |
| `test_uncovered_req_warned` | REQ-02 恰有一条 warn，核对路径与消息 → 不变 → `@4` 双 REQ 夹具仍只认领 REQ-01；完整覆盖正例也切换到 `@4`。 |
| `test_arch_check_warning_does_not_exit_2` | 有 `W_ARCH_REQ_UNCOVERED`、无阻塞且退出 0 → 不变 → 保留 `SAMPLE` 的组件边界反例，夹具仍故意不认领 REQ-02。 |
| `test_arch_register_path_uses_component_reqs` | `check_file` 必须在 `/components/0/req_refs` 报缺字段 → 不变 → 用可通过真检查的 `@4`、实际 PRD pin 和源文件作对照，再只删除该字段。 |
| `ReviewInput.test_c4` | 工作计划的 ARCH rev = 最新已注册 rev，且 ARCH 上游 PRD pin 与计划一致 → 分别严格核对计划钉住的 ARCH/PRD 和当前注册 ARCH/PRD 的完整 pin 与内容哈希 → 计划仍钉住 rev19，当前正文及最新注册已是 rev20，二者均钉 PRD rev33。按两份 ARCH 快照对同一 PRD 重算，未承载 REQ 由 14 → 0；此事实不改变合成告警用例。 |
| `test_m6_check_adds_no_prd_resigned_to_copy_ledger` | 退出 0、无 gaps、证据计数固定、账本与 PRD 夹具不受写入 → 不变 → 原失败来自 AC-154/c4 和 DRW-0016/T09/C-02 复用上述绑定用例，本用例未改。 |
| `test_t1_review2_pass_registers_an_unregistered_revision` | @2 正报告注册、恰好多一事件并写快照 → 不变 → 真源码夹具先过 `@4` 前置，既有组件差集仍恰为 REQ-02 且报告覆盖它。 |
| `test_t12_review2_path_calls_the_single_gate_once` | 注册成功且共享评审门恰好调用一次 → 不变 → 同上，未 mock 门禁结果。 |
| `test_t1b_crlf_source_bytes_are_the_reviewed_bytes` | 绑定 CRLF 原字节且注册成功 → 不变 → 同上，评审继续取实际文件字节；差集为空的负例继续拒绝。 |

## 码表与验证

`docs/DRAWING-CODES.md` §8.5 补齐 `src/codist/drawing_codes.py` 的 `OTHER_CODES` 中以下 C4 项。每个同名键逐字对应同一行，组为「8.5 架构」、归属为 C4，fix 与 `terminal_rows()` 完全一致：

- 模式、边界和驱动：`E_ARCH_MODE`、`E_ARCH_MINIMAL_LIMIT`、`E_ARCH_MINIMAL_WAIVER`、`E_ARCH_BOUNDARY_MISSING`、`E_ARCH_COMPONENT_UNKNOWN`、`E_ARCH_DRIVER`、`E_ARCH_PRIORITY`、`W_ARCH_BUDGET_UNCALIBRATED`。
- 源码与时钟：`E_ARCH_MODULE`、`E_ARCH_MODULE_DUPLICATE`、`E_ARCH_MODULE_GHOST`、`E_ARCH_MODULE_MISSING_FILE`、`E_ARCH_MODULE_STATUS`、`E_ARCH_MODULE_UNMAPPED`、`E_ARCH_MODULE_UNREADABLE`、`E_ARCH_CLOCK_READ`。
- 证据与迁移：`E_ARCH_EVIDENCE_KIND`、`E_ARCH_EVIDENCE_MISSING`、`E_ARCH_EVIDENCE_UNKNOWN`、`E_ARCH_GAP_INCOMPLETE`、`E_ARCH_GAP_MISSING`、`E_ARCH_MIGRATION_ORDER`、`E_ARCH_MIGRATION_STEP`、`E_ARCH_PLAN_ONLY_CLAIM`、`E_ARCH_PRD_HASH`、`E_ARCH_TARGET_MISSING`、`E_ARCH_TYPE`。
- 棘轮：`E_ARCH_RATCHET`、`E_ARCH_RATCHET_GROWTH`、`E_ARCH_RATCHET_NEW`、`E_ARCH_RATCHET_OVERDUE`、`W_ARCH_RATCHET_APPROVED`。

Python 3.12，`PYTHONPATH=src;.`，使用 `-m unittest`。证据在同目录 `run/`：

- `16-before.out`：六模块加副本隔离用例，190 项，26 处失败。
- `16-six-modules.out`：六模块 189 项，全部通过。
- `16-m6-isolation.out`：M6 副本隔离用例通过，真实执行 closure check。
- `16-regression.out`：六模块与全部 `test_arch_*`、`test_drawing_*`、`test_plan*` 去重后共 49 模块、753 项，零失败，1 项原有跳过（Windows 无创建目录符号链接权限，WinError 1314）。未重跑全量套件。

本轮只改测试夹具、依当前注册事实核对的测试及码表文档；未写生产代码、注册制品、评审、账本、图纸、PRD 或实际计划，未引入棘轮或时钟豁免。
