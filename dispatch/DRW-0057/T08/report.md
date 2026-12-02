STATUS: ready

# DRW-0057 rev4 / T08 施工回执（repair：补齐 T05 缺写权）

结论：**已完成 T08 全部 5 项交付物（D-35..D-39）**，未越界、未动 T05 写集与保护区。C-31、C-32、码表一致性、`drawing check --stage list`、`arch check` 全部退出 0；基线对照与改动前逐项一致、无新增红项；独立评审 `gpt-6.2-astra` 结论 `VERDICT: pass`（`P0=0 P1=0 P2=0 P3=1`）。

## 1. 四条交付对照（改在哪一行 → 为什么满足契约 → 杀死什么变异）

### 1.1 入口守卫（D-35：`src/codist/activation.py`）

- **改动位置**：`src/codist/activation.py:5-11`（导入 `Callable`、`clock`、`FUTURE_AT_TOLERANCE`）、`:64-87`（`activate()` 增加可选 `now: Callable[[], datetime] | None = None`，在 `timestamp.tzinfo`/`utcoffset()` 校验后、拿锁与 `store.append` 之前，以 `current = clock.utc_now() if now is None else now()` 比较 `timestamp - current > FUTURE_AT_TOLERANCE`，捕获 `OverflowError`，越界抛 `ActivationError("E_FIELD_OUT_OF_RANGE", f"at exceeds future tolerance ({FUTURE_AT_TOLERANCE.total_seconds():g}s)")`）。
- **为什么满足契约**：
  - 严格 `>` 比较使容差内与等值边界（`== 5s`，含非 UTC 时区如 `+08:00`）可写，超出 1 微秒即拒绝且文案含 `future tolerance`；
  - 判定在 `store.locked()` 和 `store.append()` 之前执行，拒绝时不追加任何事件（`current.jsonl` 与 `HEAD.json` 逐字节不变）；
  - 缺时区仍抛 `ActivationError("E_FIELD_OUT_OF_RANGE", "at must be ISO-8601 with a time zone")`；
  - 未注册拒绝、未授权 role 经 `store.append` 记 `capability.denied`、幂等重复激活返回原事件以及 `store.append` 调用参数均保持不变；净增 +8 行（上限 ≤ 12）。
- **杀死变异的用例**：
  - 删掉入口守卫或改成永不拒绝：`tests.test_m10_tolerance.Tolerance.test_beyond_tolerance_rejected` 在禁用 `clock.utc_now`、`Ledger.locked`、`Ledger.append` 下直接断言 `ActivationError("E_FIELD_OUT_OF_RANGE", ... "future tolerance" ...)`，旧 `Ledger.append` 守卫无法代答，必红；
  - 把 `>` 改成 `>=`（误拒边界）：`test_within_tolerance_writes` 与 `test_exact_boundary_with_offset_writes` 均在等值边界写入并断言返回 0 与落盘可验读，必红；
  - 放宽缺时区检查：`test_beyond_tolerance_rejected` 尾段对无偏移 `at` 断言返回 2 且字节不变，必红。

### 1.2 码表登记（D-36：`src/codist/codes.py`；D-37：`docs/DRAWING-CODES.md`）

- **改动位置**：
  - `src/codist/codes.py:276-279`：在 `OTHER_CODES` 末尾新增 `E_TEST_ISOLATION`（`group="9.11 测试隔离"`、`owner="T02"`、`fix="将测试对真实 ledger/ 或 drawings/ 的读写迁到隔离临时根，或改用允许的 Python 选项重跑 unittest；不要用 skip 绕过隔离门"`）；`E_CONFIG`（`:272-275`）一字未动。
  - `docs/DRAWING-CODES.md:627`：同表补 1 行 `E_TEST_ISOLATION`，四列字段与 `codes.py` 逐字一致；`E_CONFIG`（`:626`）一字未动。
- **为什么满足契约**：`E_TEST_ISOLATION` 与发射点 `src/codist/test_isolation.py:16`（`DENIED = "E_TEST_ISOLATION"`）一致，自动汇入 `code_registry.KNOWN_REJECT_CODES` 与 `drawing_codes.terminal_rows()`，文档与代码单一事实对齐（R4）。
- **杀死变异的用例**：
  - 漏写或拼错 `docs/DRAWING-CODES.md` 的任一列：`tests.test_drawing_codes_have_fix.DrawingCodesHaveFixTest.test_document_is_a_projection_of_the_constants` 逐字段比对 `terminal_rows()` 与文档表，必红；
  - 只改测试不改生产码表：`tests.test_gate_decoupling.LegacyAndPlanned.test_c4` 断言 `added_codes <= code_registry.KNOWN_REJECT_CODES`，必红。

### 1.3 摘要恢复（D-39：`tests/test_gate_decoupling.py`）

- **改动位置**：`tests/test_gate_decoupling.py:128-129`（保留 `M10_TEST_ISOLATION_CODES = frozenset({"E_TEST_ISOLATION"})`，新增 `M10_CONFIG_CODES = frozenset({"E_CONFIG"})`）、`:878-883`（两者并入 `added_codes`，并同时从 `other_sorted` 扣除）。
- **为什么满足契约**：`PRE_T1_KNOWN_COUNT`（275）、`PRE_T1_KNOWN_DIGEST`、`PRE_T1_OTHER_COUNT`（51）、`PRE_T1_OTHER_DIGEST` 及所有历史码集合（`T1_NEW_CODES`、`T0_M7B_CODES`、`M8_REPORT_CODES`、`M8_OTHER_ADDITIONS`、`M9_SUPERVISOR_CODES`、`M9_PRE_DOCUMENTED_CODES`）一字未改，两份冻结摘要与计数全部恢复成立。
- **杀死变异的用例**：`tests.test_gate_decoupling.LegacyAndPlanned.test_c4` —— 漏扣任一增量码、少登记任一新码或误删任意既有码，都会立即触发计数或 SHA-256 摘要不匹配而变红。

### 1.4 回归钉（D-38：`tests/test_m10_tolerance.py`）

- **改动位置**：新建 `tests/test_m10_tolerance.py:1-143`，定义 `class Tolerance(unittest.TestCase)`，提供 W-08 指向的 `test_within_tolerance_writes`（`:53-76`）与 `test_beyond_tolerance_rejected`（`:98-139`），以及 `test_exact_boundary_with_offset_writes`（`:78-96`）。
- **为什么满足契约**：全程在 `TemporaryDirectory` 隔离根运行，`setUp` 注入 `clock.utc_now` 与 `clock.now_ms`，不读墙钟、不读真实账本/图纸、不写工作树、无 `skip` / `expectedFailure`；并通过 `codist.test_isolation.command` 实跑验证（exit 0）。
- **杀死变异的用例**：
  - 若 `activation.activate` 删掉锁前校验而依赖旧 `Ledger.append`：`test_beyond_tolerance_rejected`（`:113-126`）在锁和追加均设为抛 `AssertionError` 时直接调用 `activation.activate(..., now=lambda: self.now)` 并断言 `ActivationError`，立即杀死该变异；
  - 若 `dispatch activate` CLI 入口不再拒绝越界或改变了段/HEAD 字节：`test_beyond_tolerance_rejected`（`:104-110`）走真实 `dispatch.main(["activate", ...])` 断言退出 2、stderr 前缀 `E_FIELD_OUT_OF_RANGE:`、含 `future tolerance`、段与 `HEAD.json` 逐字节不变。

## 2. 自证命令与退出码

Python 解释器：`py -X utf8`（CPython 3.12.9）。说明：仓库根存在未跟踪的空/遗留目录 `codist/`，在未设 `PYTHONPATH=src` 时会遮蔽 `src/codist`（该目录不在 T08 写集，未动）；`drawing check` 与 `arch check` 均以 `$env:PYTHONPATH='src'` 执行真实源码包。

| # | 验证项 | 命令 | 退出码 | 结果摘要 |
|---|---|---|---|---|
| 1 | C-31（AC-219/c1–c5 + 入口容差） | `py -X utf8 -m unittest tests.test_m10_tolerance tests.test_m10_rituals` | `0` | `Ran 14 tests in 1.202s — OK` |
| 2 | C-32（冻结摘要恢复） | `py -X utf8 -m unittest tests.test_gate_decoupling` | `0` | `Ran 8 tests in 1.755s — OK` |
| 3 | 码表与文档一致性 | `py -X utf8 -m unittest tests.test_drawing_codes_have_fix` | `0` | `Ran 13 tests in 0.959s — OK` |
| 4a | `tests.test_public_codes` | （文件不存在，跳过） | — | 仓库中无 `tests/test_public_codes.py` |
| 4b | `tests.test_code_capability_trace` | `py -X utf8 -m unittest tests.test_code_capability_trace` | `1`（既有基线） | 改前/改后均为 18 tests 中相同 5 failures（均为 M10 既有 CLI 能力基线漂移；`enumerate_inventory()` 不扫 `OTHER_CODES`，零新增失败） |
| 5 | 图纸检查 | `$env:PYTHONPATH='src'; py -X utf8 -m codist.drawing check drawings/DRW-0057.md --root . --stage list` | `0` | `pass` |
| 6 | 架构检查 | `$env:PYTHONPATH='src'; py -X utf8 -m codist.arch check arch/ARCH-0001.md` | `0` | 仅既有告警（3 条 `W_ARCH_PLANNED_MATERIALIZED` + 1 条 `W_ARCH_BUDGET_UNCALIBRATED`），零阻断 finding |
| 7 | 测试隔离门实跑 | 经 `codist.test_isolation.command` 运行 `unittest tests.test_m10_tolerance` | `0` | `Ran 3 tests in 0.167s — OK` |

### 基线对照表（不许更红：`tests.test_m10_repair tests.test_m10_grant tests.test_m10_close_basis`）

| 阶段 | 命令 | 退出码 | 结果摘要 |
|---|---|---|---|
| T08 改动前 | `py -X utf8 -m unittest tests.test_m10_repair tests.test_m10_grant tests.test_m10_close_basis` | `1` | `Ran 30 tests — FAILED (failures=29, errors=1)`：`F..FFFFFFFFFFFFFFFFFFFFF.FFFFFFF...E...`（全部为 `ledger_store.append` 仍读墙钟导致的既有红项：T05 `test_append_with_explicit_at_reads_no_wall_clock`、grant 墙钟夹具、`close_basis` `invalid='future'`） |
| T08 改动后 | `py -X utf8 -m unittest tests.test_m10_repair tests.test_m10_grant tests.test_m10_close_basis` | `1` | `Ran 30 tests — FAILED (failures=29, errors=1)`：`F..FFFFFFFFFFFFFFFFFFFFF.FFFFFFF...E...` — **逐项完全一致，零新增红项** |

## 3. 独立评审结果

- 评审提示：`dispatch/DRW-0057/T08/review-task.md`
- 评审命令：`py -X utf8 scripts/review.py --prompt-file dispatch/DRW-0057/T08/review-task.md --out dispatch/DRW-0057/T08/astra.md --model gpt-6.2-astra --effort high --retries 2 --timeout 240` → 退出 `0`（attempt 1/2，175s，2382 bytes）
- 评审报告：`dispatch/DRW-0057/T08/astra.md`
- 结论：`VERDICT: pass`，`COUNTS: P0=0 P1=0 P2=0 P3=1`
  - P3 记录（不阻断放行，已保留评审原件未改代码）：`tests/test_m10_tolerance.py:109` CLI 越界子用例未同时禁用 `Ledger.locked`/`Ledger.append`（直接调用路径 `:113-126` 已禁用并杀死删除入口守卫变异；后续 T05 移除 `Ledger.append` 旧守卫后，CLI 路径亦无旧守卫可回退）。

## 4. 文件行数表（仅 T08 写集内 5 个文件）

| 文件 | T08 前行数 | T08 后行数 | 净变化 | 合同限额 |
|---|---:|---:|---:|---|
| `src/codist/activation.py` | 95 | 103 | +8 | 净增 ≤ 12 行（达标） |
| `src/codist/codes.py` | 276 | 280 | +4（+1 码） | 净增 1 条码（达标） |
| `docs/DRAWING-CODES.md` | 629 | 630 | +1 | 净增 1 行（达标） |
| `tests/test_gate_decoupling.py` | 915 | 916 | +1 | 仅登记两项 M10 增量，基线未动（达标） |
| `tests/test_m10_tolerance.py` | 0（新建） | 143 | +143 | 新建离线回归钉（达标） |

## 5. 未做的事（均属写集外 / 非本任务范围）

- 未改动 T05 写集：`src/codist/ledger_store.py`、`src/codist/drawing_rituals.py`、`tests/test_m10_repair.py`、`tests/test_m10_rituals.py`（`Ledger.append` 侧去墙钟收尾仍由 T05 重跑完成）。
- 未改动冻结测试与其它文件：`tests/test_m10_grant.py`、`tests/test_m10_close_basis.py`、`tests/test_plan_segments.py`、`src/codist/test_isolation.py`、真实账本、图纸、ARCH、`reviews/`、仓库根未跟踪 `codist/` 目录。
- 未跑全量测试套件、未写 Git、未写账本、未注册。
