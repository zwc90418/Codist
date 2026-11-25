STATUS: done

# DRW-0025 / T02 完工报告

## 结论

- **交付状态**：`DRW-0025`（rev1，`drawing_hash=bfc7db20…`，上游 pin PRD **rev40** / ARCH **rev35**）的 **T02**（`supervisor_loop` 单实例排他锁 + 2s tick 主循环与优雅停机 + ≥5s 节流原子心跳 + 空转零落账 + `ops.jsonl` ≤2MB 自动轮转 + `codist.supervisor logs` 流式过滤）已按图纸与督导裁定 R1 / R2 交付收口。
- 评审收敛：否（4 轮，范围外 findings 见 known-risks.md；督导裁定 M9b 加固）
- **裁定 R2（`dispatch/DRW-0025/T02/ruling-2.md`）执行结果**：
  1. **唯一代码修复（`R4-4`）**：已收窄 `tests/test_supervisor_loop.py` 中永久权限故障负例的 mock（`deny_hb_tmp`），仅拦截满足 `(flags & (os.O_CREAT | os.O_EXCL)) == (os.O_CREAT | os.O_EXCL)` 且文件名匹配 `.heartbeat.json.*.tmp` 的调用，其余 `os.open` 委托原实现，并断言 `hit_hb_tmp["count"] == 1`、`code == "E_INTERNAL"`、`path == "/run/supervisor/heartbeat.json"`，断言未放松。
  2. **逐条留痕**：已新建 `dispatch/DRW-0025/T02/known-risks.md`（`sha256=8d0bc4d9e45e13c2a6f2ff01b30f5f04e2e927d552b5a4df2d32587f8ccde224`），完整登记 r1–r4 全部 29 条 findings（24 条已修 + 5 条裁定范围外转 `M9b/M10 加固待办`，`owner=supervisor`，`due=2026-12-31`）。
  3. **不跑 `codex-r5`**：以 `codex-r1..r4` 四份独立评审结论与 `known-risks.md` 共同作为本轮评审证据收口；生产代码保持 `codex-r4` 复审过的 397 行 / 178 行基线（无未评审生产代码新增）。
- **合规声明**：全程仅改动授权写集内的 7 个仓库文件及 `dispatch/DRW-0025/T02/`；**未触碰** `prd/**`、`arch/**`、`drawings/**`、`ledger/**`、`reviews/**`、`reqdiscuss/**`、`docs/plan.milestones.json`、`docs/MILESTONES.draft.md`、`docs/prd-contract-baseline.json`、`src/codist/arch_ratchet.py`、`src/codist/closure_model.py`、`src/codist/portability.py`、`src/codist/review.py`、`src/codist/review_channel.py`、`tests/test_review_run_path.py`、`tests/test_agents_config.py`；**未写 Git**、未写账本事件、未跑 `codist.drawing check --stage full`、未跑全量套件；未新增错误码。

## 改动文件与规模收据

| 文件 | 变更类型 | 终态行数 | 最长函数 | 类成员（方法+字段） | 预算核对 |
|---|---|---:|---:|---|---|
| `src/codist/supervisor_loop.py` | 新建 | **397** | 22 | `SupervisorLoop`=20（6+14）、`SupervisorLock`=13（6+7）、`OpsLog`=7（3+4） | ≤400 行、≤24 成员 |
| `src/codist/supervisor.py` | 修改（接 `run`/`logs`） | **178** | 31 | `SupervisorCli`=6（5+1） | ≤400 行、≤24 成员 |
| `tests/test_supervisor_loop.py` | 新建（含 R2 §1 `deny_hb_tmp` 修复） | 563 | 146 | `SingleInstance`=7、`Telemetry`=6、`LoopAndLogs`=4 | 离线全绿 |
| `tests/test_supervisor_budget.py` | 修改（按 R1 §1 收缩未实现列表） | 362 | 97 | — | 仅改 `L255` |
| `docs/capability-baseline.json` | 修改（按 R1 §2 追加 7 项，`REQ-172`） | 3299 | — | 470 条，冻结摘要与既有 463 项不变 | 与 AST 枚举精确相等 |
| `tests/test_code_capability_trace.py` | 修改（按 R1 §2 更新基线常量） | 278 | 20 | — | 断言口径未放松 |
| `tests/test_capability_claim_binding.py` | 修改（按 R1 §2 更新基线常量） | 93 | 30 | — | 断言口径未放松 |

## `C-01` 真红证据

- 收据：`dispatch/DRW-0025/T02/run/01-c01-red.out`（`gates.log` 序号 `01`，`exit=1`，`sha256=6b5056231dfa892bc40a624b08b5ea4fbb9e1189f9fde2a64d121598409a134c`）
- 命令：`py -X utf8 -m unittest tests.test_supervisor_loop.SingleInstance.test_second_instance_rejected`
- 断言原文（真红 `AssertionError`，非 `ImportError` / `ModuleNotFoundError`）：
  ```text
  AssertionError: first supervisor run exited early (code=2): stdout='' stderr="E_FIELD_OUT_OF_RANGE: /command: subcommand 'run' is not implemented in T01\n"
  ```

## 终态验收证据清单（全部记入 `dispatch/DRW-0025/T02/run/gates.log`，45/45 哈希一致）

> 注：为遵守硬规矩 4（不覆写既有已登记收据文件以保持 `gates.log` 旧行 SHA-256 完整），本轮终态复跑以追加编号落盘；`run/01-c01-red.out`、`run/05-targeted.out`、`run/06-arch-check.out` 均原样保留。

| `gates.log` 序号 | 对应项 | 命令 | 退出码 | 收据文件 | SHA-256 | 关键输出 |
|---|---|---|---:|---|---|---|
| `01` | `C-01`（先红） | `py -X utf8 -m unittest tests.test_supervisor_loop.SingleInstance.test_second_instance_rejected` | `1` | `dispatch/DRW-0025/T02/run/01-c01-red.out` | `6b5056231dfa892bc40a624b08b5ea4fbb9e1189f9fde2a64d121598409a134c` | `AssertionError`（`run` 未实现） |
| `02h` | `C-02`（转绿） | `py -X utf8 -m unittest tests.test_supervisor_loop.SingleInstance.test_second_instance_rejected` | `0` | `dispatch/DRW-0025/T02/run/02h-c02-green.out` | `21a2303f57765558e85a9b38cd5633643d44ace4f1f195cc1f872ca0e39e2edc` | `Ran 1 test in 1.093s — OK` |
| `03h` | `C-03`（遥测与轮转） | `py -X utf8 -m unittest tests.test_supervisor_loop.Telemetry.test_idle_zero_ledger_heartbeat_throttle_rotation_and_logs_filter` | `0` | `dispatch/DRW-0025/T02/run/03h-c03-telemetry.out` | `5edcee94ea99106c6fcf8a82a5523fb08c954ed8b303f99bd3e3df67155d58be` | `Ran 1 test in 0.349s — OK` |
| `04h` | `C-04`（非法参数拒收） | `py -X utf8 -m unittest tests.test_supervisor_loop.LoopAndLogs.test_invalid_logs_filter_rejected` | `0` | `dispatch/DRW-0025/T02/run/04h-c04-invalid-logs.out` | `c71fbcc1f92cd2e0feba9be8fe8998a7eec92ac4e7730dc63665c2674b06e0c3` | `Ran 1 test in 0.068s — OK` |
| `05n` | T02 定向 4 模块 | `py -X utf8 -m unittest tests.test_supervisor_loop tests.test_supervisor_budget tests.test_code_capability_trace tests.test_capability_claim_binding` | `0` | `dispatch/DRW-0025/T02/run/05n-targeted-t02.out` | `08757ee149fdb929eba84b132f21ce1d115d352231a27f8971bca5e592c2dde5` | `Ran 31 tests in 31.980s — OK` |
| `06e` | 架构检查（与 `06-arch-check.out` 字节同哈希） | `py -X utf8 -m codist.arch check arch/ARCH-0001.md` | `0` | `dispatch/DRW-0025/T02/run/06e-arch-check.out` | `0da2a96c5f178beefc1078511866c3ef848605117e8d4a5455d8154ba798c3c7` | `exit=0`，0 条 `E_*` 错误；仍有 2 条施工期告警（见下文「已知残留 #3」） |
| `07` | 5 模块回归 | `py -X utf8 -m unittest tests.test_supervisor_loop tests.test_supervisor_budget tests.test_agents_config tests.test_code_capability_trace tests.test_capability_claim_binding` | `1` | `dispatch/DRW-0025/T02/run/07-five-modules.out` | `a57b18573766711a496abde5a0253d87862dbc5b7214354db306650298dda84f` | `Ran 37 tests in 30.986s — FAILED (failures=1)`，唯一失败为外部 `REVIEW-PATH` 引起的 `tests/test_agents_config.py:172`（`AssertionError: 1 != 2`） |

## 独立评审证据（`codex-r1..r4` + `known-risks.md`，不再跑 `codex-r5`）

| 轮次 | 评审产物 | SHA-256 | verdict | P0 | P1 | P2 | P3 | 处置 |
|---|---|---|---|---:|---:|---:|---:|---|
| r1 | `dispatch/DRW-0025/T02/codex-r1.md` / `codex-r1.json` | `9b70c4b5…` / `f8d19503…` | `fail` | 0 | 3 | 5 | 0 | 8/8 已修于 r2 |
| r2 | `dispatch/DRW-0025/T02/codex-r2.md` / `codex-r2.json` | `615884e6…` / `dc050efe…` | `fail` | 0 | 5 | 3 | 0 | 8/8 已修于 r3 |
| r3 | `dispatch/DRW-0025/T02/codex-r3.md` / `codex-r3.json` | `b74841c8…` / `642a310c…` | `fail` | 0 | 2 | 4 | 1 | 7/7 已修于 r4 |
| r4 | `dispatch/DRW-0025/T02/codex-r4.md` / `codex-r4.json` | `4c505989…` / `c6ef9c50…` | `fail` | 0 | 2 | 3 | 1 | `R4-4`（测试 mock）按裁定 R2 §1 已修；其余 5 条判范围外登记入 `known-risks.md` |
| 留痕 | `dispatch/DRW-0025/T02/known-risks.md` | `8d0bc4d9e45e13c2a6f2ff01b30f5f04e2e927d552b5a4df2d32587f8ccde224` | — | — | — | — | — | 29 条全量留痕（24 已修 + 5 项归属 `M9b/M10 加固待办`，owner=supervisor，due=2026-12-31） |

## 已知残留与边界（照实记录，不属 T02 越权修改范围）

1. **`dispatch.requested/started/ended` 尚无 CLI 写入**：按 `prompt.md`，图里 T02 不含派发事件，留待下游任务落地。
2. **图纸 T06 共享测试文件 `E_CREATED_COVERAGE`**：`DRW-0025` T06 引用了 `tests/test_supervisor_budget.py` 的未来方法，`drawing check --stage list` 有 9 条 `E_CREATED_COVERAGE`，由督导侧通过图纸 rev2 处置。
3. **`codist.arch check` 的施工期告警（`W_ARCH_PLANNED_MATERIALIZED` 与 `W_ARCH_BUDGET_UNCALIBRATED`）**：`run/06e-arch-check.out` 退出 `0` 且 0 条 `E_*` 错误（`src/codist/supervisor_loop.py` 严格 397 行 ≤400）；但 `arch/ARCH-0001.md:2359` 仍将 `supervisor_loop` 标为 `"planned"`，而 T02 严禁修改 `arch/**`，故仍输出 `W_ARCH_PLANNED_MATERIALIZED /modules: src/codist/supervisor_loop.py 已落盘但 ARCH 仍标 planned`（连同既有 `W_ARCH_BUDGET_UNCALIBRATED`）。该告警须由督导在验收/转正 `arch/ARCH-0001.md` 时消除。
4. **5 模块回归 `run/07-five-modules.out` 的单条外部失败**：`tests/test_agents_config.py:172`（`test_configured_review_limit_blocks_next_run_before_channel`）报 `AssertionError: 1 != 2`，源自工作树中督导另一条线 `REVIEW-PATH` 对 `src/codist/review.py` / `src/codist/review_channel.py` 的改动（T02 未触碰这三个文件及 `tests/test_agents_config.py`）。T02 自身 4 模块（`run/05n-targeted-t02.out`）31/31 全绿。
5. **范围外加固待办（5 项）**：`R4-1`、`R4-2`、`R4-3`、`R4-5`、`R4-6` 已逐条登记于 `dispatch/DRW-0025/T02/known-risks.md`，统一归属 `M9b/M10 加固待办`（`owner=supervisor`，`due=2026-12-31`）。
