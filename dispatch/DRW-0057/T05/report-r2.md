STATUS: ready

# DRW-0057 rev4 / T05 重跑施工回执（r2：`Ledger.append` 去墙钟 + AC-219/c2 切入口）

结论：**已完成 T05 r2 全部目标**（`Ledger.append` 显式 `at` 路径去墙钟、AC-219/c2 夹具切换至 `activation.activate` 入口、保留并加强三条回归钉），未越出写集、未动禁区。

- **核心门禁全绿**：C-18（`tests.test_m10_rituals`，11/11）、C-19（`tests.test_m10_repair` + `tests.test_gate_decoupling`，11/11）、`tests.test_m10_grant` + `tests.test_m10_close_basis`（27/27，上一轮 29 failures / 1 error 全部清零）、`tests.test_m10_tolerance`（3/3）、`drawing check --stage list`（`pass`）、`arch check`（exit 0）、`codist.test_isolation` 门（14/14）全部退出 `0`。
- **存量说明（写集外）**：组合命令 #3 中的 `tests.test_plan_segments` 有 10/11 通过、1 条存量失败（`test_current_segment_references_have_explicit_repository_allowlist`）：仓库内尚余 43 处未登记 `current.jsonl` 引用，全部分布在 T05 写集外 11 个文件（与 r1 `blocked.md:12` 一致），**T05 写集内 0 条**；相关 11 文件与 `tests/test_plan_segments.py` 均不在 T05 写集且属“不许动”清单，未擅改（明细见 §2 与 §5）。
- **独立评审**：`gpt-6.2-astra` 结论 `VERDICT: pass`（`P0=0 P1=0 P2=0 P3=0`）。

## 1. 三条交付对照（改在哪一行 → 为什么满足既有契约 → 哪条用例杀死变异）

### 1.1 `append` 去墙钟（D-17：`src/codist/ledger_store.py`）

- **改在哪一行**：`src/codist/ledger_store.py:221-226`（从 408 行降至 407 行，净变化 `-1 ≤ 0`）：
  - 删除 `instant - clock.utc_now() > FUTURE_AT_TOLERANCE` 未来容差判定，改为仅校验 `datetime.fromisoformat(at).utcoffset() is None`；
  - 捕获 `(TypeError, ValueError)`，抛出 `LedgerError("at must be ISO-8601 with a time zone offset", code=flow_model.FIELD_OUT_OF_RANGE)`，移除已过时的 `"future tolerance is 5s"` 文案；
  - `FUTURE_AT_TOLERANCE = timedelta(seconds=5)`（`:27`）原样保留供 `activation.py` 消费；`at is None` 分支（`:240`）仍走 `utc_now_ms()`；事件闭集（`:227-235`）、`_record_denial`、payload 校验、哈希链与段轮转未动。
- **为什么满足既有契约**：
  - 显式 `at` 路径零次调用 `clock.utc_now()` / `utc_now_ms()`，恢复 `tests.test_m10_grant`（历史时间与禁用墙钟夹具）与 `tests.test_m10_close_basis`（未来到期测试夹具）契约；
  - 未来 5 秒容差已由 T08 在 `src/codist/activation.py:81-87`（拿锁与 `store.append` 之前）承担，无守卫真空；
  - `at` 缺失时区偏移或非法 ISO-8601 仍在底舱以 `E_FIELD_OUT_OF_RANGE` 拒绝且文案与实际语义一致。
- **杀死变异的用例**：
  - 若在 `Ledger.append` 显式 `at` 路径重新引入 `clock.utc_now()` / `utc_now_ms()`：`tests.test_m10_repair.Repair.test_append_with_explicit_at_reads_no_wall_clock`（以及 `tests.test_m10_grant`）禁用墙钟即刻打红；
  - 若误删时区偏移校验或保留假话 `"future tolerance"` 文案：`tests.test_m10_repair.Repair.test_append_with_explicit_at_reads_no_wall_clock`（`:46-60`）对无偏移 `at` 断言 `E_FIELD_OUT_OF_RANGE`、文案不含 `future tolerance`、段与 `HEAD.json` 字节不变，立即打红；
  - 若误删 `FUTURE_AT_TOLERANCE` 或破坏入口容差拒绝：`tests.test_m10_tolerance`、`tests.test_m10_rituals.Rituals.test_future_event_rejected`、`tests.test_m10_repair.Repair.test_future_at_rejected_with_field_out_of_range` 均打红。

### 1.2 AC-219/c2 夹具走入口（D-20：`tests/test_m10_rituals.py`）

- **改在哪一行**：`tests/test_m10_rituals.py:17`（导入 `activation`）、`:115-148`（改写 `Rituals.test_future_event_rejected`，总行数 360 → 378）。
- **为什么满足既有契约**：
  - 在隔离根先注册三个独立版本 `DRW-9002` rev 1/2/3（避免 rev 复用的幂等短路）；
  - 禁用 `clock.utc_now`（确保走注入时钟 `now=lambda: now`），通过真实入口 `activation.activate(...)` 验证：
    - 容差内（`now + 5s - 1µs`，rev 1）与等值边界（`now + 5s`，rev 2）均成功追加 `drawing.activated` 并核对 `at`；
    - 越界（`now + 5s + 1µs`，rev 3）抛出 `activation.ActivationError`，断言 `code == "E_FIELD_OUT_OF_RANGE"`、文案含 `"future tolerance"`，且 `current.jsonl`、`HEAD.json` 与整个临时根快照 `self.snapshot()` 逐字节不变；
  - 随后将 `clock.utc_now` 拨回 `now - timedelta(days=1)` 调用 `self.store.verify()`，断言账本完整且事件数为 `5`（3 条注册 + 2 条激活）。原有断言一条未少。
- **杀死变异的用例**：
  - 若入口把 `>` 改成 `>=`（误拒边界）或放行 `+1µs` 越界：`Rituals.test_future_event_rejected`（`:134-146`）必红；
  - 若入口越界拒绝前已落盘或改动 `HEAD.json`：`:144-146` 逐字节快照对比必红；
  - 若入口忽略注入 `now` 偷读 `clock.utc_now()`：`:132` 的 `AssertionError("unexpected wall clock")` 必红；
  - 若历史回放 `verify()` 重判未来时间：`:147-148` 必红。

### 1.3 三条回归钉（D-21：`tests/test_m10_repair.py`；附 D-18 / D-19 核对）

- **改在哪一行**：`tests/test_m10_repair.py:38-60`（总行数 67 → 80；三条既有测试方法名与全部既有断言一字未删，在 `test_append_with_explicit_at_reads_no_wall_clock` 末尾增补 `:44-60` 无偏移 `at` 反例断言）：
  1. `test_no_raw_ledger_literal_in_drawing_rituals`（`:31-36`）：AST 检查 `src/codist/drawing_rituals.py` 不得出现 `ledger_store.CURRENT_SEGMENT` 对应裸字面量；
  2. `test_append_with_explicit_at_reads_no_wall_clock`（`:38-60`）：禁用 `clock.utc_now` 与 `ledger_store.utc_now_ms`，验证显式 `at` 正常写入可验读，且无偏移 `at` 以 `E_FIELD_OUT_OF_RANGE` 拒绝、文案不含 `future tolerance`、段与 `HEAD.json` 字节不变；
  3. `test_future_at_rejected_with_field_out_of_range`（`:62-80`）：走真实 CLI `dispatch.main(["activate", ...])`，断言超出 5s + 1µs 时退出 `2`、stderr 以 `E_FIELD_OUT_OF_RANGE:` 开头且含 `future tolerance`、段与 `HEAD.json` 字节不变。
- **D-18 / D-19 核对**：`src/codist/drawing_rituals.py`（r1 已改为 `CURRENT_SEGMENT`，228 行）与 `tests/test_gate_decoupling.py`（T08 已恢复两份冻结摘要，916 行）均全绿，r2 未改动。
- **杀死变异的用例**：
  - 在 `drawing_rituals.py` 回填 `"current.jsonl"` 字面量 → `test_no_raw_ledger_literal_in_drawing_rituals` 必红；
  - 在 `Ledger.append` 恢复墙钟读取、删去偏移校验或留存 `"future tolerance"` 假文案 → `test_append_with_explicit_at_reads_no_wall_clock` 必红；
  - 破坏 `dispatch activate` 到 `activation.activate` 的容差接线 → `test_future_at_rejected_with_field_out_of_range` 必红。

## 2. 自证命令与退出码

Python 解释器：`py -X utf8`（CPython 3.12.9）。说明：仓库根存在未跟踪目录 `codist/`，统一设 `$env:PYTHONPATH='src'` 指向真实源码包。

| # | 验证项 | 命令 | 退出码 | 结果摘要 |
|---|---|---|---:|---|
| 1 | C-18（AC-219/c1–c5） | `$env:PYTHONPATH='src'; py -X utf8 -m unittest tests.test_m10_rituals` | `0` | `Ran 11 tests in 1.247s — OK` |
| 2 | C-19（三条回归钉 + 码表门） | `$env:PYTHONPATH='src'; py -X utf8 -m unittest tests.test_m10_repair tests.test_gate_decoupling` | `0` | `Ran 11 tests in 1.803s — OK` |
| 3 | 搬家回归组合 | `$env:PYTHONPATH='src'; py -X utf8 -m unittest tests.test_m10_grant tests.test_m10_close_basis tests.test_plan_segments` | `1` | `Ran 38 tests in 5.835s — FAILED (failures=1)`：仅 `test_plan_segments` 的 `test_current_segment_references_have_explicit_repository_allowlist` 存量失败（写集外 11 文件共 43 处，T05 写集 0 处） |
| 3a | 搬家回归（拆分核实） | `$env:PYTHONPATH='src'; py -X utf8 -m unittest tests.test_m10_grant tests.test_m10_close_basis` | `0` | `Ran 27 tests in 4.338s — OK`（r1 的 20 grant + 7 close-basis 失败全部清零） |
| 4 | T08 入口容差钉 | `$env:PYTHONPATH='src'; py -X utf8 -m unittest tests.test_m10_tolerance` | `0` | `Ran 3 tests in 0.181s — OK` |
| 5 | 图纸检查 | `$env:PYTHONPATH='src'; py -X utf8 -m codist.drawing check drawings/DRW-0057.md --root . --stage list` | `0` | `pass` |
| 6 | 架构检查 | `$env:PYTHONPATH='src'; py -X utf8 -m codist.arch check arch/ARCH-0001.md` | `0` | 仅既有告警（3 条 `W_ARCH_PLANNED_MATERIALIZED` + 1 条 `W_ARCH_BUDGET_UNCALIBRATED`），零阻断 finding |
| 7 | 测试隔离门实跑 | 经 `codist.test_isolation.command` 运行 `unittest tests.test_m10_repair tests.test_m10_rituals` | `0` | `Ran 14 tests in 2.237s — OK` |

### 附：`test_plan_segments` 存量 43 条分布（全在 T05 写集外）

- `src/codist/supervisor.py`（1）、`src/codist/supervisor_adhoc.py`（1）、`src/codist/supervisor_authority.py`（4）、`src/codist/supervisor_converge.py`（1）、`src/codist/supervisor_preview.py`（2）
- `tests/test_m10_provisional.py`（4）、`tests/test_m10_runtime.py`（1）、`tests/test_supervisor_adhoc.py`（2）、`tests/test_supervisor_authority.py`（4）、`tests/test_supervisor_judge.py`（3）、`tests/test_supervisor_preview.py`（20）
- 合计 11 文件 43 条；T05 写集 5 文件内 **0 条**。

## 3. 独立评审结果

- 评审提示：`dispatch/DRW-0057/T05/review-task-r2.md`
- 评审命令：`py -X utf8 scripts/review.py --prompt-file dispatch/DRW-0057/T05/review-task-r2.md --out dispatch/DRW-0057/T05/astra-r2.md --model gpt-6.2-astra --effort high --retries 2 --timeout 240` → 退出 `0`（attempt 1/2，144s，2270 bytes）
- 评审报告：`dispatch/DRW-0057/T05/astra-r2.md`
- 结论：`VERDICT: pass`，`COUNTS: P0=0 P1=0 P2=0 P3=0`

## 4. 文件行数表（T05 写集 5 文件）

| 文件 | r2 修改前 | r2 修改后 | 净变化 | 合同限额 |
|---|---:|---:|---:|---|
| `src/codist/ledger_store.py` | 408 | 407 | -1 | 净变化 ≤ 0（达标；锚点 413） |
| `src/codist/drawing_rituals.py` | 228 | 228 | 0 | r2 未动，净变化 ≤ 0（达标） |
| `tests/test_m10_rituals.py` | 360 | 378 | +18 | 测试不限行 |
| `tests/test_m10_repair.py` | 67 | 80 | +13 | 测试不限行 |
| `tests/test_gate_decoupling.py` | 916 | 916 | 0 | r2 未动，基线常量未改 |

## 5. 未做的事与边界说明

- **未处理 `test_plan_segments` 的 43 条存量白名单引用**：卡在 **T05 逐文件写集边界**（`drawings/DRW-0057.md` T05 `declarations.writes` 与本班“不许动”清单）—— `tests/test_plan_segments.py` 及上述 11 个文件均禁止 T05 修改，需由督导另行安排写权或登记白名单。
- **未改动任何写集外或禁区文件**：未动 `src/codist/activation.py`、`tests/test_m10_tolerance.py`、`src/codist/codes.py`、`docs/`、`tests/test_m10_grant.py`、`tests/test_m10_close_basis.py`、`tests/test_plan_segments.py`、真实账本、图纸、ARCH、`reviews/`。
- **未跑全量测试套件、未写 Git、未写账本、未注册**。
