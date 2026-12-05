STATUS: blocked

# DRW-0057 rev4 / T06 施工阻塞回执（`propose(repair)`）

**结论：`propose(repair)`。T06 前置阻塞，未改源码、未新建测试、不可受理。**

开工前逐项核对 `drawings/DRW-0057.md`（rev4）T06 写集、棘轮锚点与既有回归测试后，确认**在当前写集与行数预算内存在不可绕过的结构冲突**：一旦按 AC-211/c6 在 `ledger_core.EVENT_TYPES` 与 `ledger_shapes.SHAPES` 登记 `evidence.waived`，T06 合同要求「不许红」的 4 个写集外测试文件会立即失败；同时 `arch check` 实测棘轮余量与派工书口径不符（两个核心文件余量为 **0 行**，五文件合计仅 **20 行**）。按硬规矩「超出写集的改动先停下问，不许先改再报」与 `drawings/DRW-0057.md:2200`「任一预算无法满足先停报，不扩大写集或抬锚」，本班零源码改动即停并上交精确缺口清单。

---

## 1. 阻塞项清单（卡在哪个对象的哪条规则）

### 阻塞 A（硬冲突）：登记 `evidence.waived` 必然打红 4 个写集外既有测试

`drawings/DRW-0057.md` rev4 T06 `declarations.writes` 与施工合同 §1 明禁改动其它测试，但合同 §3 第 7 项要求以下回归组合不许红（督导全量套件亦覆盖第 4 项）：

| # | 对象（路径与行号） | 现行硬断言 | 为何与 T06 数学互斥 | 归属 |
|---|---|---|---|---|
| 1 | `tests/test_event_payload_shapes.py:354-357, 365, 374, 378, 384, 393` | `:354` 断言 `set(GOOD) == set(EVENT_TYPES)`；`:365/:374/:384/:393` 遍历 `SHAPES` 索引 `GOOD[name]`；`:378` 硬编码 `code = "E_LEDGER_SCHEMA" if name == "drawing.activated" else "E_SEGMENT_TAMPERED"` | 登记 `evidence.waived` 立即导致 `:354` `AssertionError`、四处 `KeyError: 'evidence.waived'`；且 AC-211/c6（X-25 / W-06）要求 `evidence.waived` 畸形/带 `expires_at` 报 `E_LEDGER_SCHEMA`，与 `:378` 互斥 | 合同 §3 第 7 项必跑回归 |
| 2 | `tests/test_ledger_core_closure.py:157-169` | `test_only_milestone_closed_was_added_to_the_legacy_set` 断言 `set(EVENT_TYPES) - {…15 类增量…} == LEGACY_EVENT_TYPES`（注释 `:153` 明示「新增类型时，必须同时改这份历史基线与能力表」） | 新增 `evidence.waived` 后差集多出 `{"evidence.waived"}`，必报 `AssertionError` | 合同 §3 第 7 项必跑回归 |
| 3 | `tests/test_m10_debt.py:403-410` | `test_unregistered_waiver_fails_real_reader` 写入 `evidence.waived` 并断言 `self.assert_blocked(self.verify(), "closure_debt", "事件类型未登记：evidence.waived")` | T06 登记 `evidence.waived` 后，`ledger_core.verify_chain:1076-1077` 永不再报「事件类型未登记：evidence.waived」（改为报 payload 形状不合），该用例必然失败 | 合同 §3 第 7 项必跑回归 |
| 4 | `tests/test_arch_schema_versions.py:151` | `test_event_closed_set_is_unchanged` 断言 `self.assertEqual(len(EVENT_TYPES), 46)` | 新增 `evidence.waived` 后 `len(EVENT_TYPES)` 由 46 变为 47，督导全量套件必红 | 督导全量回归 |

> 注：`tests/test_m10_debt.py:391-401`（`test_verified_placeholder_is_not_independently_authorized_waiver`）断言 `review.waived` 不可充当 `waived` 处置且提示含「缺核验过的性质评审决定和独立的操作员豁免授权」，该条**不冲突**，可在 `closure_debt._disposition` 中保持通过。

### 阻塞 B（行数预算）：真实棘轮余量与合同所列余量不符，五文件合计仅剩 20 行

`codist.arch check`（`src/codist/arch.py:85`、`src/codist/arch_ratchet.py:280`）与 `drawings/DRW-0057.md:2200` 均以 `len(read_text().splitlines())`（含空行）对照 `arch/ratchet.json` 判定：

| 文件 | 合同 §1 所列 | 实测 `splitlines()`（含空行） | 实测非空行 | `arch/ratchet.json` 锚点 | **真实剩余余量** |
|---|---:|---:|---:|---:|---:|
| `src/codist/ledger_core.py` | 1039（余量 65） | **1104** | 975 | 1104 | **0** |
| `src/codist/ledger_shapes.py` | 521（余量 59） | **580** | 525 | 580 | **0** |
| `src/codist/closure.py` | 1360（余量 116） | **1469** | 1288 | 1476 | **7** |
| `src/codist/drawing.py` | 1567（余量 83） | **1648** | 1526 | 1650 | **2** |
| `src/codist/closure_debt.py` | 389（余量 11） | **389** | 343 | 400（通用） | **11** |
| `tests/test_m10_waiver.py` | 新建 | 0（未创建） | 0 | 不计 | — |

AC-211 全部 6 个 case 需要完整实现：
- `evidence.waived` 严格深形状与无 `expires_at` 校验（c6）；
- 性质评审授权 ≠ 豁免授权两步顺序/独立绑定校验 + 宿主当前树复跑绿门与 PRD AC（c1）；
- `affects_project` 与 8 类不可豁免硬清单逐项判定（c2）；
- `drawing` 注册/关图门锁内复核与绿门红即拒关图（c3/c4）；
- 制品 `{kind,id,rev,hash}`、`finding_hash`、评审与宿主复跑摘要、授权 `seq` 绑定及漂移失效（c4）；
- `closure` 报告三栏分立（`verified` / 豁免 / R1 限期棘轮例外）与 `decision@2` digest 联动（c5）；
- `closure_debt._disposition` 的 `waived` 真消费（D-34）。

上述逻辑在 **0 + 0 + 7 + 2 + 11 = 20 行**净余量内（且写集不含新辅助模块）无法在不破坏可读性/单方法 150 行上限的前提下干净落地。

### 阻塞 C（单权威接缝）：`src/codist/closure_model.py` 不在写集内

- `src/codist/closure.py:1083-1088` 将 `digest` 委托给 `closure_model.evidence_digest(summary, findings)`。
- `src/codist/closure_model.py:883-899`（实测 **899 / 906**，余量 7，**不在 T06 写集**）中 `summary_entries()` 对条目做 28 键白名单裁剪，不含 `finding_hash`、`review_id`、`decision_by`、`authorization_seq`、`artifact`、`conclusion`；`evidence_digest()` 对 `findings` 仅保留 `level/gap/code/subject`。
- 若 AC-211/c5 要求「豁免保留原 finding、review_id、决定人和授权 seq，不增加 verified；输入不变 digest 稳定，豁免决定变化会改变当前 digest」并遵守 R3/R4（`evidence_digest` 单一权威），需决定是否把 `src/codist/closure_model.py` 纳入写集。

---

## 2. 基线自证命令与退出码（零修改状态复核）

说明：仓库根存在未跟踪目录 `codist/`，需以 `$env:PYTHONPATH='F:\codist\src'` 指向真实源码包；`py -X utf8` 为 CPython 3.12.9。

| # | 检查项 | 命令 | 退出码 | 结果摘要 |
|---|---|---|---:|---|
| 1 | 合同 §3 第 7 项基线回归 | `$env:PYTHONPATH='F:\codist\src'; py -X utf8 -m unittest tests.test_m10_debt tests.test_m10_repair tests.test_ledger_core_closure tests.test_event_payload_shapes` | `0` | `Ran 48 tests in 30.848s — OK`（实证 `test_m10_debt` 输出 `E_SEGMENT_TAMPERED: current.jsonl seq=3: 第 3 条事件类型未登记：evidence.waived`） |
| 2 | 闭集计数钉基线 | `$env:PYTHONPATH='F:\codist\src'; py -X utf8 -m unittest tests.test_arch_schema_versions` | `0` | `Ran 18 tests in 0.002s — OK`（锁定 `len(EVENT_TYPES) == 46`） |
| 3 | 图纸检查 | `$env:PYTHONPATH='F:\codist\src'; py -X utf8 -m codist.drawing check drawings/DRW-0057.md --root . --stage list` | `0` | `pass` |
| 4 | 架构检查 | `$env:PYTHONPATH='F:\codist\src'; py -X utf8 -m codist.arch check arch/ARCH-0001.md` | `0` | 仅既有告警（3 条 `W_ARCH_PLANNED_MATERIALIZED` + 1 条 `W_ARCH_BUDGET_UNCALIBRATED`） |
| 5 | AC-211 C-20…C-25 | （未执行） | — | `tests/test_m10_waiver.py` 尚未创建，无退出码 |

---

## 3. 行数表（本班零改动，前后逐字一致）

| 文件 | 本班前 | 本班后 | 净变化 | 锚点 |
|---|---:|---:|---:|---:|
| `src/codist/ledger_core.py` | 1104 | 1104 | 0 | 1104 |
| `src/codist/ledger_shapes.py` | 580 | 580 | 0 | 580 |
| `src/codist/closure.py` | 1469 | 1469 | 0 | 1476 |
| `src/codist/drawing.py` | 1648 | 1648 | 0 | 1650 |
| `src/codist/closure_debt.py` | 389 | 389 | 0 | 400 |
| `tests/test_m10_waiver.py` | 0 | 0（未创建） | 0 | 不计 |

---

## 4. 评审状态与未做的事

- **独立评审**：未运行（本班前置阻塞、无代码 diff 或 C-20…C-25 证据可送审；P0/P1/P2 **未评定**，不是零；未生成 `review-task.md` 或 `astra.md`）。
- **未做的事**：未修改写集内 5 个源码文件、未新建 `tests/test_m10_waiver.py`、未修改任何写集外测试或 `closure_model.py`、未碰真实账本/图纸/ARCH/`reviews/`/`docs/`、未写 Git、未注册。

---

## 5. 给督导的可执行下一步建议（`propose(repair)`）

建议督导评估并按 `DRW-0057` 改版（或拆 repair/补充任务，视 T06 是否已激活冻结而定）补齐以下精确授权后重派：

1. **补齐 4 个闭集/契约测试文件的写权**（仅限登记 `evidence.waived` 增量，不删旧基线、不放宽原断言）：
   - `tests/test_event_payload_shapes.py`：`GOOD` 补 `evidence.waived` 最小合法正例；`:378` 将 `evidence.waived` 与 `drawing.activated` 并列断言 `E_LEDGER_SCHEMA`；
   - `tests/test_ledger_core_closure.py`：`:159-166` 增量差集补 `"evidence.waived"`（`LEGACY_EVENT_TYPES` 不动）；
   - `tests/test_m10_debt.py`：更新 `test_unregistered_waiver_fails_real_reader`（`:403-410`）以区分「真正未登记事件类型（如 `evidence.unknown_waiver`）」与「已登记 `evidence.waived` 但畸形 payload 报 `E_LEDGER_SCHEMA`」；
   - `tests/test_arch_schema_versions.py`：`:151` 闭集计数 46 → 47 并追加 `assertIn("evidence.waived", EVENT_TYPES)`。
2. **解决行数与纯逻辑归属（二选一，推荐方案 a）**：
   - **方案 a（推荐，符合 R1/R16）**：允许新建纯领域/服务模块 `src/codist/evidence_waiver.py`（≤ 400 行，并在账本登记 `arch.module.provisional` 映射），把性质评审/两步授权/不可豁免硬清单/锁内漂移复核/三栏投影等核心逻辑集中在一处；原有 5 文件只做极薄接线，均可守在现行锚点内（净增 ≤ 0/0/7/2/11）。
   - **方案 b**：若不新建模块，为 `ledger_core.py`、`ledger_shapes.py`、`closure.py`、`drawing.py` 走合法 `ratchet.allocated` 申请明确增额。
3. **确认 `src/codist/closure_model.py` 写权**（余量 7 行，899/906），使 `decision@2` 的 `evidence_digest` 单一权威干净纳入豁免决策字段（`finding_hash` / `review_id` / `decision_by` / `authorization_seq`）。
