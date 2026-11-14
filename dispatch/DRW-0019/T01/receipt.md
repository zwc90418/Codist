# DRW-0019 / T01 施工收据（D-08）

- 图纸：`drawings/DRW-0019.md` **rev4**（`6ad86773…`，账本 seq240），任务 `T01`
- 认领：AC-22 / AC-26 / AC-73（REQ-15 / REQ-18 / REQ-57）
- 派工 prompt：`dispatch/DRW-0019/T01/prompt.md`
- 证据目录：`dispatch/DRW-0019/T01/run/`；哈希清单：`run/gates.log`
- 评审：r1 `codex-r1.md`（0/0/3/0）→ 修复 → r2 `codex-r2.md`（**0/0/0/0 pass**）

## 1. 改动 → 位置 → 依据

| # | 改动 | 位置 | 依据 |
|---|---|---|---|
| 1 | P0–P3 闭集、四档口径、跨门槛取高的唯一策略常量；`escalate` 取高、`prompt_problems` 逐档全句核对 | `src/codist/review_debt.py:67`、`:74`、`:96`、`:116`、`:133` | REQ-15 / AC-22；D-01 的“同源”要求 |
| 2 | p2 债清单 `reviews/P2-DEBT.json` 的读取、形状、按 severity 查询、核销 | `src/codist/review_debt.py:105`、`:347`、`:379`、`:451`、`:461`、`:492` | REQ-18 / AC-26；D-03 |
| 3 | 收口门：p0/p1/p2 未关闭拒、p3 未转 `status=debt` 拒、形状坏报 `E_REVIEW_DEBT_SHAPE`；无 p2→p3 降级 | `src/codist/review_debt.py:514` | REQ-57 / AC-73；W-02 |
| 4 | 收口入口在 `_collect`（执行证据）**之前**判债务门；check / confirm 同源 | `src/codist/closure.py:682`、`:712`、`:807` | AC-73；D-06 接缝“未清 p1/p2 执行器一次都不跑” |
| 5 | `codist.findings` 薄 CLI：severity 闭集先行、`--open` 委托 `open_severity`、形状/查询委托 `review_debt` | `src/codist/findings.py:23`、`:36`、`:56` | REQ-18 / AC-26；EP-01 / W-01；D-02 |
| 6 | 评审提示词原文：四档口径 + 跨门槛取高三句 | `src/codist/prompts/review.md:10`、`:30` | REQ-15 / AC-22；D-01 |
| 7 | 统一入口转发 `findings`（仅转发，不改参数语义） | `src/codist/__main__.py:32` | REQ-104 的既有模式 |
| 8 | 提示词测试：`ReviewPrompt.test_c1_p0_p3_prompt`、`PolicyDrift` | `tests/test_review_policy.py:24`、`:59`、`:86` | AC-22；D-04 |
| 9 | 债务测试：`P2Debt`、`AutoDowngradeProbe`、CLI 反例与**委托**断言 | `tests/test_findings.py:39`、`:123`、`:135`、`:142`、`:158` | AC-26；D-05 |
| 10 | 收口测试：`ClosureGate`、`P2OpenBlocks`（假执行器接缝） | `tests/test_review_closure.py:56`、`:91`、`:125`、`:128` | AC-73；D-06 |
| 11 | 三组输入夹具 + `closed` 可跑根 + `p2-malformed` | `tests/fixtures/review/p2-debt/` | D-07；EP-02 / W-02 |
| 12 | red 探针：真实调用后按图纸写死 `expect_exit=1` 失败 | `tests/review_debt/open_p2.py`、`tests/review_debt/closure_gate.py` | D-09；图 T01 step 1/5 的 `expect_exit=1` |
| 13 | 能力表追加 4 条 `codist.findings` 能力，`ratchet.total=359` | `docs/capability-baseline.json:390`、`:397`、`:404`、`:411`、`:2519` | AC-26；本轮唯一 docs 例外 |
| 14 | 冻结摘要显式更新；清单计数 355→359 | `tests/test_code_capability_trace.py:44`、`tests/test_capability_claim_binding.py:36`、`:49` | 能力表与枚举逐条相等 |
| 15 | `_read_p2` 区分“真缺失”与“存在但不是文件”；目录也报 `E_REVIEW_DEBT_SHAPE` | `src/codist/review_debt.py:347` | codex r1 P2 修复 |

## 2. T01 的 7 条步骤证据（命令逐字取自图纸）

| 步骤 | 命令 | exit | 证据 |
|---|---|---|---|
| C-01 red | `py -m unittest tests.review_debt.open_p2.Probe.test_c1_list_open` | **1** | `run/C-01.out`；末行 `AssertionError: test_c1_list_open 期待 review_debt#open_p2 … 清单查询尚未实现` |
| C-02 green | `py -m unittest tests.test_findings.P2Debt` | 0 | `run/C-02.out`：7 tests OK |
| C-03 green | `py -m codist.findings --severity p2 --open` | 0 | `run/C-03.out`：`p2 共 0 条（只含未关闭）` |
| C-04 green | `py -m unittest tests.test_review_policy.ReviewPrompt` | 0 | `run/C-04.out`：2 tests OK |
| C-05 red | `py -m unittest tests.review_debt.closure_gate.Probe.test_c1_p2_open_rejected` | **1** | `run/C-05.out`；末行 `AssertionError: test_c1_p2_open_rejected 期待 review_debt#closure_gate … 收口门尚未实现` |
| C-06 green | `py -m unittest tests.test_review_closure` | 0 | `run/C-06.out`：11 tests OK |
| C-07 green | `py -m codist.closure check --milestone M6 --root tests/fixtures/review/p2-debt/closed` | 0 | `run/C-07.out`：`缺口 0`、`内容摘要 0f7bb9e8…` |

> **red 探针的合同**：图里 step 1/5 的 `run.expect_exit` 是 **1**，`expect` 要求
> `AssertionError` 文案逐字含“清单查询尚未实现 / 收口门尚未实现”。两个探针都先真实调用
> `open_p2` / `closure_gate` 并做实质断言，末尾按图纸写死的 red 收据失败；文件名
> `open_p2.py` / `closure_gate.py` 不匹配 `test*.py`，不进入默认 `unittest discover`。
> 实现后的查询/核销/不降级/三态回归在 `tests/test_findings.py` 与
> `tests/test_review_closure.py`（r2 已接受此合同，`codex-r2.md` 第 8 项）。
>
> 派工 §7 同时写了“01/02…全 exit 0”和“C-01/C-05 单独跑必须 exit 1”；02 跑的就是这两个
> red 探针，两者不能同时成立。本收据按图纸 step 1/5 的 `expect_exit=1` 执行，故 02=1。

## 3. 四条活证据（EP / W）

| 编号 | 命令 | exit | stderr 首行 | 证据 |
|---|---|---|---|---|
| EP-01 / C-03 | `py -m codist.findings --severity p2 --open` | 0 | — | `run/03-findings.out` |
| W-01 负例 | `py -m codist.findings --severity p9 --open` | **2** | `E_FIELD_OUT_OF_RANGE` | `run/04-findings-neg.out` |
| EP-02 / C-07 | `py -m codist.closure check --milestone M6 --root tests/fixtures/review/p2-debt/closed` | 0 | — | `run/05-closure-closed.out` |
| W-02 负例 | `py -m codist.closure check --milestone M6 --root tests/fixtures/review/p2-debt/p2-malformed` | **2** | `E_REVIEW_DEBT_SHAPE` | `run/06-closure-malformed.out` |

两个码都在 `codist.code_registry.KNOWN_REJECT_CODES` 闭集内（`E_FIELD_OUT_OF_RANGE`
来自 `DRAWING_CODES`；`E_REVIEW_DEBT_SHAPE` 来自 `DRAWING_CODES`）。没有新造码。

## 4. 全部证据命令（§7）

| # | 命令 | exit | 期望 |
|---|---|---|---|
| 01 | `py -m unittest tests.test_findings tests.test_review_policy tests.test_review_closure -v` | 0 | 0 |
| 02 | `py -m unittest tests.review_debt.open_p2 tests.review_debt.closure_gate -v` | **1** | 见 §2 的 red 合同 |
| 03 | `py -m codist.findings --severity p2 --open` | 0 | 0 |
| 04 | `py -m codist.findings --severity p9 --open` | **2** | 2 + 首行码 |
| 05 | `py -m codist.closure check --milestone M6 --root …/closed` | 0 | 0 |
| 06 | `py -m codist.closure check --milestone M6 --root …/p2-malformed` | **2** | 2 + 首行码 |
| 07 | `py -m codist.drawing check drawings/DRW-0019.md --stage list` | 0 | 0 |
| 08 | `py -m codist.drawing check drawings/DRW-0016.md --stage list` | 0 | 0 |
| 09 | `py -m codist.prd check prd/PRD-0001.md` | 0 | 0 |
| 10 | `py -m codist.plan --check` | 0 | 0 |
| 11 | `py -m codist.claims check` | 0 | 0 |
| 12 | `py -m codist.drawing registry rebuild --check` | 0 | 0 |
| 13 | `py -m codist.review_debt check` | 0 | 0；22 条，未清 22 条（与派工基线一致） |
| 14 | `py -m unittest discover -s tests -t .` | 0 | **Ran 2638 tests / OK**（2604 + 新增 34） |

## 5. p2 清单前后对照

| 时点 | 命令 | 输出 |
|---|---|---|
| 核销前 | `py -m codist.findings --severity p2 --open --root …/p2-open` | `P2-0001 p2 open DRW-0019/T01 2026-12-31 src/codist/findings.py`；`p2 共 1 条`（`run/15-p2-before.out`） |
| 核销后 | `py -m codist.findings --severity p2 --open --root …/p2-closed` | `p2 共 0 条`（`run/16-p2-after.out`） |
| 核销实现 | `review_debt.close_p2(root, "P2-0001")` | 只改 `status=closed`，`severity` 仍 `p2`；再次核销幂等；未知 id 返回 `None`（`tests/test_findings.py:51`） |

## 6. 收口门三态（`run/17-gate-states.out`）

| 夹具 | `closure_gate` findings | 结论 |
|---|---|---|
| `p2-open` | 1 × `E_MILESTONE_NOT_READY`（P2-0001 未关闭） | 拒 |
| `p2-closed` | 0 | 放行 |
| `p3-prose-only` | 1 × `E_MILESTONE_NOT_READY`（P3-0001 仍是 open；review.md 的 owner/due 不算） | 拒 |
| `p2-malformed` | 3 × `E_REVIEW_DEBT_SHAPE`（缺 owner/due） | 形状拒 |
| `closed` | 0 | 放行（EP-02 / C-07 真跑 `closure check`，缺口 0） |

## 7. 能力表追加（只追加，未删改旧条目）

`docs/capability-baseline.json` 新增 4 条，`claimed_by=AC-26`、`owner=supervisor`、`due=M6`：

- `cli:codist.findings`（`:390`）
- `cli:codist.findings#opt:--open`（`:397`）
- `cli:codist.findings#opt:--root`（`:404`）
- `cli:codist.findings#opt:--severity`（`:411`）

`ratchet.total` 355 → **359**（`:2519`）。冻结摘要：
`37ddf0487aa55b3a40093e248f3bb27085c054d0e8cd1bd711ee69b2f0d33804`
（`tests/test_code_capability_trace.py:44`，显式更新；旧 355 条内容逐字未变）。
`tests/test_capability_claim_binding.py:36` 的清单计数与断言同步 355→359，未删断言、未放宽方向。

## 8. 自评审

| 轮 | 文件 | 结论 | 处置 |
|---|---|---|---|
| r1 | `codex-r1.md` | fail；P0 0 / P1 0 / P2 3 | ① red 探针改为先真实调用再做实质断言，末尾 red 收据按图保留；② `_read_p2` 区分目录/非文件，新增 `P2Debt.test_c10`；③ 提示词改为逐档完整句核对，新增 `PolicyDrift.test_c6`。另：r1 提到的 CLI 重复过滤已改为 `open_severity` 委托（`P2Debt.test_c8`） |
| r2 | `codex-r2.md` | **pass；P0 0 / P1 0 / P2 0 / P3 0** | 无待修 |

## 9. 没碰的目录 / 没做的事

- 没改 `prd/`、`arch/`、`drawings/`、`ledger/`、`reviews/`、`reqdiscuss/`、`skills/`、Git。
- **没有对仓库根跑 `codist.closure check`**；所有 `closure check` 只对
  `tests/fixtures/review/p2-debt/{closed,p2-malformed}` 两个夹具根跑过。夹具根内的
  `ledger/` 是空段，真实 `ledger/` 一个字节都没动。
- 没新增拒绝码；W-01/W-02 用既有闭集码。
- 没有 `skipTest`、空断言、删断言；没有把没跑的命令写成已跑。
- 已知边界见 `report.md`（§已知边界）。
