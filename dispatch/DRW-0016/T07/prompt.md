# 你这一轮的活：DRW-0016 收尾（把全量测试从 16 红 1 错收到全绿）

你是**施工 worker**，不是督导。工作区 `F:\codist`（Windows，Python 3.12，只用标准库）。

T01…T06 已完工并提交（最新 `ae01279`）。功能面已经好了：41 条验收方法全绿，六道门 exit 0。
**剩下的红不是功能缺，是「链自身的事实没跟着更新」**——仓库里有一批测试在断言「当前这条链的真实状态」（谁拥有哪个任务、哪个文件属于哪张图纸、能力基线多少条、评审债文档覆盖没覆盖、`next` 该说哪一步）。T01…T06 推进了链，这些断言就红了。

全量现状：`Ran 2425 tests`，`failures=16, errors=1`。红名单（用 `py -3 -m unittest discover -s tests -p "test_*.py" -t .` 复现）：

- `tests.test_layers.LayersTest.test_no_module_imports_ledger_cli`（ERROR）
- `tests.test_capability_claim_binding.*`（baseline_ids / injected / real_inventory_of_332 / …）
- `tests.test_code_capability_trace.*`（baseline_is_exactly_the_current_inventory / new_code_without_a_real_claim / real_claims_leave_the_frozen_baseline_green / real_req_claim_makes_a_removed_baseline_item_pass）
- `tests.test_next.*`（real_root_reports_the_next_milestone_as_drawing）
- `tests.test_drawing_task_owner.*`（`test_six_shared_modules_resolve_to_0002` ×3，期望 `DRW-0012/T04`、`DRW-0015/T05`、`DRW-0014/T07`，现在解析到 `DRW-0016/T04`、`DRW-0016/T02`、`DRW-0016/T03`）
- `tests.test_review_debt.RealRepositoryDebtTest.test_real_debt_document_is_valid`（`E_REVIEW_DEBT_COVERAGE`）
- `tests.test_m2_closure.*`（`test_real_root_with_real_record_has_zero_findings`，`1 != 0`）
- `tests.test_scope_reverse.Rev22CommitsTest.*`（`E_SCOPE_DRIFT` ×2、`test_history_out_of_scope_is_still_named`）

## 你的目标

**只用「把断言更新到这条链的新事实」这一类改动，把全量测试收到全绿。** 具体允许的方向：

1. **能力基线**：把 T01…T06 新增的能力（新码、新 CLI 标志、新函数/模块）按既有格式登记进 `docs/capability-baseline.json` 与 `docs/PRD.draft.md` 的码表，并给每条写 `claimed_by` 指到真实存在的 REQ/AC（REQ-108…REQ-116 / AC-132…AC-140）；`ratchet.total`、两份测试里硬编码的总数与 `FROZEN_BASELINE_DIGEST` 跟着更新。**不许**把基线条目删掉来凑数。
2. **评审债文档**：`E_REVIEW_DEBT_COVERAGE` 指出的缺口，按 `reviews/REVIEW-DEBT.json` 既有格式补记（缺什么补什么，条目要指向真实对象）。
3. **任务/图纸归属**：`test_six_shared_modules_resolve_to_0002` 这类断言把「共享模块归哪张图」写死了。**先判断**：是解析逻辑错了，还是断言过期了？如果是 DRW-0016 的 T0x 与更早图纸的 T0x 撞号导致「先注册的图先赢」被改写，那要说明清楚并让断言与真实规则一致（同号任务跨图解析必须确定性，且要有测试锁住），**不许**改规则只为让某条断言变绿。
4. **层级错误**：`test_no_module_imports_ledger_cli` 是有模块引了不该引的层（T03 或 T05 引入）。按 `docs/` 里的层定义修 import（改依赖方向，不改测试）。
5. **`next` 阶段**：断言期望 `drawing`，实际 `dispatch`——先判这是不是「DRW-0016 已注册，链确实前进到 dispatch」的正常结果；是就更新期望并说明理由，不是就查 `next` 的阶段判定。
6. **范围漂移**（`E_SCOPE_DRIFT`）：我的提交动了图纸 `scope`/`touches` 没声明的文件。你**不要改 `drawings/`**，把「哪个提交的哪些文件需要被谁声明」写成 `dispatch/DRW-0016/declarations-proposal.md`（表格：文件路径 / 哪个任务 / 属于 `created` 还是 `touches` / 为什么），我按它改图纸。

## 硬规矩

- **不许改**：`prd/`、`arch/`、`drawings/`、真实 `ledger/`、`reviews/*.json` 里除 `REVIEW-DEBT.json` 之外的任何记录、`dispatch/AUDIT-2026-11-08/`、`dispatch/DRW-0016/T01…T06/`。
- 可以改：`src/codist/`、`tests/`、`docs/`（只限 `capability-baseline.json`、`PRD.draft.md` 码表、`PROGRESS.md` 之外由 `plan --write` 生成的文件不要手改）、`reviews/REVIEW-DEBT.json`，以及写 `dispatch/DRW-0016/T07/`。
- **绝不许**为了让测试变绿而：删断言、放宽断言、`skipTest`、把 `assertEqual` 换成 `assertTrue`、把被测逻辑改成永远返回真。每一处测试改动都要在 result.md 里写「断言原来在断什么、链的哪个事实变了、为什么新断言仍然能抓住真问题」。
- 不要 `git add` / `git commit`。
- 卡住写 `dispatch/DRW-0016/T07/proposal.md`：一行 `propose(repair | fix-only | continue)` + 理由 + 需要的决定。

## 退出条件（必须实际跑，输出贴进 result.md）

```
$env:PYTHONPATH='F:\codist\src'
py -3 -m unittest discover -s tests -p "test_*.py" -t .     # 必须 OK（0 failures / 0 errors）
py -3 -m codist.prd check prd/PRD-0001.md                    # 0
py -3 -m codist.drawing check drawings/DRW-0016.md --stage list  # 0
py -3 -m codist.ledger verify --full                         # 0
py -3 -m codist.portability check --all                      # 0
py -3 -m codist.plan --check                                 # 0
```

结果写进 `F:\codist\dispatch\DRW-0016\T07\result.md`，最后 ≤15 行回复我：全量测试数字、六门退出码、哪几处是你改了断言（一句话理由）、`declarations-proposal.md` 里几条。
