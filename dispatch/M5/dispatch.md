# M5 dispatch log

## D1（M5 第一张图：冷启动入口，2026-11-07T16:31+08:00）

- DSH session：`session-1d98f64e-a985-4906-88c2-f793b9894d65`；workspace `9db2834c-84db-43b5-a9a5-4b52b4b3c4cf`
- prompt：`dispatch/M5/D1/prompt.md`（7 REQ / 7 AC：REQ-32 + 102…107；8 任务骨架；`@6`；干跑；codex）
- 性质：**只出图**（不写实现、不写账本、不提交、不注册）
- 产物：`dispatch/M5/D1/DRW-0015.candidate.md`（7 任务/8 任务，候选）、`dispatch/DRW-0015/dry-run.md`
- 结果：**BLOCKED**（`dispatch/M5/D1/blocked.md`）：结构自检 `audit` 0、`--stage list --no-strict` 仅剩
  ①PRD rev21 首图评审记录缺失（REQ-78/79/80/81）②REQ-64 严格门 AC-49 目标未实现（本图正是要施工它）。
- 督导裁定：operator 选 **A（保持图纸先行）**；②以 `--no-strict` 注册 + 留痕豁免处理，AC-69 收紧作为施工第一条；
  ①先补真评审——但 REQ-81 要求评审**早于 PRD 注册**，rev21 已注册、事后补记录时间关系不成立，故 PRD 重落为
  **rev22**（机器块与 rev21 逐字相同，只改 revision/confirmation；`prd_hash=82003cb6…`，digest 不变）。

## D0（PRD rev22 独立评审记录，2026-11-07T18:5x+08:00）

- DSH session：`session-9236bf1c-d117-43f6-bef9-6727646f64bf`；workspace `9db2834c-84db-43b5-a9a5-4b52b4b3c4cf`
- prompt：`dispatch/M5/D0/prompt.md`（REQ-78/79/80/81 的机器判据：atomicity / 107 条 architecture verdicts /
  capabilities 对账 / blind_extraction 逐条复算；codex 盲抽取与架构判定分开）
- 产物：`reviews/PRD-0001.rev22.review.json`、`dispatch/M5/D0/report.md`、codex 收据
- 性质：**只出评审记录**；不注册、不改 PRD/ARCH/图纸、不提交
- 时点条件：记录里的 `blind_extraction.at` 必须早于 rev22 注册（注册由督导在评审通过后做）
- 结果（2026-11-07T18:45）：**完成**。`reviews/PRD-0001.rev22.review.json` 落盘；`dispatch/M5/D0/validate.py`
  0 findings、`codist.evaluate --record` 0 findings / pending 空；102 条 atomicity 候选（split 75 / keep 27）、
  107 条 architecture verdicts（fit 107，22 条规则全覆盖）、3 条 capabilities、盲抽取 9 处差异（第二抽 8 条，未抽 #01/#05/#08）；
  codex 4 轮，收据 `dispatch/M5/D0/codex-r1..r4.md`。督导复核：`validate.py` 与 `evaluate` 均自跑通过，`artifact.hash=82003cb6…`。

## D1 收口（2026-11-07T19:5x+08:00，督导）

- `PRD-0001` rev22 注册：`prd.registered` **seq184**（`82003cb6…`；rev22 与 rev21 机器块逐字相同）。
- `ARCH-0001` rev8 注册：`arch.registered` **seq185**（`07b8869f…`，只跟 PRD pin）；影响面 `(rev22, rev8)` 判 none。
- `docs/plan.milestones.json` **plan rev13**：`milestones.confirmed` **seq186**（pin rev22/rev8）。
- `DRW-0015` **rev1 注册 seq187**（`481f9de2…`）→ **rev2 注册 seq188**（`3a2117ba…`，加 7 条 `handover[]`：
  prd/prd_schema/prd_registration → T05、claims/claims_store → T06、impact/drawing_registry → T07）。
  两次注册都用了 **`--no-strict`**：唯一被豁免的判定是 AC-49 的 `E_AC_UNREACHABLE`
  （目标 `src/codist/next.py` 正是施工 T01 要交付的）；留痕见 `dispatch/M5/D1/strict-waiver.md`。
- 派生面：`docs/PROGRESS.md` 重生成、`reviews/REVIEW-DEBT.json` +1（DRW-0015 rev2 占位）、
  `reviews/DRW-0015.rev1/rev2.placeholder.json`、`reviews/MILESTONES.rev13.placeholder.json`。
- 测试面更新（新图改变真实事实，按 M4 先例同步快照）：`test_review_debt` 13→14、`test_review_record`
  的 capabilities 断言改为「记录清单 ⊆ 已注册图纸产物」并把 DRW-0015 排除在 rev17 世界之外、
  `test_owner_handover` 的 `prd` 移交改指 `DRW-0015/T05`、`test_artifact_review` 把
  `reviews/<id>.rev<n>.review.json` 认作评审证据。

## D2（按图施工 T01…T08，2026-11-07T19:05→20:46）

- DSH session：`session-8be37c4d-0332-448e-a049-4f4891ccf814`；prompt `dispatch/M5/D2/prompt.md`
  （图纸 rev2 `3a2117ba…`，基线 `8e8a6ed`/账本 188，顺序 T01→T04→T02→T03→T05→T06→T07→T08，codex high）
- 产物：`src/codist/{next,next_model,bootstrap,impact_prd,__main__}.py` 5 个新模块、
  `prd/claims/claims_store/impact/checklist/prd_registration/prd_schema` 7 个既有模块扩展、
  `pyproject.toml` 加 `[project.scripts] codist`、40 个新测试文件、
  `dispatch/DRW-0015/T01…T08/receipt.md`、`dispatch/M5/D2/{report.md,DONE.md,codex-r1..r4,r4-verify.md}`
- 收据：7 条 AC 的 `steps[].run` 全部实跑 0 退出（`logs/tasks-final.log`、T08 见 `logs/e2e.log`）；
  全量 `Ran 2260 tests … OK` 无 skip；12 条整轮门禁 0；`drawing check --stage list` **严格门 2→0**；
  `reqdiscuss/codist/claims.json` sha256 前后 `875a35f4…` 未变。
- codex：P1 5→3→2→1、P2 3/3/3/2，逐条修复；第 4 轮后定点复核 `codex-r4-verify.md` 为 **0/0/0**。
  第 1 轮的 P1 是**真棘轮绕过**（`load_baseline` 曾把派生能力整批放行），已改成 8 条显式清单，
  并要求"真实 AC + 已注册图纸 task + 图内模块 + `capability_claim_issues`"四条同时成立。

## D2 督导复核（2026-11-07T21:0x→21:2x，督导）

- 独立复跑（不信报告）：12 条门禁全 0（`prd/arch` 需带文件参数）；全量 **2260 tests OK、0 skip**；
  `drawing check --stage list drawings/DRW-0015.md` = 0（严格）；`claims.json` sha256 仍 `875a35f4…`；
  `git diff --exit-code` 对 `prd arch drawings docs reviews reqdiscuss ledger` 全 0。
- 棘轮反证（我自己写的探针，不借 worker 的测试）：清单 8 项在基线内；凭空注入
  `cli:codist.next#check` / `cli:codist.__main__#frobnicate` / `cli:codist.next_extra` 三项，
  `unclaimed_capabilities` 逐条拒（`E_DELIVERABLE_NO_REQ`），真实 332 项未认领 **0**。
- 复核中**自己踩到两个真缺陷**（都不是 worker 的施工范围，但都在"冷启动"主题上）：
  1. `closure check --milestone M5` 会**在真实仓库根**跑 AC-127 的 `codist init demo` 证据命令，
     留下空目录 `reqdiscuss/demo/`（git 看不见，`sources check` 随后按新项目报 306 个问题，
     `test_contract_e2e` 两个用例因此转红）。修：`_needs_isolation` 把 `-m codist init` 判为会写工作树
     → 进整仓临时副本跑；补 `test_closure_isolation.InitIsolationTest`。
  2. `codist init demo` 之后 `next` 直接报 `E_LEDGER`（退 3）：`init` 按 AC-127 不写事件，
     而 `next._events` 把"目录在、当前段不在"当成损坏。修：无 `current.jsonl`/`HEAD.json`/`archive/`
     的空骨架按"零事件"处理，真空损坏（段里不是合法 JSON）仍退 3；补两条测试。
- 待裁决（worker 在 `report.md` §7 提出）：`checklist.py` 的 `M5_DERIVED_CAPABILITIES` 8 项显式清单
  是冻结基线之外的第二条入口。裁定：**M5 接受**（施工边界不许改 `docs/**`；清单不随枚举增长、
  四条校验缺一不加、未列出的新能力照常被棘轮拒），并把"迁回 `docs/capability-baseline.json` 并升
  `frozen_at`"记为 M6 欠账（owner supervisor，due M6）。

## M5 收口（2026-11-07T21:3x+08:00，督导）

- `closure check --milestone M5` → `ok:true` / `gaps:[]` / `findings:[]`；L0 **7 REQ / 7 AC**，
  L1 **38 条任务证据 / 7 条 AC 证据**；`content_digest=de9440f4…`（`logs/closure-m5.json`）。
- `closure confirm --milestone M5` → **`milestone.closed` seq189**，`evidence_digest=b7975824…`；
  账本 **189** 条，`ledger verify --full` 0。
- 复核后 `codist next` 从"阶段 dispatch / 派工 T01"推进到 **"阶段 drawing / 写 M6 第一张图"**——
  这正好验了 codex 第 3 轮 P1（上一里程碑收口后无法推进）在真实仓库上的行为。
- 收口时全量 **2264 tests OK / 0 skip**；11 条整轮门禁 0；`portability check --all` 0；严格图纸门 0。
- 开工时那次 `--no-strict` 豁免的收口条件 ①（T01 交付后 strict 必须 0）**已满足**；条件 ②
  （AC-69 分级落地后例外作废）随六处 AC 收紧顺延 M6，豁免文件保留为历史。

### 更正（2026-11-07T22:5x，PRE-M6 复核发现）

上面写的「收口时全量 2264 tests OK」只对**收口前**的工作树成立：`closure confirm` 把真实根状态推进到
M6（`next` 阶段从 dispatch 变 drawing）之后，有 **3 条**用例按旧事实断言而转红——
`test_next_stage` 的两条「真实根 = M5 派工」、`test_contract_e2e` 的「未就绪里程碑」负例（计划里已
构不出该形态）。也就是说 **M5 收口提交 `f9343a0` 带着 3 条红测试**，是我当时没有在收口后再跑一遍全量。

- 复现：`git archive f9343a0` 到临时目录后跑 `tests.test_next_stage tests.test_contract_e2e` → `FAILED (failures=3)`。
- 修：PRE-M6 轮按事实钉住（真实根断言改成「drawing + M6」；依赖测试改用合成任务事实；
  负例改用最新已收口里程碑 M5），没有放宽一条判据；提交 `361d8ec`。
- 流程改正：**收口事件本身会改真实根状态，收口后必须再跑一次全量再提交**（已写进 `docs/TODO.md` 的
  PRE-M6 段与流程教训）。
