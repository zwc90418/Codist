STATUS: done

# M9-T05-RATCHETS 完工报告（按裁定 R1 执行）

## 一、结论

- 已严格按督导裁定 `dispatch/M9/RATCHET-T05/ruling-1.md` 完成全部 4 个授权文件的登记修改，未触碰 `src/**` 与任何越权路径，未执行任何 Git 写操作。
- 靶向单测 33 条全绿（含原 7 条失败用例，耗时 34.520s，`exit=0`）。
- `dispatch/M9/gates.py --milestone M8 --no-suite` 全部 13 项非套件门禁（`02-prd` 至 `12-review-debt`，裁定口径「12 道门禁」）全部 `exit=0`、`ALL GREEN`。
- 独立只读自评审 R1（`gpt-6.2-astra`）已落盘：`VERDICT: PASS`，`P0: 0 | P1: 0 | P2: 0 | P3: 0`。

## 二、四处授权改动摘要

| 文件 | 变更行位 | 改动说明 |
|---|---|---|
| `docs/capability-baseline.json` | `:1880-1886`、`:1901-1907`、`:3324` | 按严格字典序多行展开（2 空格缩进）插入 `cli:codist.supervisor#opt:--timeout-s`（紧随 `#opt:--tail`）与 `cli:codist.supervisor#wait`（紧随 `#run`），均登记 `claimed_by: "REQ-174"`、`due: "2026-12-31"`、`kind: "cli"`、`owner: "supervisor"`；`ratchet.total` 从 `472` 更新为 `474`；`frozen_at`（`"2026-11-24"`）未动。 |
| `tests/test_code_capability_trace.py` | `:49-50` | `FROZEN_BASELINE_DIGEST` 更新为 `f12c6f3b90c20c8ac11134e629a86f763f922511dbe9794ac9d3e3b194171530`；上方补注释 `#: M9 T05：新增 2 条 supervisor Pull 栈能力（472 → 474）。`。 |
| `tests/test_capability_claim_binding.py` | `:60-62` | 第 61 行 `len(inventory)` 与第 62 行 `len(baseline)` 断言期望值均由 `472` 改为 `474`；第 60 行注释在「470 → 472」后补充「，M9 T05 再 +2（REQ-174）」。未改动任何断言语义。 |
| `tests/test_plan_segments.py` | `:30-31`、`:77-80` | `DIRECT_ACCESS_ALLOWLIST` 加入 `"src/codist/worker.py"`（附注释说明 T05 信封发布端只读核验 `note.recorded`/`proposal.raised` 追加，不写账本）；`DISPLAY_REFERENCES` 加入 `"tests/test_supervisor_wake.py"` 第 301 行（仅断言临时根 `denylist-before.json` 键名，不读写账本段）。 |

## 三、`src/codist/worker.py` 只读核实结论

已逐行复核调用链，确认**无任何账本写入、追加、重命名或建锁行为**，不违反单一权威：

- `src/codist/worker.py:131`：`ledger_append_files = {"ledger/current.jsonl", "ledger/HEAD.json"}`（纯路径集合字面量）。
- `src/codist/worker.py:134`：调用 `worker_receipt.verify_ledger_append(Ledger(root), events, target, before.get("ledger/current.jsonl"))`。
- `src/codist/worker.py:137`：`errors.append({"path": "ledger/current.jsonl", "detail": str(exc)})`（仅写审计错误记录，不碰账本）。
- `src/codist/worker.py:141-147`：`xb` 写入的是 `run_dir / "denylist*.json"` 审计回执，非账本路径。
- `src/codist/worker_receipt.py:73-97`：仅调用 `store.verified_events()`、`store._read_head()`、`store.verify()`，并以 `store.path.open("rb")`（`:89`）只读比对前缀 SHA-256 与追加后缀字节；全程零写操作。

## 四、测试与门禁证据

| 验证项 | 命令 | 退出码 | 结果摘要 | 原始输出与 SHA-256 |
|---|---|---|---|---|
| 靶向单测（33 条，覆盖原 7 条红灯） | `py -X utf8 -m unittest -v tests.test_capability_claim_binding tests.test_code_capability_trace tests.test_plan_segments` | `0` | `Ran 33 tests in 34.520s` / `OK` | `dispatch/M9/RATCHET-T05/run/01-targeted-unittest.out` (`EDF1F1A8B880E6237B5A40E4761233EF2B86298CC5B234623F6ACD9532C30773`) |
| 里程碑门禁（13 项非套件检查） | `py -X utf8 dispatch/M9/gates.py --milestone M8 --no-suite` | `0` | `02-prd`、`03-sources`、`04-claims`、`05-arch`、`06-milestones`、`07-impact`、`07b-impact-cone`、`08-doctor`、`09-closure`、`10-plan`、`11-portability`、`11b-ledger`、`12-review-debt` 全部 `exit=0`，`ALL GREEN` | `dispatch/M9/RATCHET-T05/run/02-gates.out` (`20CDC2F7CA1D31AB0CC32A4AA39CA5372AED150AB17A5D038E265A679ADD6395`)；`dispatch/M9/gates-latest.log` (`4C8736310983CDF4A1D73F47CFA88B9B4A41E42B002D74CD11B1984F5FDA94E2`) |
| 合并执行日志（由 `Tee-Object -Append` 追加） | 上述两条命令连续追加写入 | `0` | 33 tests OK + 13 gates exit=0 / ALL GREEN | `dispatch/M9/RATCHET-T05/run/gates.log` (`4626835EF9F529C7707893F6498B29520B9B3CC913F03A78AE80E00740A18C12`) |

原 7 条失败用例本次全部通过（见 `01-targeted-unittest.out`）：
1. `tests.test_capability_claim_binding.MigratedBaselineRatchetTest.test_real_inventory_has_no_unclaimed_capability` — ok
2. `tests.test_capability_claim_binding.MigratedBaselineRatchetTest.test_injected_capabilities_each_report_no_req` — ok
3. `tests.test_code_capability_trace.BaselineMatchesEnumerationTest.test_baseline_is_exactly_the_current_inventory` — ok
4. `tests.test_code_capability_trace.RepoLevelRatchetTest.test_new_code_without_a_real_claim_is_rejected` — ok
5. `tests.test_code_capability_trace.RepoLevelRatchetTest.test_real_claims_leave_the_frozen_baseline_green` — ok
6. `tests.test_code_capability_trace.RepoLevelRatchetTest.test_real_req_claim_makes_a_removed_baseline_item_pass` — ok
7. `tests.test_plan_segments.PlanSegmentsTest.test_current_segment_references_have_explicit_repository_allowlist` — ok

## 五、自评审结论

- 评审入口：`py -X utf8 scripts/review.py --prompt-file dispatch/M9/RATCHET-T05/review-task.md --out dispatch/M9/RATCHET-T05/review-r1.md --model gpt-6.2-astra --timeout 1200`
- 评审轮次：1 轮（一次性通过，无需第 2 轮）
- 评审文件：`dispatch/M9/RATCHET-T05/review-r1.md`（SHA-256: `5545C0C982E786215DA9D35A5EDBD65AEF866DBA6C214E6B852782615ED848D4`）
- 评审结论：`VERDICT: PASS`
- 严重度计数：`P0: 0 | P1: 0 | P2: 0 | P3: 0`
- 报告写入时序：本报告在 `review-r1.md` 落盘且评审命令返回 `exit=0` 后首次创建。

## 六、遗留项（Advisory，按裁定 R1 不在本轮修改）

- **代码口径备注（`src/codist/worker_receipt.py:78-84`）**：原派工书 §3 曾描述 worker 校验的是 `dispatch.ended` 追加，但实际实现 `verify_ledger_append` 核验的是 worker 运行期间追加的 `note.recorded` 与 `proposal.raised` 事件。本轮已在 `tests/test_plan_segments.py:30` 的注释中写清准确语义；`src/codist/worker_receipt.py` 属 `src/**`，按裁定 R1 本轮不触碰，交由督导按 advisory 记入 `known-risks`（如后续需要补充 docstring/注释再另单处理）。

## 七、范围与 Git 边界声明

- 本轮仅修改了 4 个授权仓库文件：`docs/capability-baseline.json`、`tests/test_code_capability_trace.py`、`tests/test_capability_claim_binding.py`、`tests/test_plan_segments.py`。
- 附带产物仅限：`dispatch/M9/gates-latest.log`（由 `gates.py` 写入）与 `dispatch/M9/RATCHET-T05/` 目录下的证据、评审与报告文件。
- 未触碰 `src/**`、`prd/`、`arch/`、`drawings/`、`ledger/`、`reviews/`（工作区中 `src/codist/*` 等未提交改动均为本轮开始前已存在的 T05 前置工作区状态，保持原样未动）。
- 本轮全程未执行任何 Git 写操作（未 `add` / `commit` / `reset` / `checkout` / `clean`）。
