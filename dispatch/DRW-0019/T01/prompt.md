# DRW-0019 / T01（rev4）：P0–P3 债务、p2 清单与收口门、提示词口径

你是本仓施工 worker。工作区 `F:\codist`（Windows，Python 3.12，只用标准库）。
图纸 `drawings/DRW-0019.md` **rev4** 已注册（账本 seq240），T01 是它的第一个任务。
本任务认领 **AC-22 / AC-26 / AC-73**（REQ-15 / REQ-18 / REQ-57）。

## 一、现在的事实（我实测）

| 项 | 现状 |
|---|---|
| `src/codist/findings.py` | 不存在 |
| `src/codist/prompts/review.md` | 不存在（AC-22 的 `file` 判据要求含「跨门槛」） |
| `tests/test_findings.py` / `test_review_policy.py` / `test_review_closure.py` | 都不存在 |
| `tests/review_debt/`（red 探针） | 不存在 |
| `tests/fixtures/review/p2-debt/` | 不存在（含 `closed` 与 `p2-malformed` 两个夹具根） |
| `py -m codist.review_debt check` | exit 0：22 条，未清 22 条（这是 T01 要接的债务来源） |
| 相关门 | `drawing check`（DRW-0016/0019）、`prd check`（0 block）、`plan`、`claims`、`registry` 全 exit 0；全量 **2604 tests OK** |

T01 的 7 条步骤证据（图里写死，命令不许改）：

```
C-01 red   py -m unittest tests.review_debt.open_p2.Probe.test_c1_list_open            expect 1
C-02 green py -m unittest tests.test_findings.P2Debt                                   expect 0
C-03 green py -m codist.findings --severity p2 --open                                  expect 0
C-04 green py -m unittest tests.test_review_policy.ReviewPrompt                         expect 0
C-05 red   py -m unittest tests.review_debt.closure_gate.Probe.test_c1_p2_open_rejected expect 1
C-06 green py -m unittest tests.test_review_closure                                    expect 0
C-07 green py -m codist.closure check --milestone M6 --root tests/fixtures/review/p2-debt/closed  expect 0
```

## 二、交付物（图的 D-01…D-09，按这些名字与归宿实现）

- `src/codist/prompts/review.md`（**D-01**）：P0–P3 四档口径原文 + 「不确定时按跨门槛取高」
  （P0/P1→P0、P1/P2→P1、P2/P3→P2）；AC-22 的判据是"文件存在且含「跨门槛」"。
- `src/codist/findings.py`（**D-02**）：`codist.findings` 薄 CLI：`--severity` 闭集 p0…p3、
  `--open` 只列未关闭；判定与清单**委托** `review_debt`，不在 CLI 里写第二套口径。
- `src/codist/review_debt.py`（**D-03**）：p2 清单读取与核销；**不存在** p2→p3 自动降级；
  `closure_gate` 判 p1/p2 未关闭、p3 未转 owner+到期欠账 → 拒（W-02 的目标符号）。
- `tests/test_findings.py`（**D-05**）：`P2Debt`、`AutoDowngradeProbe` + CLI 反例
  （severity 越界退 2）。`tests/test_review_policy.py`（**D-04**）：`ReviewPrompt.test_c1_p0_p3_prompt`
  与 `PolicyDrift`。`tests/test_review_closure.py`（**D-06**）：`ClosureGate` 与 `P2OpenBlocks`。
- `tests/fixtures/review/p2-debt/`（**D-07**）：p2 未关闭 / p2 已核销 / p3 只写在 review.md 三组输入，
  外加两个夹具根 `closed`（债务清零、收口可过）与 `p2-malformed`（形状坏）。
  夹具根要能真的跑起 `closure check`（可复用 `tests/fixtures/close-cycle` 的形状，但只读参考、不修改它）。
- `tests/review_debt/open_p2.py`、`tests/review_debt/closure_gate.py`（**D-09**）：red 探针，
  方法名 `Probe.test_c1_*`；配 `tests/review_debt/__init__.py` 让 `-m unittest tests.review_debt.open_p2.Probe.test_c1_list_open` 能解析。
- `dispatch/DRW-0019/T01/receipt.md`（**D-08**）：逐条命令与退出码、p2 清单前后对照、收口门三态、提示词原文引用。

## 三、必须真跑的"活证据"（rev4 新口径，不许只写声明）

施工完成后逐条跑并把 `exit` 与 `stderr` 首行码贴进收据：

| 编号 | 命令 | 期望 |
|---|---|---|
| EP-01 e2e | `py -m codist.findings --severity p2 --open` | exit 0 |
| W-01 负例 | `py -m codist.findings --severity p9 --open` | exit 2，首行 `E_FIELD_OUT_OF_RANGE` |
| EP-02 e2e / C-07 | `py -m codist.closure check --milestone M6 --root tests/fixtures/review/p2-debt/closed` | exit 0 |
| W-02 负例 | `py -m codist.closure check --milestone M6 --root tests/fixtures/review/p2-debt/p2-malformed` | exit 2，首行 `E_REVIEW_DEBT_SHAPE` |

**红线**：`codist.closure check` 会执行证据命令。**只许对 `tests/fixtures/review/p2-debt/` 下的夹具根跑，
绝对不许对仓库根（`--root .` 或省略）跑**——上一轮就有人误跑，触发了一条 `prd.resigned` 并改写了
`tests/fixtures/audit/resign/PRD-0001.md`，事后只能靠恢复账本收场。你可以用 `--root` 指夹具根，
可以在夹具根里造最小里程碑，但不要碰真实 `ledger/`。

## 四、能力表联动（本轮允许的唯一 docs 例外）

新增 `codist.findings` CLI 会让 `tests/test_code_capability_trace.py` 失败（它要求
`docs/capability-baseline.json` 与当前 CLI 枚举逐条相等，且冻结摘要匹配）。本轮**允许**：
- 在 `docs/capability-baseline.json` **追加**新能力条目（`kind=cli`、`claimed_by` 指 AC-26 或本图、
  `owner`、`due`），**不许删/改既有条目**，同步 `ratchet.total`；
- 更新 `tests/test_code_capability_trace.py` 里的 `FROZEN_BASELINE_DIGEST`（显式改冻结摘要，不许只改测试断言方向）。
除此之外 `docs/` 不许动。

## 五、硬规矩

1. 只写：`src/codist/`、`tests/`、`docs/capability-baseline.json`、`tests/test_code_capability_trace.py` 的冻结摘要、`dispatch/DRW-0019/T01/`。
2. 不碰 `prd/`、`arch/`、`drawings/`、`ledger/`（证据命令只读；夹具根在 `tests/fixtures/` 下另说）、`reviews/`。
3. 不 Git（不 add/commit/reset/checkout/clean）。
4. 不伪造证据；不把没跑的写成已跑；`gates.log` 只许命令/工具追加（`out=` + sha256、`ANNOTATION` 不写精确时刻）。
5. 不许用 `skipTest`/空断言/删断言凑绿；p2 不许自动降级成 p3；不许只把债务写在 review.md 里。
6. 报告只能在评审产物落盘后写：`codex-r*.md` 存在前只写 `blocked.md`；`report.md` 首行 `STATUS: done`。
7. 卡住写 `dispatch/DRW-0019/T01/propose.md`：`propose(repair|fix-only|continue)` + 理由 + 需要的决定。

## 六、要读的文件

- `drawings/DRW-0019.md` rev4：T01 的 deliverables / must_not / traces，以及 §4.1–4.2（入口与八条边的口径）。
- `prd/PRD-0001.md`：REQ-15 / REQ-18 / REQ-57 与 AC-22 / AC-26 / AC-73 原文。
- `src/codist/review_debt.py`（既有 22 条债清单）、`src/codist/closure.py` 的 `_run_cases` 与 `_impact_hold_findings`、
  `src/codist/closure_model.py`、`src/codist/review_placeholder.py`、`src/codist/__main__.py` 的 `FORWARD`。
- `tests/fixtures/close-cycle/`（收口夹具的既有形状）、`tests/fixtures/review/`（如不存在就新建）。

## 七、证据（每条 `> run/NN-*.out 2>&1`，按硬规矩 4 追加 `gates.log`）

```bat
set PYTHONPATH=src
set PYTHONIOENCODING=utf-8
py -m unittest tests.test_findings tests.test_review_policy tests.test_review_closure -v  > run/01-tests.out 2>&1
py -m unittest tests.review_debt.open_p2 tests.review_debt.closure_gate -v                > run/02-red-probes.out 2>&1
py -m codist.findings --severity p2 --open                                               > run/03-findings.out 2>&1
py -m codist.findings --severity p9 --open                                               > run/04-findings-neg.out 2>&1
py -m codist.closure check --milestone M6 --root tests/fixtures/review/p2-debt/closed      > run/05-closure-closed.out 2>&1
py -m codist.closure check --milestone M6 --root tests/fixtures/review/p2-debt/p2-malformed > run/06-closure-malformed.out 2>&1
py -m codist.drawing check drawings/DRW-0019.md --stage list                              > run/07-drawing19.out 2>&1
py -m codist.drawing check drawings/DRW-0016.md --stage list                              > run/08-drawing16.out 2>&1
py -m codist.prd check prd/PRD-0001.md                                                    > run/09-prd.out 2>&1
py -m codist.plan --check                                                                 > run/10-plan.out 2>&1
py -m codist.claims check                                                                 > run/11-claims.out 2>&1
py -m codist.drawing registry rebuild --check                                             > run/12-registry.out 2>&1
py -m codist.review_debt check                                                            > run/13-debt.out 2>&1
py -m unittest discover -s tests -t .                                                     > run/14-unittest-all.out 2>&1
```

口径：01/02/03/05/07/08/09/10/11/12/13/14 全 exit 0；**04/06 必须 exit 2 且首行码对**
（`E_FIELD_OUT_OF_RANGE` / `E_REVIEW_DEBT_SHAPE`）；C-01/C-05 两个 red 探针单独跑必须 exit 1。

## 八、自评审（必须；评审未落盘不得写 done）

`review-task-r1.md`：让评审者只读审查——①p2 清单是否真从 `review_debt` 读、有没有第二套口径；
②有没有 p2→p3 自动降级路径；③`closure_gate` 是否真拒 p1/p2 未关闭与 p3 无 owner/due；
④提示词是否含「跨门槛取高」原文且与策略常量同源；⑤W-01/W-02 的码是否字面成立；
⑥能力表只追加没删改、冻结摘要显式更新；⑦有没有跳过真实根跑 closure。
**评审者只读、不跑测试套件。**

```bat
Get-Content dispatch/DRW-0019/T01/review-task-r1.md -Raw -Encoding UTF8 | codex exec --skip-git-repo-check -m gpt-6-astra -c model_reasoning_effort="high" -s read-only -C F:\codist -o dispatch/DRW-0019/T01/codex-r1.md -
```

P0/P1/P2 修完再复审，直到 0/0/0（P3 记录）。

## 九、回执

- `dispatch/DRW-0019/T01/receipt.md`：逐条改动 → `file:line` → 依据；7 条步骤证据 + 4 条活证据的 exit/码；
  p2 清单前后对照；收口门三态；能力表追加条目；没碰的目录；没 Git。
- `dispatch/DRW-0019/T01/report.md`（首行 `STATUS: done`）：结论、证据表、全量 `Ran/OK`、评审计数、
  已知边界、没做的。
- 写完 report 后给督导发：
  `py scripts/send_session.py --session-id session-5e9d7bf4-5488-4182-b7fd-4454d82028e6 --text "DRW-0019/T01 done: dispatch/DRW-0019/T01/report.md"`
