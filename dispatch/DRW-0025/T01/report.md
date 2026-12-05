STATUS: done

# DRW-0025/T01 完工报告

## 结论

- **完成状态**：DRW-0025 rev1 的 **T01**（`supervisor` CLI 骨架 + `agents.json` 的 `supervisor` 段 + M9a 督导错误码登记）已全部交付并通过独立复审 `codex-r8`（`verdict=pass`，`P0=0 / P1=0 / P2=0 / P3=0`）。
- **裁定 R3（`fix-only`）闭环**：已按 `dispatch/DRW-0025/T01/fix-prompt-3.md` 只修改授权的 4 个文件，彻底修复 `codex-r7` 的两条 P2：
  1. **P2-1**：`src/codist/supervisor.py:27` 顶层 `_Parser` 增加 `allow_abbrev=False` 关掉长选项缩写；`tests/test_supervisor_budget.py` 新增 `["check-config", "--he"]` 与 `["run", "--he"]` 负例（均退 2、stdout 空、stderr 含 `E_FIELD_OUT_OF_RANGE`、工作区快照不变），并保留 `--help` / `check-config --help` 退 0、`doctor._capture_parser` 截获及未实现子命令拒绝用例。
  2. **P2-2**：`src/codist/codes.py:266` 与 `docs/DRAWING-CODES.md:619` 的 `E_SUPERVISOR_BUDGET_ACTION` `fix` 文案同步更正为「`人工 --action kill 立即回收进程树；--action extend 必须带正整数 --extra-seconds；只有无人响应时的自动回收才须同时满足失联宽限与 timeout_s`」，与 `drawings/DRW-0025.md:1731` 合同一致，码表其它条目与顺序以及 `tests/fixtures/emitted-codes.json` 均未改动。
- **本轮三轴**（按 `dispatch/DRW-0025/T01/ruling-1.md` §5）：`worker_type=code`、`artifact_kind=code`、`stage=已出图未开工`（实现完成、`type=code` 报告补齐后转 `reviewing`）。
- **合规声明**：本任务施工及 R3 `fix-only` 全程**没碰 `prd/`、`arch/`、`drawings/`、`ledger/`、`reviews/`、`reqdiscuss/`**（注：工作树中既有 `arch/ARCH-0001.md`、`arch/REGISTRY.json`、`ledger/current.jsonl`、`reviews/REVIEW-DEBT.json`、`tests/test_agents_config.py` 等改动属督导/其他轮次操作，本轮零触碰）；**没写 Git**；**没跑 `codist.drawing check --stage full`**。

## 改动文件与净行数

### 本轮 R3 `fix-only` 改动（严格限于授权 4 文件）

| 文件 | R3 改动内容 | 终态行数 | 相对 `HEAD` 净增 |
|---|---|---|---|
| `src/codist/supervisor.py` | L27 `_Parser(..., allow_abbrev=False)` | 87 行（新增） | +87 |
| `src/codist/codes.py` | L266 更正 `E_SUPERVISOR_BUDGET_ACTION` 的 `fix` | 268 行 | +20（HEAD 248） |
| `docs/DRAWING-CODES.md` | L619 §9.9 同步更正 `E_SUPERVISOR_BUDGET_ACTION` 的 `fix` | 622 行 | +10（HEAD 612） |
| `tests/test_supervisor_budget.py` | 新增 `check-config --he` / `run --he` 负例断言 | 362 行（新增） | +362 |

### T01 全量交付文件行数汇总

| 文件 | 终态行数 | 相对 `HEAD` 净增 | 说明 |
|---|---|---|---|
| `src/codist/supervisor_config.py` | 131 行 | 新增（≤400） | `domain` 层 `supervisor` 段解析、默认值、层级合并与校验 |
| `src/codist/supervisor.py` | 87 行 | 新增（≤400） | `cli` 层 `python -m codist.supervisor` 骨架，仅实现 `check-config --json` |
| `src/codist/agents_config.py` | **400 行** | **+0**（HEAD 400） | 薄接入委托 `supervisor_config`，严格 ≤400 行且净增 0 |
| `src/codist/config.py` | **91 行** | **-14**（HEAD 105） | 透传 `supervisor` 读写/校验视图 |
| `src/codist/codes.py` | 268 行 | +20（HEAD 248） | `OTHER_CODES` 登记 5 个 M9a 督导码（≤400） |
| `docs/DRAWING-CODES.md` | 622 行 | +10（HEAD 612） | §9.9 逐条同步 5 个督导码 |
| `tests/test_supervisor_budget.py` | 362 行 | 新增（≤400） | 含 `Config.test_supervisor_section_roundtrip`（委托 `test_supervisor_section_roundtrip_and_worker_type_axis`）、`Config.test_invalid_supervisor_section_rejected`、`SupervisorCli.test_unknown_subcommand_rejected` |
| `tests/test_gate_decoupling.py` | 909 行 | +8（HEAD 901） | 按 `ruling-1.md` §1 仅在新增增量集登记 5 码，R3 未动 |

- **`AC-202/c1` 方法名委托关系**（按 `ruling-1.md` §2）：`Config.test_supervisor_section_roundtrip` 直接 `return self.test_supervisor_section_roundtrip_and_worker_type_axis()`，不复制断言体，确保 PRD 验收命令与图纸 T01 `C-01`/`C-02` 永远同源。

## `C-01` 真红证据

- 文件：`dispatch/DRW-0025/T01/run/01-c01-red.out`（`gates.log` 条目 `01`，`exit=1`，`sha256=004a32e0645a17f511265c566918d3bc77b4f632d1e9845b4dc10a5c91bcdce1`）
- 命令：`py -X utf8 -m unittest tests.test_supervisor_budget.Config.test_supervisor_section_roundtrip`
- 断言原文（非 `ImportError` / `ModuleNotFoundError`）：
  ```text
  AssertionError: supervisor section rejected: E_FIELD_OUT_OF_RANGE: global: unrecognized configuration section
  ```

## 验收证据清单（逐份引用 `run/12-*`、`run/13-*`、`run/14-*`、`run/15-*`）

### R3 前一轮收据（`run/12-*`、`run/13-*`）

| 收据文件 | 说明 | 结果 |
|---|---|---|
| `dispatch/DRW-0025/T01/run/12-verify-2-c02-roundtrip.out` | C-02 配置往返与兼容 | `Ran 1 test in 0.084s — OK` |
| `dispatch/DRW-0025/T01/run/12-verify-3-c03-invalid-rejected.out` | C-03 非法配置拒收 | `Ran 1 test in 0.175s — OK` |
| `dispatch/DRW-0025/T01/run/12-verify-4-c04-check-config.out` | C-04 `check-config --json` | `ok=true` JSON 摘要 |
| `dispatch/DRW-0025/T01/run/12-verify-5-c05-unknown-subcommand.out` | C-05 未知子命令与码表 | `Ran 1 test in 0.087s — OK` |
| `dispatch/DRW-0025/T01/run/13-targeted.out` | R3 前定向回归 | `Ran 67 tests in 27.098s — OK` |

### 本轮 R3 终态收据（`run/14-*`、`run/15-*`，全部写入 `dispatch/DRW-0025/T01/run/gates.log`）

| `gates.log` 序号 | 对应验收 | 命令 | 退出码 | 收据文件 | 关键输出 |
|---|---|---|---|---|---|
| `14a` | T01 Step 1 (`C-01`) | `py -X utf8 -m unittest tests.test_supervisor_budget.Config.test_supervisor_section_roundtrip` | `0` | `dispatch/DRW-0025/T01/run/14-c01-roundtrip.out` | `Ran 1 test — OK` |
| `14b` | T01 Step 2 (`C-02`) | `py -X utf8 -m unittest tests.test_supervisor_budget.Config.test_supervisor_section_roundtrip` | `0` | `dispatch/DRW-0025/T01/run/14-c02-roundtrip.out` | `Ran 1 test — OK` |
| `14c` | T01 Step 3 (`C-03`) | `py -X utf8 -m unittest tests.test_supervisor_budget.Config.test_invalid_supervisor_section_rejected` | `0` | `dispatch/DRW-0025/T01/run/14-c03-invalid-rejected.out` | `Ran 1 test — OK` |
| `14d` | T01 Step 4 (`C-04`) | `py -X utf8 -m codist.supervisor check-config --json` | `0` | `dispatch/DRW-0025/T01/run/14-c04-check-config.out` | `{"config_digest": "7191064084cacce03871209fc960c61cf27fa55158d4f2dd0988384c72d21a33", "ok": true, "supervisor": {"heartbeat_s": 5, "max_duty_dispatches": null, "on_breaker": "pause", "stall_timeout_s": 300, "task_budget_s": {"arch": 1800, "code": 1800, "default": 1800, "management": 1800, "requirements": 1800}, "tick_s": 2}}` |
| `14e` | T01 Step 5 (`C-05`) | `py -X utf8 -m unittest tests.test_supervisor_budget.SupervisorCli.test_unknown_subcommand_rejected` | `0` | `dispatch/DRW-0025/T01/run/14-c05-unknown-subcommand.out` | `Ran 1 test — OK`（含 `--he` 负例与 §9.9 码表逐字比对） |
| `15a` | R3 验收 #2 定向 5 组 | `py -X utf8 -m unittest tests.test_supervisor_budget tests.test_agents_config tests.test_gate_decoupling tests.test_drawing_codes_have_fix tests.test_codes_have_fix` | `0` | `dispatch/DRW-0025/T01/run/15-targeted.out` | `Ran 36 tests in 3.656s — OK` |
| `15b` | R3 验收 #3 架构检查 | `py -X utf8 -m codist.arch check arch/ARCH-0001.md` | `0` | `dispatch/DRW-0025/T01/run/15-arch-check.out` | `W_ARCH_BUDGET_UNCALIBRATED /drivers/7/calibrated: 预算尚未校准`；**无** `W_ARCH_PLANNED_MATERIALIZED` |

## 独立评审历程（与落盘文件逐字一致）

| 轮次 | 评审文件 | verdict | P0 | P1 | P2 | P3 | 备注 |
|---|---|---|---:|---:|---:|---:|---|
| r1 | `dispatch/DRW-0025/T01/codex-r1.md` | `fail` | 0 | 1 | 3 | 0 | 首轮实现评审 |
| r2 | `dispatch/DRW-0025/T01/codex-r2.md` / `codex-r2.json` | `fail` | 0 | 0 | 2 | 0 | 复核 r1 修复 |
| r3 | `dispatch/DRW-0025/T01/codex-r3.md` / `codex-r3.json` | `pass` | 0 | 0 | 0 | 0 | 阶段通过 |
| r4 | `dispatch/DRW-0025/T01/codex-r4.md` / `codex-r4.json` | `fail` | 0 | 0 | 2 | 0 | 追加项复审 |
| r5 | `dispatch/DRW-0025/T01/codex-r5.md` / `codex-r5.json` | `fail` | 0 | 0 | 2 | 0 | CLI 帮助路径复审 |
| r6 | `dispatch/DRW-0025/T01/codex-r6.md` / `codex-r6.json` | `pass` | 0 | 0 | 0 | 0 | CLI 帮助路径通过 |
| r7 | `dispatch/DRW-0025/T01/codex-r7.md` / `codex-r7.json` | `fail` | 0 | 0 | 2 | 0 | 检出 `_Parser` 缩写与 `E_SUPERVISOR_BUDGET_ACTION` fix 反向，触发 R3 |
| **r8** | **`dispatch/DRW-0025/T01/codex-r8.md` / `codex-r8.json`** | **`pass`** | **0** | **0** | **0** | **0** | **R3 两条 P2 清零复审通过，全部 7 份收据 SHA-256 核对一致** |

## 已知残留（按督导裁定 R3 保留）

1. **图纸 T06 共享测试文件的 9 条 `E_CREATED_COVERAGE`**：`tests/test_supervisor_budget.py` 由 T01 创建、T06 复用追加 `SoftBudget.*` 用例，T01 阶段尚未落盘的 T06 方法对应的 9 条 `E_CREATED_COVERAGE` 属既定跨任务共享测试文件残留，待 T06 交付时自然清零。
2. **`test_agents_config` 的宿主隔离修复**：`tests/test_agents_config.py` 中隔离 Windows `%TEMP% ⊂ $HOME` 宿主机 `.git`/`.codist` 探测的修复已落在工作树（见 `dispatch/DRW-0025/T01FIX/blocked.md`），本轮 R3 未触碰该文件，由督导统一验收与提交。
3. **全量套件与 12 道门由督导跑**：本轮 R3 按授权仅执行 T01 五条验收命令、定向 5 组测试（`Ran 36 tests in 3.656s — OK`）与 `codist.arch check arch/ARCH-0001.md`；整仓 `unittest discover -s tests -t .` 与 12 道收口门禁由督导统一运行。
