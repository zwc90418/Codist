STATUS: done

# DRW-0019 / T01 报告

## 结论

T01（AC-22 / AC-26 / AC-73，REQ-15 / REQ-18 / REQ-57）已交付并通过只读复审：
`codex-r2.md` **pass，P0 0 / P1 0 / P2 0 / P3 0**（r1 为 0/0/3，已逐条修复）。

- AC-22：`src/codist/prompts/review.md` 存在且含「跨门槛」；四档口径与三句取高原义
  由 `review_debt.SEVERITY_POLICY` / `ESCALATION_RULES` 逐字核对，`ReviewPrompt` 与
  `PolicyDrift` 覆盖正反两面。
- AC-26：`reviews/P2-DEBT.json` 可查、可核销；`codist.findings --severity p2 --open`
  走真实 CLI；`close_p2` 只改 status，不改 severity；`escalate("p2","p3")=="p2"`，
  不存在 p2→p3 自动降级路径。
- AC-73：`closure_gate` 拒 p0/p1/p2 未关闭、拒 p3 未转 `status=debt`（owner+due）；
  `closure.check`/`confirm` 在跑证据前判门；`closed` 夹具真跑 `closure check` 缺口 0，
  `p2-malformed` 形状层退 2 且首行 `E_REVIEW_DEBT_SHAPE`。

## 证据表（详见 `receipt.md`，哈希见 `run/gates.log`）

| 编号 | 命令 | exit | 首行/结果 |
|---|---|---|---|
| EP-01 / C-03 | `py -m codist.findings --severity p2 --open` | 0 | `p2 共 0 条（只含未关闭）` |
| W-01 | `py -m codist.findings --severity p9 --open` | **2** | `E_FIELD_OUT_OF_RANGE` |
| EP-02 / C-07 | `py -m codist.closure check --milestone M6 --root tests/fixtures/review/p2-debt/closed` | 0 | `缺口 0`，内容摘要 `0f7bb9e8…` |
| W-02 | `… --root tests/fixtures/review/p2-debt/p2-malformed` | **2** | `E_REVIEW_DEBT_SHAPE` |
| C-01 | `… tests.review_debt.open_p2.Probe.test_c1_list_open` | **1** | `AssertionError: test_c1_list_open … 清单查询尚未实现` |
| C-02 | `… tests.test_findings.P2Debt` | 0 | 7 tests OK |
| C-04 | `… tests.test_review_policy.ReviewPrompt` | 0 | 2 tests OK |
| C-05 | `… tests.review_debt.closure_gate.Probe.test_c1_p2_open_rejected` | **1** | `AssertionError: test_c1_p2_open_rejected … 收口门尚未实现` |
| C-06 | `… tests.test_review_closure` | 0 | 11 tests OK |
| 07/08 | `codist.drawing check drawings/DRW-0019.md|DRW-0016.md --stage list` | 0 | pass |
| 09 | `py -m codist.prd check prd/PRD-0001.md` | 0 | 0 block |
| 10/11/12/13 | `plan --check` / `claims check` / `registry rebuild --check` / `review_debt check` | 0 | 22 条，未清 22 条 |

## 全量

`py -m unittest discover -s tests -t .` → **Ran 2638 tests in 377.741s / OK**
（派工基线 2604 + 新增 30 个目标测试 + r2 前新增 4 个回归 = 2638）。
证据：`run/14-unittest-all.out`（sha256 `8ed5a4a7…`）。

## 评审

| 轮 | 结论 | 处置 |
|---|---|---|
| r1 | fail 0/0/3 | 关闭三条 P2：red 探针先真实调用再按图保留 red 收据；`_read_p2` 区分目录/非文件；提示词逐档全句核对。另修 CLI 重复过滤 → `open_severity` 委托 |
| r2 | **pass 0/0/0** | 无待修 |

评审产物：`codex-r1.md`、`codex-r2.md`；任务书：`review-task-r1.md`、`review-task-r2.md`。
评审者只读，未跑测试套件、未对仓库根跑 closure。

## 已知边界

1. **red 探针的 exit 1 是图纸合同**：`drawings/DRW-0019.md` T01 step 1/5 的
   `run.expect_exit=1` 与 `expect` 文案要求这两个探针以 `AssertionError` 退 1；
   派工 §7 又写「01/02…全 exit 0」——02 跑的就是这两个 red 探针，两句不能同时成立。
   本报告按图纸（更具体、已注册）执行，02=1；若督导要求 02=0，需要 DRW-0019 侧
   repair 把这两步改成绿灯拒绝回归（DRW-0016 的既有做法），worker 无权改图。
2. **没有清单 = 没有登记债务**：`reviews/P2-DEBT.json` 不存在时 `closure_gate` 放行
   （真实仓库当前没有该文件，EP-01 才可退 0）。“存在但不可读/是目录”已按
   `E_REVIEW_DEBT_SHAPE` 拒绝（rt1 P2 修复 + 回归）。
3. **`operator.override` 只写在口径里，未实现命令面**：本轮 D-03 只要求 p2 清单与
   收口门；豁免入口不在 T01 的 deliverables 内。p2 目前只能“修好”后 `close_p2` 核销。
4. **p3 的“只写在 review.md”夹具**用“清单里仍 open + review.md 写 owner/due”表达；
   `closure_gate` 只认清单，不解析散文。这是有意为之的机器可判口径。
5. `codist.findings` 未登记进 `closure_model._READONLY_CLI`（它是只读查询，但既有
   `test_m5b_checks` 把该模块作为“未登记只读入口”的负例；本轮不改既有断言）。

## 没做的

- 没改 PRD/ARCH/图纸/账本/评审记录；没有 Git 操作。
- 没对真实仓库根跑 `codist.closure check`；只对 `tests/fixtures/review/p2-debt/` 的
  两个夹具根跑过。
- T02/T03 的通道、规则块、skill、进度报告不在本任务范围。
- 没有新增拒绝码，也没有把未登记的业务码（`E_REVIEW_DEBT_OPEN` 等）拿来充当负例。
