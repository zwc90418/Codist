# DRW-0019 rev4 注册收据

**结论：DRW-0019 已注册为 rev4**（`drawing.validated` seq **240**，`revision=4`，
`reason=repair`，`drawing_hash=6ad867735236f3cdfc03efefc25f201e8b5aa1ed2db272af8b8d7dec091b5272`）。
机器块 `codist/drawing@7`；scope **8 REQ / 12 AC**、3 个任务、27 步（8 red / 19 green）、
**7 条入口 / 8 条接线 / 8 条负例**、4 个模块。pin **PRD-0001 rev31** / **ARCH-0001 rev17**。

rev4 的改动只有一处主题：把 `dispatch/RUN8/compare.md` 实测出的「**测试当入口、探针当
负例**」改成真实产品入口——入口 16 → 7、接线 16 → 8、负例 16 → 8，
`invoke` / `e2e.cmd` / `negative.cmd` 里的 `-m unittest` 全部为 0，`e2e.covers` 覆盖
8/8 条边。scope / milestone / 任务 id / AC / traces 的 AC·REQ 集合一条没动。

## 0. 四个版本

| 版本 | 事件 seq | 方式 | hash 前 8 | 说明 |
|---|---|---|---|---|
| rev1 | 237 | `check --stage full` | `2f17b432` | 首注册 |
| rev2 | 238 | `amend --reason repair --of 1` | `9bb5fdb7` | 修自评审 r1 |
| rev3 | 239 | `amend --reason repair --of 2` | `4216a19c` | 修自评审 r2 |
| **rev4** | **240** | `amend --reason repair --of 3 --no-strict` | **`6ad86773`** | 测试当入口 → 真实产品入口（RUN8 口径） |

rev1–rev3 的事件与产物（`drawings/DRW-0019.rev1..3.json`）与对应占位都保留，未被覆盖。

## 1. 逐条命令与退出码（证据在 `dispatch/DRW-0019/rev4/run/`）

实际执行顺序是 01 → 02 → **04（注册）** → **03（full 重放）** → 05 → 06 → 07 → 08 →
09 → 10。原因：`check --stage full` 自己会注册（rev1 就是这样落的），若先跑 03 再跑
04，事件会落在 03、04 只做幂等重放；为满足“04 是注册点”，先跑 04，03 作为已注册内容的
full 重放。

| # | 命令 | 退出码 | 输出摘要 | 证据 |
|---|---|---|---|---|
| 01 | `py -m codist.drawing check drawings/DRW-0019.md --stage list` | 0 | `pass` | `run/01-stage-list.out` |
| 02 | `py -m codist.drawing audit drawings/DRW-0019.md` | 0 | `pass：0 findings` | `run/02-audit.out` |
| 04 | `py -m codist.drawing amend drawings/DRW-0019.md --reason repair --of 3 --no-strict` | 0 | `pass`；写 `drawing.validated` seq **240**、rev4 | `run/04-amend.out` |
| 03 | `py -m codist.drawing check drawings/DRW-0019.md` | 0 | `pass`（已注册内容的重放，不追加事件） | `run/03-full.out` |
| 05 | `py -m codist.drawing registry rebuild --check` | 0 | `drawings/REGISTRY.json 与账本一致：109 条` | `run/05-registry.out` |
| 06 | `py -m codist.drawing check drawings/DRW-0016.md --stage list` | 0 | `pass`（DRW-0016 未动） | `run/06-drw0016.out` |
| 07 | `py -m codist.prd check prd/PRD-0001.md` | 0 | 190 条 warn、**0 条 block**（基线债，PRD 未改） | `run/07-prd.out` |
| 08 | `py -m codist.plan --check`（`plan --write` 重生成后） | 0 | `docs/PROGRESS.md 与派生结果一致` | `run/08-plan.out` |
| 09 | `py -m codist.claims check` | 0 | 通过（无 block） | `run/09-claims.out` |
| 10 | `py -m unittest discover -s tests -t .` | 0 | `Ran 2604 tests in 382.237s` / `OK` | `run/10-unittest-all.out` |

08 的说明：注册前 `docs/PROGRESS.md` 记的是 `DRW-0019 rev3 / seq 239`，注册后派生结果
变成 `rev4 / seq 240`，`--check` 报 `E_PROGRESS_STALE`。按工具自身的方式
`py -m codist.plan --write` 重生成（只改 DRW-0019 一行），重跑 08 退 0；`gates.log` 保留
两次 08 的记录。

## 2. 注册事实

- 事件：`drawing.validated` seq **240**，`at=2026-11-14T01:07:20.992Z`，
  `actor=codist.drawing/validator`，`object={id:DRW-0019,kind:drawing,rev:4}`，
  `reason=repair`，`milestone=M6`，`prd={PRD-0001,rev31,f90f4a5e…}`。
- `drawing_hash`：`6ad867735236f3cdfc03efefc25f201e8b5aa1ed2db272af8b8d7dec091b5272`
  （前 8 位 `6ad86773`）。三方一致：`confirmation.drawing_hash` = 重算
  `drawing_hash(block)` = `drawings/DRW-0019.rev4.json` 的 `drawing_hash` = 账本事件
  `payload.drawing_hash`（本收据写作时实测四者全等）。
- 产物：`drawings/DRW-0019.rev4.json`（`schema=codist/drawing-json@1`、`verdict=pass`、
  `validator=codist.drawing/1`）。
- registry：`drawings/REGISTRY.json` 有 `DRW-0019` rev4；`registry rebuild --check`
  与账本一致（109 条）。
- 占位：`reviews/DRW-0019.rev4.placeholder.json`（`codist/placeholder@1`，
  `artifact.hash` 与上同；`review_placeholder check` 退 0）。
- 干跑：`dispatch/DRW-0019/dry-run.md` 追加 rev4 段，含 `6ad86773` 与逐条处置；
  `E_DRY_RUN_OPEN` 不再报。

## 3. 反向证明：旧入口 → 新入口（逐个）

### 3.1 被删掉的 12 个 `-m unittest` 入口

| 旧 EP | 旧 invoke | rev4 处置 |
|---|---|---|
| EP-02 | `-m unittest tests.test_review_closure` | 删入口。AC-73 是 `command` 型，产品面换成 **EP-02 `codist.closure check --milestone M6 --root …/closed`**；该测试保留为 C-06（PRD `verify.cmd` 原样执行，证明合法 p1/p2 未关闭的业务拒绝） |
| EP-03 | `-m unittest tests.test_review_policy.ReviewPrompt` | 删入口。AC-22 是 `file`，**不该有 CLI 入口**；测试保留为 C-04（断言提示词原文 + 跨门槛） |
| EP-04 | `-m unittest tests.test_findings.P2Debt` | 删入口。AC-26 换 **EP-01 `codist.findings --severity p2 --open`**；测试保留为 C-02 |
| EP-05 | `-m unittest tests.test_review_channel.Channel` | 删入口。AC-27 换 **EP-03 `codist.review run`**；测试保留为 C-02（PRD 的 8 条 case 由它类级执行） |
| EP-06 | `-m unittest tests.test_review_channel.Backoff` | 删入口。AC-28/c1·c2 换 **EP-04 `codist.review tick`**；测试保留为 C-06 |
| EP-07 | `-m unittest tests.test_review_channel.Reuse` | 删入口。AC-28/c3 由 EP-03 的第二条边 **W-04** 承载；测试保留为 C-04 |
| EP-09 | `-m unittest tests.test_rules_injection.RuleBlock` | 删入口。AC-40/46 是 `manual`，**不该有 CLI 入口**；测试保留为 C-04 |
| EP-11 | `-m unittest tests.test_plan_report.ProgressReport` | 删入口。AC-42 换 **EP-06 `codist.plan --check`**；测试保留为 C-06 |
| EP-12 | `-m unittest tests.test_skills_inventory.SkillInventory` | 删入口。AC-47 是 `manual`，**不该有 CLI 入口**；测试保留为 C-11 |
| EP-14 | `-m unittest tests.test_rules_injection.RuleCheck` | 删入口。AC-41 换 **EP-05 `codist.rules check`**；测试保留为 C-02 |
| EP-15 | `-m unittest tests.test_plan_report.ReportShape` | 删入口。AC-43 是 `manual`，**不该有 CLI 入口**；测试保留为 C-09 |
| EP-16 | `-m unittest tests.test_plan_report.StaleReport` | 删入口。AC-42 的过期半边由 W-07 的 BOM 反例 + C-08 的 `StaleReport` 证明；`E_PROGRESS_STALE` 未登记（见 §7） |

保留的 4 个产品入口换号续用：旧 EP-01 findings → **EP-01**；旧 EP-08 rules → **EP-05**；
旧 EP-10 plan → **EP-06**；旧 EP-13 doctor → **EP-07**。

### 3.2 被删掉的 12 条探针负例

| 旧 W | 旧 negative | rev4 处置 |
|---|---|---|
| W-02 | `-m unittest tests.test_review_closure.P2OpenBlocks`（exit 0） | **W-02** `codist.closure check … p2-malformed` → exit 2 + `E_REVIEW_DEBT_SHAPE`（p2 欠账记录缺 owner/due，形状） |
| W-03 | `-m unittest tests.test_review_policy.PolicyDrift`（exit 0） | **没有 CLI 对应**：AC-22 是 `file`，由 C-04 文件断言证明，不硬造拒绝 |
| W-04 | `-m unittest tests.test_findings.AutoDowngradeProbe`（exit 0） | **没有独立 CLI 对应**：不降级是行为属性，由 C-02 断言 + EP-01 正例证明；W-01 只证 severity 闭集，不冒充 |
| W-05 | `…Negatives.test_c1_six_groups_rejected`（exit 0） | **W-03** `codist.review run … six-groups` → exit 2 + `E_FIELD_OUT_OF_RANGE` |
| W-06 | `…test_c2_retry_before_due_rejected`（exit 0） | **W-05** `codist.review tick … retry-missing` → exit 2 + `E_FIELD_MISSING`（退避记录缺 retry_after） |
| W-07 | `…test_c3_config_drift_rejected`（exit 0） | **W-04** `codist.review run … config-type` → exit 2 + `E_TYPE_MISMATCH`（`channels` 对象/`priority` 字符串） |
| W-09 | `-m unittest tests.test_rules_injection.UnconfirmedProbe`（exit 0） | **没有 CLI 对应**：AC-40 是 `manual`，未确认由人工记录判 |
| W-11 | `-m unittest tests.test_plan_report.CodeFenceProbe`（exit 0） | **没有 CLI 对应**：AC-43 是 `manual`，纯表格由 C-09 与人工记录判 |
| W-12 | `-m unittest tests.test_skills_inventory.SkillDriftProbe`（exit 0） | **W-08** `codist.doctor --skills --root …/over-limit` → exit 2 + `E_FIELD_OUT_OF_RANGE`（行数越界）；漂移断言由 C-11 的 `SkillDrift` 类证明 |
| W-14 | `-m unittest tests.test_rules_injection.MalformedBlockProbe`（exit 0） | **W-06** `codist.rules check --root …/missing-version` → exit 2 + `E_FIELD_MISSING` |
| W-15 | `-m unittest tests.test_plan_report.MissingStageProbe`（exit 0） | **没有 CLI 对应**：六档形状由 C-09 + 人工记录判 |
| W-16 | `-m unittest tests.test_plan_report.StaleProbe`（exit 0） | **没有 CLI 对应**：`E_PROGRESS_STALE` 未登记，不新造码；由 C-08 的 `StaleReport` 证明 |

保留/新建的 8 条真 CLI 负例（全部 exit 2，全部 `negative.cmd` 互不相同）：
W-01 findings `--severity p9` / W-02 closure `p2-malformed` / W-03 review `six-groups` /
W-04 review `config-type` / W-05 review tick `retry-missing` / W-06 rules
`missing-version` / W-07 plan `bom` / W-08 doctor `over-limit`。码共 **5 种**：
`E_FIELD_OUT_OF_RANGE`×3、`E_FIELD_MISSING`×2、`E_REVIEW_DEBT_SHAPE`、`E_TYPE_MISMATCH`、
`E_DOC_BOM`，全部在 `KNOWN_REJECT_CODES` 闭集里。

### 3.3 步骤

27 步 = 8 red + 19 green；编号与 `run.id` 连续。跑 CLI 的 7 条 green 步骤逐字等于 7 条
入口的 `invoke`（E_WIRING_UNWALKED 全过）；12 条 green 测试步骤保留 PRD 的 case /
verify 命令；8 条 red 探针放在 `tests/<module>/<symbol>.py::Probe` 镜像路径下，
`expect` 点名 `AssertionError`、`test_*` 方法与它打到的 `module#symbol`。

## 4. 新口径的机械计数（可复跑：`dispatch/DRW-0019/rev4/tmp/verify_counts.py`）

| 项 | 值 |
|---|---|
| `architecture.entrypoints` | **7** |
| `entrypoints[].invoke` 含 `-m unittest` | **0** |
| `entrypoints[].e2e.cmd` 含 `-m unittest` | **0** |
| `architecture.wiring` | **8** |
| `wiring[].negative.cmd` 含 `-m unittest` | **0** |
| `wiring[].negative.error_code` 种类 | 5（全部已登记） |
| `e2e.covers` 覆盖的边 | **8 / 8**（W-01…W-08，无漏指/多指） |
| 任务 / 步骤 / red / green | 3 / 27 / 8 / 19 |
| 仍跑 CLI 的 green 步骤 | 7（每条入口一条） |

## 5. 没动的东西

- `scope`：8 REQ / 12 AC 与 rev3 逐字段相同；`milestone=M6`、`drawing_id`、任务 id
  T01/T02/T03、各任务完整 `traces`（含 AC·REQ 集合）、`forbidden`、`handover`、
  `prd` pin、`architecture.arch` pin、`layers/modules/forbidden_edges/ceilings` 全部与
  rev3 相同（`tmp/diff_rev3.py` 可复跑）。
- `drawings/DRW-0016.md` 未动（gate 06 pass；评审者也核过 `git diff` 无差异）。
- 没改 `src/`、`tests/`、`prd/`、`arch/`、`reqdiscuss/`、其它图纸；没有 Git 提交/分支。

## 6. 自评审（只读、不跑测试套件）

| 轮 | 结论 | 文件 |
|---|---|---|
| r1 | fail：P0 0 / P1 1 / P2 1 | `codex-r1.md` |
| r2 | fail：P0 0 / P1 2 / P2 2 | `codex-r2.md` |
| r3 | fail：P0 0 / P1 0 / P2 1 | `codex-r3.md` |
| **r4** | **pass：P0 0 / P1 0 / P2 0 / P3 0** | `codex-r4.md` |

每轮修法写进图 §8；评审者只读、不跑套件，结论是“图纸静态合同通过”，不代表实现已通过。

## 7. 偏离、恢复与已知边界（必须读）

1. **注册前置产物写在 rev4 目录之外**：`dispatch/DRW-0019/dry-run.md`（追加 rev4 段）与
   `reviews/DRW-0019.rev4.placeholder.json` 是 `drawing check` 硬编码的注册前置，无法
   放进 `dispatch/DRW-0019/rev4/`。两者都是注册产物，不是实现；rev1–rev3 同样处理。
2. **`docs/PROGRESS.md` 用工具重生成**：gate 08 要求派生结果与文件一致，注册后必须
   `py -m codist.plan --write`；只改 DRW-0019 一行（rev3/seq239 → rev4/seq240）。
3. **一次探索性误写，已恢复**：本轮早期为看闭口输出跑过
   `py -m codist.closure check --milestone M6`，它按 PRD 执行证据命令，触发了
   `prd.resigned`（当时 seq 240）并改写了 `tests/fixtures/audit/resign/PRD-0001.md`。
   发现后按仓库 HEAD 恢复 `ledger/current.jsonl` 与 fixture，并把 `ledger/HEAD.json`
   回到 seq 239 / `last_hash=716c32c9…`，`py -m codist.ledger verify --full` 退 0；
   随后注册事件才落在 seq 240。恢复后的 `git status` 只剩本轮应有改动。教训已记：
   `closure check` 会执行证据命令，不能当只读命令用。
4. **负例的窄码**：p1/p2 未关闭（`E_REVIEW_DEBT_OPEN`）、规则块 STALE
   （`E_RULE_STALE`）、SKILL_DRIFT、进度报告过期（`E_PROGRESS_STALE`）四个业务码仍未
   登记。W-02/W-06/W-08 只证字面成立的窄拒绝，业务面由 C-06/C-02/C-11 的测试证明；
   码表补登记见 `propose.md`。
5. **T02 消费 T07 的 run/tick**：`review#main` 的命令解析/type/能力表权威在 DRW-0016
   T07；本图只提供 `review_channel` 的 `probe`/`backoff`/`reuse`，并把 `--root` 与仓库
   相对 `--artifact` 写成消费前置。前置不满足时施工停住、由 DRW-0016 侧 repair。
6. **AC-73 是 command 型**（PRD rev31），没有 case id；它的业务拒绝由 C-06 证明，
   产品面由 EP-02 证明。
