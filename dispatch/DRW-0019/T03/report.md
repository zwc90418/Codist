STATUS: done

# DRW-0019 / T03 完工报告

## 1. 结论

T03（AC-40 / AC-41 / AC-42 / AC-43 / AC-46 / AC-47 / AC-48；REQ-29 / 30 / 31 / 33）按
`drawings/DRW-0019.md` rev4 交付完毕：**12 条步骤证据 + 6 条活证据全部符合图里的
exit 与首行码**，全量 `Ran 2743 tests / OK`，只读评审 r16 给出 **P0 0 / P1 0 / P2 0 / P3 0 pass**。

- 规则注入：`codist.rules check` 四态（OK / STALE / DRIFT / MISSING），STALE 退出 2、
  不静默使用；注入按标记原地替换、重复注入字节相同、判断不了规则文件时阻塞问人、
  首次接入未确认阻塞 `BLOCK_CONFIRM_REQUIRED`。
- 进度报告：`codist.plan --check` 逐字节复算，BOM / 非法编码 / 代码围栏在派生之前拒绝，
  两次生成字节相同，不取墙钟。
- skill：五片 + 一片路由齐全（45/70/93/54/58 行，路由 36 行），`doctor --skills` 用**真实
  argparse** 逐条核对 31 条命令，漂移即 `SKILL_DRIFT` 退出 2。

## 2. 12 条步骤证据（命令逐字取自图纸）

| 步骤 | 命令 | exit | 证据 |
|---|---|---|---|
| C-01 red | `py -m unittest tests.doctor.rules_check.Probe.test_c1_stale_version` | **1** | `run/C-01.out` |
| C-02 green | `py -m unittest tests.test_rules_injection.RuleCheck` | 0 | `run/C-02.out`（9 tests） |
| C-03 green | `py -m codist.rules check` | 0 | `run/C-03.out` |
| C-04 green | `py -m unittest tests.test_rules_injection.RuleBlock` | 0 | `run/C-04.out`（13 tests） |
| C-05 red | `py -m unittest tests.plan.check.Probe.test_c1_byte_equal` | **1** | `run/C-05.out` |
| C-06 green | `py -m unittest tests.test_plan_report.ProgressReport` | 0 | `run/C-06.out`（7 tests） |
| C-07 green | `py -m codist.plan --check` | 0 | `run/C-07.out` |
| C-08 green | `py -m unittest tests.test_plan_report.StaleReport` | 0 | `run/C-08.out`（4 tests） |
| C-09 green | `py -m unittest tests.test_plan_report.ReportShape` | 0 | `run/C-09.out`（5 tests） |
| C-10 red | `py -m unittest tests.doctor.skills_check.Probe.test_c1_skill_drift` | **1** | `run/C-10.out` |
| C-11 green | `py -m unittest tests.test_skills_inventory` | 0 | `run/C-11.out`（60 tests） |
| C-12 green | `py -m codist.doctor --skills` | 0 | `run/C-12.out` |

## 3. 六条活证据

| 编号 | 命令 | exit | 首行码 |
|---|---|---|---|
| EP-05 | `py -m codist.rules check` | 0 | — |
| W-06 | `py -m codist.rules check --root tests/fixtures/rules/missing-version` | **2** | `E_FIELD_MISSING` |
| EP-06 | `py -m codist.plan --check` | 0 | — |
| W-07 | `py -m codist.plan --check --root tests/fixtures/plan/bom` | **2** | `E_DOC_BOM` |
| EP-07 | `py -m codist.doctor --skills` | 0 | — |
| W-08 | `py -m codist.doctor --skills --root tests/fixtures/skills/over-limit` | **2** | `E_FIELD_OUT_OF_RANGE` |

三个码都在 `KNOWN_REJECT_CODES` 闭集内，没有新造码。

## 4. 全量与门

| 命令 | exit | 结果 |
|---|---|---|
| `py -m unittest discover -s tests -t .` | 0 | **Ran 2743 tests / OK**（派工基线 2638 + 本轮新增 105） |
| `py -m codist.drawing check drawings/DRW-0019.md --stage list` | 0 | `pass` |
| `py -m codist.prd check prd/PRD-0001.md` | 0 | 0 block（117 基线 warn，与派工基线一致） |
| `py -m codist.claims check` | 0 | 无输出 |
| `py -m codist.drawing registry rebuild --check` | 0 | `drawings/REGISTRY.json 与账本一致：109 条` |

证据哈希：`run/gates.log` 27 行（15 条 §七 + 12 条步骤），`out=` 与 `sha256=` 对应当前文件。

## 5. 评审

| 轮 | 结论 | 本轮处置要点 |
|---|---|---|
| r1 | 0/4/2 | 严格读规则文件、整行扫开关、开关按子命令归属、契约正文、字节证据 |
| r2 | 0/3/0 | 多候选读失败阻塞、循环条件开关、嵌套子命令；red 探针转 P3 |
| r3 | 0/2/1 | `check_skills` 接入、统一入口挂目标树、前置开关 arity |
| r4 | 0/2/0 | 派生开关 `--no-*`、`--help`、按 arity 消费 |
| r5 | 0/2/0 | 父层 `--help`、缺值时停在 option-like token |
| r6 | 0/2/2 | 短开关、开关出现层级、引号分词、唯一前缀缩写 |
| r7 | 0/2/2 | `--flag=value`、引号值、`--he`、`--` |
| r8 | 0/3/2 | **判据整层换成真实 argparse**（截获 parser + `parse_known_args`） |
| r9 | 0/3/2 | 围栏/转义/控制符/统一入口 help |
| r10 | 0/5/1 | 明确契约 + fail-closed（不模拟 shell） |
| r11 | 0/3/1 | 代码范围 `#`、行内 span 范围、围栏类型/长度、单引号反斜杠 |
| r12 | 0/1/0 | 反引号围栏的 info string 规则 |
| r13 | 0/0/1 | 孤立反引号回退 |
| r14 | 0/1/0 | 转义反引号 |
| r15 | 0/1/0 | span 内反斜杠 |
| r16 | **0/0/0 pass** | 收窄契约：删掉 Markdown 解析层 |

每轮结论原文在 `dispatch/DRW-0019/T03/codex-r{1..16}.md`；唯一需要督导裁决的一条
（red 探针合同）在 `propose.md`，r2 起按 P3 记录、r16 pass。

## 6. 已知边界

- **red 探针不证明“实现前真实失败”**：图把 C-01/C-05/C-10 写死成 `expect_exit=1`，探针
  先真实调用被测函数、再按图写死的 red 收据失败。实现正确性由对应 green 证据承担；
  冲突与两个选项在 `propose.md`（propose(continue)）。
- **`doctor --skills` 的词法契约**：命令必须单独一行（围栏里）或包在行内反引号里；
  散文里未包反引号的命令、shell 控制符/重定向/续行/转义、未闭合引号判 `SKILL_DRIFT`
  （不模拟 shell，宁可拒绝也不静默改写）。`X --frobnicate --help` 会因 argparse 的
  help 先退 0 而被接受——这是工具本身的行为。
- **未登记码**：`E_RULE_STALE` / `E_SKILL_DRIFT` / `E_PROGRESS_STALE` 不在闭集里（图 §7），
  用状态词阻塞；码表缺口由图纸的 `propose(repair)` 承接。
- **人工 AC 未判定**：AC-40 / AC-43 / AC-46 / AC-47 的 `dispatch/M6/manual.jsonl` 四条
  `status=open`，`by`/`at`/`evidence` 为空，等督导在 M6 收口前填；本报告不声称它们已通过。
- `skills/codist-flow/SKILL.md`（旧教程，310 行）未改；它不属于 REQ-30 的五片。

## 7. 没做的

- 没改 `prd/`、`arch/`、`drawings/`、`ledger/`、`reviews/`、`reqdiscuss/`；`docs/` 只改
  `docs/capability-baseline.json`（追加 7 条能力，`ratchet.total` 359 → 366），
  `docs/PROGRESS.md` 未动。
- 没跑 `codist.plan --write`（渲染层未改，`--check` 逐字节一致已证明无需重生成）。
- 没有对仓库根或任何夹具根跑 `codist.closure check`。
- 没有 Git 操作（无 add / commit / reset / checkout / clean）。
- 没有 `skipTest`、空断言、删断言；没有把没跑的命令写成已跑；没有手写 `gates.log`。
