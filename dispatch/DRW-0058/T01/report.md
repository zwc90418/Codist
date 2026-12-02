STATUS: done

# DRW-0058 / T01 修复回执（按独立调查裁定撤采集、修历史坐标与两栏规则）

**结论：已完成按 `dispatch/M10/investigation-gate-consistency.md` 的全部修复，独立只读复审 R18（`gpt-6.2-astra` → `dispatch/DRW-0058/T01/astra-r18.md`）获 `verdict: pass`（`P0=0, P1=0, P2=0, P3=0`）；C-01/C-02、四组回归、`codist.arch check`、`git diff --check` 全部退出 0，六生产文件均在行限内。**

---

## 1. 删了什么、留了什么

### 已删除
- `src/codist/closure.py`：撤掉 `_run_command` 中用于采集测试 ID 的 `tempfile.TemporaryDirectory(prefix="codist-ut-")`、`CODIST_UNITTEST_RECORD`、`-c closure_policy.UNITTEST_RUN_SCRIPT` 包装替换与 `parse_collected_test_record` / `collected_test_ids` / `collected_test_ids_partial` 回读，恢复原生 `-m unittest` 收口路径（既有隔离、超时、退出码、收据保持不变）；同时将 `drawing_schema.drawing_hash(block)` 提至任务循环外每图仅算一次（R15 P3-1）。
- `src/codist/closure_policy.py`：删除 `import json`、`UNITTEST_RUN_SCRIPT`、`_valid_test_tag`、`_valid_collected_ids`、`parse_collected_test_record`、`parse_collected_test_ids`、`_legacy_broad_green_pair`；**未**改用模块名包含猜测。
- `tests/test_m10_gate_consistency.py`：删除仅检查包装器内部 tag/记录格式/`FunctionTestCase` 重绑与闭包/类级 monkeypatch/`argv[0]` 包装等价性等实现耦合断言，删除用 `python -c pass` 当两栏差异正例的假绿夹具。

### 已保留与加固
- **A1（受理钉 `basis`）**：保留 `build_acceptance_basis`、`validate_acceptance_basis`、`acceptance_basis_violations`、`task_accepted_payload`、`extract_red_refs`、`latest_validated_drawing`、`resolve_acceptance_basis` 以及 `ledger_shapes.py`（加性 `basis=dict`）、`ledger_core.py`（`validate_payload` 委托校验，`E_LEDGER_SCHEMA` vs 顶层缺键 `E_SEGMENT_TAMPERED`）、`submit.py`（`accept_code` / `accepted_task_payload` 薄接线）。
- **A2（双策略两栏分发）**：保留 `resolve_policy`（未知策略值报 `E_FIELD_OUT_OF_RANGE`）、`evaluate_two_columns`（直传非空 `basis` 复用六键校验，缺 `policy_id` 或非 dict 报 `E_LEDGER_SCHEMA`，保留合法历史无依据值 `None`）、`format_two_columns`、`closure_model.l1_closure` 唯一 L1 权威、既有三栏与 `legacy_evidence_digest`；未提前拆 `plan_inputs.apply_replay_basis`（归 T02）。
- **C-01 / C-02 业务断言**：保留 `test_acceptance_pins_basis` 与 `test_closure_two_columns` 方法名及全部业务断言（真实入口、未知策略、未受理、跨版、永久负例、不可达 AC、旧三栏、旧摘要核对、JSON/文本输出），并以黑盒方式保留「不相干绿与今日宽套件不得让历史栏通过」「零用例发现保持原生退出码 5、不得被包装成绿」。

---

## 2. seq 338 回归证据（`extract_task_bases` 坐标规范化与归属校验）

- 实现：`src/codist/closure_policy.py`（`_DRW_ID`/`_TASK_ID`/`_QUAL_TASK`、`_drawing_id`、`_split_task_coord`、`_accepted_task_key`、`extract_task_bases`）严格校验裸号（`T\d+`）与全号（`DRW-\d+/T\d+`），不做空白修剪；核对 `payload.task_id`/`payload.drawing_id` 与 `object.{kind,id,rev,revision}` 归属一致且 `object.rev` 与 `basis.drawing_rev` 不冲突；非空 `basis` 先过六键校验，任何冲突、畸形坐标、无归属或畸形 `basis` 一律不入表。
- 真账本离线核验（只读，未改账本）：对 `ledger/current.jsonl` 截断到 seq 338 提取得到 `{'DRW-0023/T01': None}`；全量 99 条 `task.accepted` 提取 80 个任务键，**0 条双图号**。
- 离线回归测试（`tests/test_m10_gate_consistency.py:534-627`）：
  - 复现 seq 338（`object.id="DRW-0023/T01"` + `payload.drawing_id="DRW-0023"` + `payload.task_id="DRW-0023/T01"`）→ 归一为 `DRW-0023/T01` 且在 `evaluate_two_columns` 中识别为已受理（`accepted=True, ok=True`），不产生 `DRW-0023/DRW-0023/T01`。
  - 同步覆盖裸号（seq 344）、全号 object+裸 payload（seq 351）、无 `drawing_id` 全号；以及 11 类反例（`drawing_id`/`task_id` 冲突、`object.id` 与 `drawing_id`/`task_id` 冲突、非 task/drawing kind、双图号畸形串、无归属裸号、`object.rev` 与 `basis.drawing_rev` 冲突、缺键 `basis`、`T14 ` 尾空白、`DRW-0023/..`）与真正未受理任务（`T98`），即使纯绿步也全部落入 `unaccepted_tasks`。

---

## 3. `evaluate_red_flip` 历史栏新规则

1. **永久负例优先拒绝**：凡声明 `expect_code`，两栏一律先报缺口（即使同任务存在同命令绿步或匹配的 `legacy@1` 受理依据）。
2. **红步必须具干净退出 0 执行记录**：要求 `actual` 为整数 `0` 且 `task_results` 中真实存在该红步的干净退出 0 记录（非 `assertions_compromised` / `isolation_violation` / `self_skipped`）；缺失执行记录或结果受损一律报缺口。
3. **当前栏（`gate-consistency@2`）与同命令配对**：保持既有同任务同命令绿步配对（含 T01 尚未退役的 `C-01.basis`），同时校验配对绿步亦具备干净退出 0 记录；命中时返回 `red_control_flipped=True, pair_id=<pid>`。无同命令配对时当前栏报缺口。
4. **历史栏（`legacy@1`）历史受理依据说明**：无同命令配对时，仅当 `_historical_basis_evidence` 同时满足：① 完整合法的 6 键 `basis`；② `basis["policy_id"] == "legacy@1"`；③ `drawing_rev` 与 `drawing_hash` 与当前图纸精确一致；④ `ev_id in basis["red_refs"]`；⑤ 红步本身具干净退出 0 记录，才返回 `gap=False, red_control_flipped=False, pair_id=None` 与显式 `historical_basis{policy_id, drawing_rev, drawing_hash, dispatch_id, receipt_sha256, red_ref}`（归入 `historical["historical_basis_matches"]`，**绝不进入 `red_control_flipped`、不授予「已配对」**）。
5. **一律拒放行**：无 `basis` 老任务的宽套件或今日套件包含关系、单有 `red_refs` 或缺键 `basis`、任意无关绿步（如 `python -c pass`）、跨版/哈希变化、缺失执行记录或受损红/绿步，均按 fail-closed 报缺口（或于直调 `evaluate_two_columns` 报 `E_LEDGER_SCHEMA`）。

---

## 4. 实测行数

| 文件 | `splitlines()`（ARCH 棘轮口径） | `(Get-Content).Count` | 本任务上限 |
| --- | ---: | ---: | ---: |
| `src/codist/closure_policy.py` | **400** | 395 | ≤400 |
| `src/codist/closure.py` | **1503** | 1481 | ≤1513 |
| `src/codist/closure_model.py` | **922** | — | ≤933（图上限 ≤936） |
| `src/codist/ledger_core.py` | **1106** | — | ≤1106 |
| `src/codist/submit.py` | **719** | — | ≤720（图上限 ≤726） |
| `src/codist/ledger_shapes.py` | **605** | — | ≤605 |
| `tests/test_m10_gate_consistency.py` | **949** | — | 不限 |

---

## 5. 自证命令、退出码与关键输出

```text
$env:PYTHONPATH=(Resolve-Path src).Path

1) py -X utf8 -m unittest -v tests.test_m10_gate_consistency
   -> Ran 2 tests in 3.821s | OK | exit=0
   (test_acceptance_pins_basis: ok; test_closure_two_columns: ok)

2) py -X utf8 -m unittest tests.test_closure_replay_basis
   -> Ran 11 tests in 0.033s | OK | exit=0

3) py -X utf8 -m unittest tests.test_closure_idempotent
   -> Ran 20 tests in 1.599s | OK | exit=0

4) py -X utf8 -m unittest tests.test_event_payload_shapes
   -> Ran 23 tests in 0.502s | OK | exit=0

5) py -X utf8 -m unittest tests.test_submit_review_report
   -> Ran 14 tests in 15.676s | OK | exit=0

6) py -X utf8 -m codist.closure check --milestone M10B --now 2026-12-02T09:40:00+08:00
   -> exit=2（施工期预期 >0：4 条 E_REVIEW_DEBT_COVERAGE，对应 DRW-0056/0058/0059/0060 尚未入债务清单/未登记评审）

7) py -X utf8 -m codist.arch check arch/ARCH-0001.md --root .
   -> exit=0（arch.line_limit: 400；仅并行图 planned 施工期告警与预算未校准告警，T01 写集 0 错 0 告警）

8) git diff --check
   -> exit=0（无输出）
```

独立复审记录（`gpt-6.2-astra`）：
- R15（`dispatch/DRW-0058/T01/astra-r15.md`）：`verdict: fail`（P2=4, P3=2）→ 全部修复
- R16（`dispatch/DRW-0058/T01/astra-r16.md`）：`verdict: fail`（P2=1, P3=0）→ 修复 `evaluate_two_columns` 直传非空 `basis` 六键校验
- R17（`dispatch/DRW-0058/T01/astra-r17.md`）：`verdict: fail`（P2=0, P3=1）→ 区分 `policy_id` 键缺失/非 dict 报 `E_LEDGER_SCHEMA` 与值未知报 `E_FIELD_OUT_OF_RANGE`
- R18（`dispatch/DRW-0058/T01/astra-r18.md`）：**`verdict: pass`（`counts: P0=0, P1=0, P2=0, P3=0`）**

---

## 6. 剩余风险

1. **督导自动落账接线未在 T01 范围内**：`src/codist/supervisor_wake.py` 消费 `accept_code` 返回的 `basis` 并写入 `task.accepted` 已由 `DRW-0058` 明文顺延（严守 `forbidden`），本任务不宣称督导侧端到端自动落账已上线。
2. **c3/c4/c5 归 T02**：当前栏仍保留既有同任务同命令配对与 `plan_inputs.apply_replay_basis`（`C-01.basis`）；窄断言配对单元（c3）、编写期负例阻断（c4）与退役 `replay-basis` 代码（c5）归后续 T02。
3. **历史无 `basis` 老任务的宽套件**：无 `basis` 的历史已受理任务若无同命令配对（且无 `replay-basis` 注入），两栏均如实报缺口，不再靠运行时采集或猜测补造历史通过。
4. **`closure_policy.py` 行数贴顶（400/400）**：已完全满足 R1 上限；T02 按图纸新建独立模块 `src/codist/gate_pairing.py`，不依赖 `closure_policy.py` 增行。
