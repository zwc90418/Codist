# DRW-0013 T07 集成收据（M3 评审记录与端到端证据）

- **图纸**：`DRW-0013` rev1，schema `codist/drawing@6`；`drawing_hash = 1c0887e6430ab1c49301ce8c09ee89ffe702e8ad9758e9f268b162c758d5a9ef`（前 8 位 `1c0887e6`，与 `drawings/REGISTRY.json` 的 `at=2026-11-05T03:50:02.159Z` 条目一致）。
- **PRD pin**：`PRD-0001` rev17，`hash = fbf195483a3acf31a07f2e26c83204926a7fa480eea503932d7ba02649b1c447`。
- **ARCH pin**：`ARCH-0001` rev3，`hash = 42e3bd4fedbabed54f88930ecc1fb9856e445ee4866349c7a27f9e3fa9d3eeab`。
- **执行日期**：2026-11-05（Asia/Shanghai）。
- **执行者**：B5b 施工会话（DSH agent）；解释器 `py` = Python 3.12.9；`$env:PYTHONPATH='F:\codist\src'`；仓库根 `F:\codist`。
- **判据来源**：`drawings/DRW-0013.md` 的 T07 `steps[].run`（C-01…C-14）、`expected`（X-01…X-07）与 `done_when.evidence`；反例取同图 `wiring[].negative`（W-01…W-19）。
- **运行口径**：正式命令一律 strict（不带 `--no-strict`）。图纸里写 `--root .` 的步骤按派工要求写作 `--root F:\codist`；本次 cwd 就是 `F:\codist`，两者指向同一仓库根。

## 0 结论（先行）

- T07 的 14 步（C-01…C-14）**14/14 实跑，`expect_exit` 全部命中**；八个 AC 测试模块 8/8 exit 0。
- 八条 AC + `tests.test_review_record` + `tests.test_review_gate_roots` 合并复跑：**`Ran 153 tests … OK`，exit 0**。
- 全量 `py -m unittest discover -s tests`：**`Ran 1797 tests … OK`，exit 0**（与派工给出的基线 1797 一致）。
- `py -m codist.drawing check --stage full drawings/DRW-0013.md --root F:\codist` → **0 / `pass`**；`--json` 输出 `[]`。
- `py -m codist.drawing audit DRW-0013 --root F:\codist` → **0 / 0 findings**。
- `py -m codist.evaluate --root F:\codist --record reviews/PRD-0001.rev17.review.json --json` → **0**；machine **8/8（`pass_rate=1.0`）**；`review.pending[]` **空**；`review.architecture_warnings` **空**。
- X-07 人工核对见 §6；REQ-78–81 的机器化 `review.jsonl` 明确留 M4（§7）。

## 1 T07 的 14 步实跑

每条命令的原始输出（含 `EXIT=`）都已落盘，路径见“证据”列；摘要一律不超过 3 行。

| 步骤 | 命令（在 `F:\codist` 执行） | expect | actual | 关键输出摘要 | 证据 |
|---|---|---|---|---|---|
| C-01 | `py -m codist.drawing check --stage list dispatch/M3/B1c/DRW-0013.candidate.md --root F:\codist` | 0 | **0** | `pass` | [t07-c01.txt](../../M3/B5b/logs/t07-c01.txt) |
| C-02 | `py -m codist.prd_revision scan --root tests/fixtures/prd-revision-impact` | 0 | **0** | `pass`；`impact: PRD-9001 rev2→rev3`；`changed_refs: req=REQ-901, REQ-902, REQ-903; ac=AC-904` | [t07-c02.txt](../../M3/B5b/logs/t07-c02.txt) |
| C-03 | `py -m codist.evaluate --root tests/fixtures/evaluate --json` | 0 | **0** | machine 8/8、`pass_rate=1.0`；pending 2 条为夹具刻意放置（`atomicity:REQ-923`、`near-duplicate:REQ-921:REQ-922`） | [t07-c03.txt](../../M3/B5b/logs/t07-c03.txt) |
| C-04 | `py -m codist.evaluate --root tests/fixtures/prd-review --record tests/fixtures/prd-review/record.json --json` | 0 | **0** | machine 8/8；`record=true`；`pending=[]`；`architecture_warnings` 3 条（REQ-79 只告警不阻断） | [t07-c04.txt](../../M3/B5b/logs/t07-c04.txt) |
| C-05 | `py -m codist.evaluate --root tests/fixtures/hidden-review --record tests/fixtures/hidden-review/record.json --json` | 0 | **0** | machine 8/8；`record=true`；`pending=[]`；能力 1 条、`extraction_diff.items` 1 条 | [t07-c05.txt](../../M3/B5b/logs/t07-c05.txt) |
| C-06 | `py -m codist.evaluate --root tests/fixtures/arch-novice --record tests/fixtures/arch-novice/record.json --json` | 0 | **0** | machine 8/8；`record=true`；pending 1 条（`capability:cache`，`new_req` 待落需求，非失败） | [t07-c06.txt](../../M3/B5b/logs/t07-c06.txt) |
| C-07 | `py -m unittest tests.test_code_capability_trace` | 0 | **0** | `Ran 18 tests … OK` | [t07-c07.txt](../../M3/B5b/logs/t07-c07.txt) |
| C-08 | `py -m unittest tests.test_prd_revision_impact` | 0 | **0** | `Ran 13 tests … OK` | [t07-c08.txt](../../M3/B5b/logs/t07-c08.txt) |
| C-09 | `py -m unittest tests.test_evaluate` | 0 | **0** | `Ran 20 tests … OK` | [t07-c09.txt](../../M3/B5b/logs/t07-c09.txt) |
| C-10 | `py -m unittest tests.test_req_atomicity` | 0 | **0** | `Ran 10 tests … OK` | [t07-c10.txt](../../M3/B5b/logs/t07-c10.txt) |
| C-11 | `py -m unittest tests.test_req_architecture_fit` | 0 | **0** | `Ran 13 tests … OK` | [t07-c11.txt](../../M3/B5b/logs/t07-c11.txt) |
| C-12 | `py -m unittest tests.test_hidden_requirements` | 0 | **0** | `Ran 12 tests … OK` | [t07-c12.txt](../../M3/B5b/logs/t07-c12.txt) |
| C-13 | `py -m unittest tests.test_blind_extraction` | 0 | **0** | `Ran 22 tests … OK` | [t07-c13.txt](../../M3/B5b/logs/t07-c13.txt) |
| C-14 | `py -m unittest tests.test_arch_novice` | 0 | **0** | `Ran 26 tests … OK` | [t07-c14.txt](../../M3/B5b/logs/t07-c14.txt) |

C-01 按图纸钉的是候选文件 `dispatch/M3/B1c/DRW-0013.candidate.md`（与已注册的 `drawings/DRW-0013.md` 同一 `drawing_hash`）；已注册产物的 strict full check 另见 §5。

### 1.1 `expected[]` 的逐条落点

| expected | 断言 | 落点 | 实际 |
|---|---|---|---|
| X-01 | C-01 退出 0：EP-01（注册前能力棘轮） | §1 C-01 | **0** |
| X-02 | C-02 退出 0：EP-02（升版影响面扫描） | §1 C-02 | **0** |
| X-03 | C-03 退出 0：EP-03（评估器确定性 JSON） | §1 C-03 | **0** |
| X-04 | C-04 退出 0：EP-04（原子性与架构契合门） | §1 C-04 | **0** |
| X-05 | C-05 退出 0：EP-05（中间能力与盲抽取） | §1 C-05 | **0** |
| X-06 | C-06 退出 0：EP-06（非专家问答与 minimal） | §1 C-06 | **0** |
| X-07 | 八条 AC 的测试在 C-07…C-14 各跑一次并逐条记进 receipt；评审结论落进 `reviews/PRD-0001.rev17.review.json` 与 `.md`；独立评审收据在 `dispatch/DRW-0013/T07/codex-review.md` | §2、§3、§6 | 见 §6 的 5 项人工核对 |

## 2 八条 AC 到测试/入口的对照

| AC | 机器 verify（PRD rev17 的 `verify.cmd`） | 入口 | 正例 | 反例（wiring） | 反例实际 |
|---|---|---|---|---|---|
| AC-82 | `py -m unittest tests.test_code_capability_trace` | EP-01 | C-07 **0**（18 tests） | W-01/W-02：`py -m codist.drawing check --stage list tests/fixtures/capability-trace/bad/drawings/DRW-9001.md --root tests/fixtures/capability-trace/bad` | **2**，`E_DELIVERABLE_NO_REQ …/capability`（未认领能力 `code:E_NOT_IN_BASELINE`） |
| AC-85 | `py -m unittest tests.test_prd_revision_impact` | EP-02 | C-08 **0**（13 tests） | W-03/W-04：`py -m codist.prd_revision scan --root tests/fixtures/prd-revision-impact/bad` | **2**，`E_PRD_HASH_MISMATCH /prd`（`DRW-9002` 的 scope 命中 rev1→rev2 变更） |
| AC-87 | `py -m unittest tests.test_evaluate` | EP-03 | C-09 **0**（20 tests） | W-05…W-07：`py -m codist.evaluate --root tests/fixtures/evaluate/bad --json` | **2**，“输入不可用：产物根缺 drawings/ 目录” |
| AC-97 | `py -m unittest tests.test_req_atomicity` | EP-04 | C-10 **0**（10 tests） | W-08/W-09：`py -m codist.evaluate --root tests/fixtures/prd-review/bad --record tests/fixtures/prd-review/bad/record.json --json` | **2**，`E_DECISION_INCOMPLETE /atomicity/candidates/0/conclusion` |
| AC-98 | `py -m unittest tests.test_req_architecture_fit` | EP-04 | C-11 **0**（13 tests） | W-11：`py -m codist.evaluate --root tests/fixtures/prd-review/bad --record tests/fixtures/prd-review/bad/arch-fit/record.json --json` | **2**，`E_DECISION_INCOMPLETE /architecture/verdicts/0/rules` |
| AC-99 | `py -m unittest tests.test_hidden_requirements` | EP-05 | C-12 **0**（12 tests） | W-13/W-14：`py -m codist.evaluate --root tests/fixtures/hidden-review/bad --record tests/fixtures/hidden-review/bad/record.json --json` | **2**，`E_DELIVERABLE_NO_REQ /capabilities/0`（`queue` 无人生产） |
| AC-100 | `py -m unittest tests.test_blind_extraction` | EP-05 | C-13 **0**（22 tests） | W-15：`py -m codist.evaluate --root tests/fixtures/hidden-review/bad --record tests/fixtures/hidden-review/bad/blind/record.json --json` | **2**，`E_DECISION_INCOMPLETE /blind_extraction/diff/0/disposition`（`pending` 不在闭集） |
| AC-108 | `py -m unittest tests.test_arch_novice` | EP-06 | C-14 **0**（26 tests） | W-17 / W-18 / W-19（均 `--root tests/fixtures/arch-novice/bad`） | **2 / 2 / 2**：`E_DECISION_MISSING …/cost_card`、`E_FIELD_OUT_OF_RANGE …/questions/5`、`E_DECISION_MISSING …/minimal/concurrency` |

- 反例的完整命令与输出在 [B5b/logs](../../M3/B5b/logs/)：`t07-neg-ac82.txt`、`t07-neg-ac85.txt`、`t07-neg-ac87.txt`、`t07-neg-ac97.txt`、`t07-neg-ac98.txt`、`t07-neg-ac99.txt`、`t07-neg-ac100.txt`、`t07-neg-ac108-w17.txt`、`t07-neg-ac108-w18.txt`、`t07-neg-ac108-w19.txt`。
- 反例退 **2** 的口径按图纸 §2.1：`codist.evaluate` 是报告路径，输入坏（记录缺段/不可解析、产物根缺必需输入）才退 2，**有差距仍退 0**，它不是门禁。注册口的拒绝证据是 AC-97/98/99/100 的测试直接调 `prd_revision.review_gate` 的断言，不是这里的退出码。
- EP-04 的正例输出带 3 条 `architecture_warnings` 仍退 0，正好对应 REQ-79“只告警不阻断”；W-11 的坏记录退 2，对应“缺 rule 编号必须拒”。
- AC-108 的三条反例完整命令（逐条来自 `t07-neg-ac108-w17/w18/w19.txt` 的首行）：
  - `py -m codist.evaluate --root tests/fixtures/arch-novice/bad --record tests/fixtures/arch-novice/bad/record.json --json` → **2**（缺成本卡）
  - `py -m codist.evaluate --root tests/fixtures/arch-novice/bad --record tests/fixtures/arch-novice/bad/novice/record.json --json` → **2**（6 个问题）
  - `py -m codist.evaluate --root tests/fixtures/arch-novice/bad --record tests/fixtures/arch-novice/bad/minimal/record.json --json` → **2**（minimal 缺 concurrency）

## 3 评审记录与评估器（机器核对）

真实仓库根的完整命令与输出：[accept-evaluate-full.txt](../../M3/B5b/logs/accept-evaluate-full.txt)。

```
py -m codist.evaluate --root F:\codist --record reviews/PRD-0001.rev17.review.json --json
EXIT=0
```

| 字段 | 实际值 |
|---|---|
| `inputs.prd` | `PRD-0001` rev17，`fbf19548…`（与 pin 一致） |
| `inputs.drawings` | 12 张（DRW-0001/0002/0003/0004/0005/0007/0008/0009/0010/0011/0012/0013） |
| `inputs.milestones` | M1…M6 |
| `machine.passed / failed / total` | **8 / 0 / 8** |
| `machine.pass_rate` | **1.0** |
| `machine.checks` | 8 项全 pass：`prd.machine_block`、`prd.req_ac_links`、`drawing.present`、`drawing.tasks`、`drawing.milestone_known`、`drawing.prd_pin`、`drawing.scope_refs`、`baseline.entries` |
| `review.record` | `true` |
| `review.pending[]` | **`[]`（空）** |
| `review.architecture_warnings` | `[]`（空） |
| `review.capabilities` | 3 条（`codist.dispatch` / `codist.flow_model` / `codist.note`，均为 `infrastructure`） |
| `review.capability_producers` | 3 条，与上述能力一一对应（由真实图纸 `produces[]` 派生，不拿记录自身当生产者） |
| `review.extraction_diff` | `schema=codist/extraction-diff@1`，2 条差异，带 `input_hash` 与锚点排序 |

评审记录本体（M3 临时形态）：

- `reviews/PRD-0001.rev17.review.json`：`artifact{kind:prd,id:PRD-0001,rev:17,hash:fbf19548…}`；`reviewer{by:codex, read_prd:false, read_first_extraction:false}`；`atomicity.candidates` **86** 条（全部 `split`，带 owner/due 与正文义务）；`architecture.verdicts` **90** 条（覆盖全部 REQ，`rules[]` 非空）；`capabilities` **3** 条；`blind_extraction{at:2026-11-03T00:00:00Z, diff:2}`。
- `reviews/PRD-0001.rev17.review.md`：同一条记录的人类可读投影（216 行）。
- 形状门：`py -m unittest tests.test_review_record` → **0**（`Ran 14 tests … OK`，[日志](../../M3/B5b/logs/accept-review-record.txt)）；`py -m unittest tests.test_review_gate_roots` → **0**（`Ran 5 tests … OK`，[日志](../../M3/B5b/logs/accept-review-gate-roots.txt)）。

## 4 T07 交付物与代码/评审收据的落点

| 交付物 | 路径 | 本收据对应 |
|---|---|---|
| D-01 receipt | `dispatch/DRW-0013/T07/receipt.md` | 本文件 |
| D-02 评审记录（机器） | `reviews/PRD-0001.rev17.review.json` | §3 |
| D-03 评审记录（人读） | `reviews/PRD-0001.rev17.review.md` | §3 |
| D-04 codex 评审收据 | `dispatch/DRW-0013/T07/codex-review.md` | §6.3 |

REQ-78/79/80/81/89 的人工评审与 codex 收据落点：

| 判据 | 记录段 | codex 收据 |
|---|---|---|
| REQ-78 原子性（AC-97） | `atomicity.candidates[]`（86 条，全部 `split`） | `dispatch/M3/B1c/codex-fix-10.md` + `dispatch/DRW-0013/T07/codex-review.md` |
| REQ-79 架构契合（AC-98） | `architecture.verdicts[]`（90 条，`rules[]`） | 同上 |
| REQ-80 中间能力（AC-99） | `capabilities[]`（3 条，均 `infrastructure` 且有 producer） | 同上 |
| REQ-81 独立抽取（AC-100） | `blind_extraction{}`（`at`、`diff`、`extractions`） | 同上 |
| REQ-89 非专家问答（AC-108） | `architecture_novice{}` | 同上 |

## 5 全量测试与门禁

| 命令 | exit | 结果 | 证据 |
|---|---|---|---|
| `py -m codist.drawing check --stage full drawings/DRW-0013.md --root F:\codist` | **0** | `pass`（strict，无 `--no-strict`）；`--json` 为 `[]` | [accept-check.txt](../../M3/B5b/logs/accept-check.txt) |
| `py -m codist.drawing audit DRW-0013 --root F:\codist` | **0** | `pass：0 findings`；`--json` 的 `findings` 为 `[]` | [accept-audit.txt](../../M3/B5b/logs/accept-audit.txt) |
| `py -m codist.prd_revision scan --root F:\codist` | **0** | `pass` | [accept-scan.txt](../../M3/B5b/logs/accept-scan.txt) |
| `py -m unittest <8 条 AC 模块 + test_review_record + test_review_gate_roots>` | **0** | `Ran 153 tests … OK` | [accept-ac-plus-review.txt](../../M3/B5b/logs/accept-ac-plus-review.txt) |
| `py -m unittest discover -s tests` | **0** | **`Ran 1797 tests … OK`**（232.455 s） | [full-suite.txt](../../M3/B5b/logs/full-suite.txt) |
| `py -m codist.evaluate --root F:\codist --record reviews/PRD-0001.rev17.review.json --json` | **0** | machine 8/8、pending 空 | [accept-evaluate-full.txt](../../M3/B5b/logs/accept-evaluate-full.txt) |

## 6 X-07 人工核对项

X-07 是 `kind: manual`，不绑 `run`。逐项核对如下：

1. **14 步是否真跑**：是。C-01…C-14 的原始输出与退出码都在 [B5b/logs](../../M3/B5b/logs/)（`t07-c01.txt` … `t07-c14.txt`），命令与图纸 `steps[].run.cmd` 逐条对应（`--root .` 统一为 `--root F:\codist`）。
2. **8 条 AC 的退出码是否落在本收据**：是，§2 的正例/反例两列都写了实际退出码；8 个正例全部 0，反例全部 2。
3. **评审记录是否机器可读且通过**：是，§3；`tests.test_review_record` 14 tests OK、`evaluate` machine 8/8、pending 空。
4. **独立评审收据是否存在**：是，见 §6.3 与 `dispatch/DRW-0013/T07/codex-review.md`；候选图纸的十轮 codex 复审结论为 `P0=0 / P1=0 / P2=0`（`dispatch/M3/B1c/codex-fix-10.md`）。收据级第 1 轮曾指出该文件尚不存在（P1），本轮已补齐并在补齐后重跑。
5. **人工结论是否被写成机器通过**：否。REQ-78–81 的语义判断（该不该拆/并、是否 fit、能力归宿是否合理、盲抽取是否独立）仍标为评审结论；本收据只转录机器可复核的形状、覆盖与退出码。

## 6.3 收据级只读 codex 复核

- 复核任务：`dispatch/M3/B5b/codex-task.md`。
- 复核输出：`dispatch/M3/B5b/codex.md`（只读、未改任何文件）；第 1 轮存档 `dispatch/M3/B5b/codex-round1.md`。
- 复核要求：核对“命令是否真跑、退出码是否与记录一致、AC 对照是否自洽”。
- 第 1 轮：**`P0=1 P1=1 P2=0`** —— P0 为 C-05 的 `extraction_diff.items` 写成 2 条（实际 1 条，已改）；P1 为 `dispatch/DRW-0013/T07/codex-review.md` 当时尚不存在（本轮已补齐）。
- 第 2 轮（重跑）：结论以 `dispatch/M3/B5b/codex.md` 首行为准；最终计数见 `dispatch/M3/B5b/DONE.md`。修复动的是 §1 C-05 的数字、§6/§6.3 的复核记录措辞，以及补建独立评审收据 `dispatch/DRW-0013/T07/codex-review.md`；未改 `logs/` 下的原始机器证据。

## 7 边界：REQ-78–81 的机器化 `review.jsonl` 留 M4

- M3 不建 `reviews/review.jsonl`（ROADMAP D2）。本图只产出**临时形态** `reviews/PRD-0001.rev17.review.json` + 同批 `reviews/PRD-0001.rev17.review.md`。
- M4 把同一条记录迁成 `review.jsonl`：**字段名不变，只换容器**；本收据里的字段路径在迁移后仍可逐条对照。
- PRD 注册口的 `gate_findings` 接线、`E_REVIEW_*` 专用码登记同样留 M4；M3 复用既有裁决/八问/追溯码（图纸 §3）。
- 本收据只覆盖 T07 的集成核对，不回写 T01–T06 的实现结论，也不把任何人工判断升级成机器门禁。

## 8 写权与只读核对

- 本轮只写 `dispatch/DRW-0013/T07/**` 与 `dispatch/M3/B5b/**`；未写 `drawings/**`、`prd/**`、`arch/**`、`reqdiscuss/**`、`ledger/**`，未做 Git 写操作。
- `drawing check --stage full` 在已注册的同 hash 产物上是只读幂等操作；运行后 `git status` 只有 `dispatch/DRW-0013/T07/` 与 `dispatch/M3/B5b/` 下的新增文件，`drawings/` 与 `ledger/` 无变化。
- `evaluate` 只读 PRD、图纸、里程碑表与显式基线；同一输入两次输出逐字节一致（`tests.test_evaluate` 的断言），不写产物、不改账本。
