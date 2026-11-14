# DRW-0019 / T03（rev4）：规则注入、skill 漂移自检、进度报告派生

你是本仓施工 worker。工作区 `F:\codist`（Windows，Python 3.12，只用标准库）。
图纸 `drawings/DRW-0019.md` rev4 已注册（seq240）；T01 已完成（`d0e240c`，含 `codist.findings`、
`prompts/review.md`、p2 收口门）。本任务认领 **AC-40 / AC-41 / AC-42 / AC-43 / AC-46 / AC-47 / AC-48**
（REQ-29 / REQ-30 / REQ-31 / REQ-33），依赖 T01。

## 一、现在的事实（我实测）

- `src/codist/rules.py` 不存在；`src/codist/doctor.py`、`src/codist/plan.py` 存在但没有规则块注入/`--skills` 自检/报告形状约束。
- `tests/test_rules_injection.py`、`tests/test_skills_inventory.py`、`tests/test_plan_report.py` 都不存在；
  `tests/doctor/`、`tests/plan/`、`tests/fixtures/{rules,plan,skills}/` 都不存在。
- `skills/` 现状：只有 `skills/codist-flow/SKILL.md`（310 行）；D-12 要求新增 router（≤50 行）与
  requirements / prd / review / supervisor 四片（各 ≤200 行）。
- 门：`drawing check` 两图 pass、`prd check` 0 block、`plan --check`、`claims`、`registry 109` 全 exit 0；
  全量 **2638 tests OK**；`review_debt check` 22 条未清。

T03 的 12 条步骤证据（图里写死，命令不许改）：

```
C-01 red   py -m unittest tests.doctor.rules_check.Probe.test_c1_stale_version   expect 1
C-02 green py -m unittest tests.test_rules_injection.RuleCheck                    expect 0
C-03 green py -m codist.rules check                                               expect 0
C-04 green py -m unittest tests.test_rules_injection.RuleBlock                     expect 0
C-05 red   py -m unittest tests.plan.check.Probe.test_c1_byte_equal                expect 1
C-06 green py -m unittest tests.test_plan_report.ProgressReport                    expect 0
C-07 green py -m codist.plan --check                                              expect 0
C-08 green py -m unittest tests.test_plan_report.StaleReport                       expect 0
C-09 green py -m unittest tests.test_plan_report.ReportShape                       expect 0
C-10 red   py -m unittest tests.doctor.skills_check.Probe.test_c1_skill_drift       expect 1
C-11 green py -m unittest tests.test_skills_inventory                              expect 0
C-12 green py -m codist.doctor --skills                                            expect 0
```

## 二、交付物（D-01…D-14，按图里的名字与归宿）

- `src/codist/rules.py`（D-01）：`codist.rules` 薄 CLI，`check` 读规则块并输出版本/digest 四态
  （无块 / 一致 / 过期 / 形状坏）；注入与判定委托 `doctor`；**判断不了项目实际用哪个规则文件时
  不许默认 AGENTS.md，必须阻塞并问人**。
- `src/codist/doctor.py`（D-02）：四种候选文件检测、按标记替换、版本+digest、首次接入未确认阻塞；
  `--skills` 列五片与路由并核对 skill 引用的模块/子命令/flag 是否存在（漂移即拒）。
- `src/codist/plan.py`（D-03）：进度报告纯 markdown 表格、六档状态按 traces 派生、**不取墙钟**；
  `--check` 逐字节复算；BOM / 代码围栏 / 合法编码但内容过期都要拒。
- 测试（D-04/D-05/D-06）：`test_rules_injection`（RuleBlock / RuleCheck / UnconfirmedProbe）、
  `test_skills_inventory`（SkillInventory / SkillDrift）、`test_plan_report`
  （ProgressReport / ReportShape / StaleReport / CodeFenceProbe）。
- 夹具（D-07/D-08/D-09）：`tests/fixtures/rules/`（只有 AGENTS.md / 只有 CLAUDE.md / 无规则文件 /
  过期块 / 缺 version|digest 五组）、`tests/fixtures/plan/`（干净 / 带 BOM / 带代码围栏）、
  `tests/fixtures/skills/`（齐全 / 缺一片 / 路由超 50 行 / 引用不存在命令）。
- `skills/`（D-12）：新建 router（≤50 行）+ requirements / prd / review / supervisor 四片（各 ≤200 行），
  每片能整篇读完、不含契约正文（码表/字段表指向 docs 或校验器）、写明一次只加载一片。
  **不许改** `skills/codist-flow/SKILL.md`（`tests/test_skill_tutorial_matches_tool.py` 的 26 条防漂移依赖它）。
- `dispatch/M6/manual.jsonl`（D-10）：AC-40/43/46/47 四条人工判定记录的**骨架**（`status=open`、
  `by`/`at`/`evidence` 留空）；人工判定本身由督导在 M6 收口前填，你不要写成已通过。
- `tests/doctor/rules_check.py`、`tests/doctor/skills_check.py`（D-13）与 `tests/plan/check.py`（D-14）：
  red 探针，`Probe.test_c1_*`，配 `__init__.py` 让 `-m unittest tests.doctor.rules_check.Probe.test_c1_stale_version` 能解析。
- `dispatch/DRW-0019/T03/receipt.md`（D-11）。

## 三、必须真跑的"活证据"（rev4 新口径）

| 编号 | 命令 | 期望 |
|---|---|---|
| EP-05 | `py -m codist.rules check` | exit 0 |
| W-06 | `py -m codist.rules check --root tests/fixtures/rules/missing-version` | exit 2，首行 `E_FIELD_MISSING` |
| EP-06 | `py -m codist.plan --check` | exit 0 |
| W-07 | `py -m codist.plan --check --root tests/fixtures/plan/bom` | exit 2，首行 `E_DOC_BOM` |
| EP-07 | `py -m codist.doctor --skills` | exit 0 |
| W-08 | `py -m codist.doctor --skills --root tests/fixtures/skills/over-limit` | exit 2，首行 `E_FIELD_OUT_OF_RANGE` |

三个负例的码与首行必须与图一致；跑不通就说明实现与图不符，改实现、不改图。

## 四、允许的两处例外

1. **能力表联动**：新增 `codist.rules`（以及 `--root` 等新旗标）会让
   `tests/test_code_capability_trace.py` 失败。允许在 `docs/capability-baseline.json` **追加**条目
   （`claimed_by` 指 AC-41 / AC-48 或本图、`owner`、`due`），**不许删改既有条目**，同步 `ratchet.total`，
   并显式更新 `tests/test_code_capability_trace.py` 的 `FROZEN_BASELINE_DIGEST` 与
   `tests/test_capability_claim_binding.py` 的计数断言（只改计数，不改判据方向）。
2. **PROGRESS 重生成**：若 `plan.py` 的改动使派生结果变化，允许跑一次
   `py -m codist.plan --write`；receipt 里贴前后 `git diff docs/PROGRESS.md`，
   **不许手改** `docs/PROGRESS.md` 的任何一行。除此之外 `docs/` 不动。

## 五、硬规矩

1. 只写：`src/codist/`、`tests/`、`skills/`、`dispatch/M6/manual.jsonl`、`dispatch/DRW-0019/T03/`、
   以及上面 §4 明列的两个例外文件。
2. 不碰 `prd/`、`arch/`、`drawings/`、`ledger/`、`reviews/`；**不许对真实仓库根跑 `codist.closure check`**
   （它会执行证据命令并可能写账本；夹具根也不行——本轮不需要）。
3. 不 Git（不 add/commit/reset/checkout/clean）。
4. 不伪造证据；`gates.log` 只许命令/工具追加（`out=` + sha256、`ANNOTATION` 不写精确时刻）。
5. 不许用 `skipTest`/空断言/删断言凑绿；AC-40/43/46/47 的机器半不许写成"人工已判定"。
6. 报告只能在评审产物落盘后写：`codex-r*.md` 存在前只写 `blocked.md`；`report.md` 首行 `STATUS: done`。
7. 卡住写 `dispatch/DRW-0019/T03/propose.md`：`propose(repair|fix-only|continue)` + 理由 + 需要的决定。

## 六、要读的文件

- `drawings/DRW-0019.md` rev4：T03 的 deliverables / must_not / traces，§4.1–4.2 的入口与八条边口径。
- `prd/PRD-0001.md`：AC-40/41/42/43/46/47/48 与 REQ-29/30/31/33 原文。
- 既有实现：`src/codist/plan.py`、`src/codist/doctor.py`、`src/codist/review_debt.py`、
  `src/codist/__main__.py`（FORWARD）、`src/codist/codes.py`。
- `skills/codist-flow/SKILL.md`（只读；新 router 的分片约定要对齐它）、`tests/test_skill_tutorial_matches_tool.py`。
- `tests/fixtures/executability/`、`tests/fixtures/prd/`（夹具根形状可参考）。

## 七、证据（每条 `> run/NN-*.out 2>&1`，按硬规矩 4 追加 `gates.log`）

```bat
set PYTHONPATH=src
set PYTHONIOENCODING=utf-8
py -m unittest tests.test_rules_injection tests.test_skills_inventory tests.test_plan_report -v > run/01-tests.out 2>&1
py -m unittest tests.doctor.rules_check.Probe.test_c1_stale_version                            > run/02-red-rules.out 2>&1
py -m unittest tests.plan.check.Probe.test_c1_byte_equal                                      > run/03-red-plan.out 2>&1
py -m unittest tests.doctor.skills_check.Probe.test_c1_skill_drift                            > run/04-red-skills.out 2>&1
py -m codist.rules check                                                                      > run/05-rules.out 2>&1
py -m codist.rules check --root tests/fixtures/rules/missing-version                          > run/06-rules-neg.out 2>&1
py -m codist.plan --check                                                                     > run/07-plan.out 2>&1
py -m codist.plan --check --root tests/fixtures/plan/bom                                      > run/08-plan-neg.out 2>&1
py -m codist.doctor --skills                                                                  > run/09-skills.out 2>&1
py -m codist.doctor --skills --root tests/fixtures/skills/over-limit                          > run/10-skills-neg.out 2>&1
py -m codist.drawing check drawings/DRW-0019.md --stage list                                  > run/11-drawing19.out 2>&1
py -m codist.prd check prd/PRD-0001.md                                                        > run/12-prd.out 2>&1
py -m codist.claims check                                                                     > run/13-claims.out 2>&1
py -m codist.drawing registry rebuild --check                                                 > run/14-registry.out 2>&1
py -m unittest discover -s tests -t .                                                         > run/15-unittest-all.out 2>&1
```

口径：01/05/07/09/11/12/13/14/15 exit 0；02/03/04 三个 red 探针按图 **exit 1**；
06/08/10 必须 exit 2 且首行码分别是 `E_FIELD_MISSING` / `E_DOC_BOM` / `E_FIELD_OUT_OF_RANGE`。

## 八、自评审（必须；评审未落盘不得写 done）

`review-task-r1.md`：让评审者只读审查——①规则文件判断不了时是否阻塞而不是默认 AGENTS.md；
②重复注入是否真的不留第二份；③过期块是否报过期而不是静默使用；④`plan --check` 是否逐字节、是否取墙钟、
是否可能写 PROGRESS；⑤`--skills` 的漂移判据是否真判 skill→工具；⑥五片 skill 的行数/无契约正文/一次一片；
⑦人工 AC 的骨架是否只是骨架（没有冒充已判定）；⑧能力表只追加没删改、冻结摘要与计数显式更新。
**评审者只读、不跑测试套件。**

```bat
Get-Content dispatch/DRW-0019/T03/review-task-r1.md -Raw -Encoding UTF8 | codex exec --skip-git-repo-check -m gpt-6-astra -c model_reasoning_effort="high" -s read-only -C F:\codist -o dispatch/DRW-0019/T03/codex-r1.md -
```

P0/P1/P2 修完再复审，直到 0/0/0（P3 记录）。

## 九、回执

- `dispatch/DRW-0019/T03/receipt.md`：逐条改动 → `file:line` → 依据；12 条步骤证据 + 6 条活证据的
  exit/码；规则四态对照；两次生成字节对照；skill 行数与漂移清单；能力表追加条目；没碰的目录；没 Git。
- `dispatch/DRW-0019/T03/report.md`（首行 `STATUS: done`）：结论、证据表、全量 `Ran/OK`、评审计数、
  已知边界、没做的。
- 写完 report 后给督导发：
  `py scripts/send_session.py --session-id session-5e9d7bf4-5488-4182-b7fd-4454d82028e6 --text "DRW-0019/T03 done: dispatch/DRW-0019/T03/report.md"`
