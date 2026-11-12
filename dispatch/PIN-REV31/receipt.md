# PIN-REV31 收据：pin 收敛（ARCH rev17 + MILESTONES rev22 + PROGRESS 重生成）

日期：2026-11-12（+08:00）｜仓库：`F:\codist`｜解释器：`py` 3.12.9

## 0 结论

三条红（`arch check` / `milestones check` / `plan --check`）全部转绿；ARCH 升到 rev17（只换 pin）、
MILESTONES 重钉后确认成 rev22、`docs/PROGRESS.md` 由 CLI 重生成。全量套件 **2530 tests / 2 failures**，
两条都只剩 `DRW-0016` rev3 钉 PRD rev30 的预期残留（下一轮 drw rev4）。
`tests/` 一个字面量都没改；`prd/`、`drawings/`、`src/codist/` 零改动。
三轮 codex 只读评审：p0/p1/p2 清零（唯一 p3 是 ARCH 标题的人读残留，见 §5）。

## 1 证据表

| # | 命令 | 退出码 | 摘要 |
|---|---|---|---|
| 1 | `py -m codist.arch check arch/ARCH-0001.md`（改前） | 2 | `E_ARCH_PRD_NOT_LATEST /prd/rev`：pin rev30，PRD 已到 rev31 |
| 2 | `py -m codist.milestones check docs/MILESTONES.draft.md`（改前） | 2 | `E_MS_PRD_MISMATCH /prd` |
| 3 | `py -m codist.plan --check`（改前） | 2 | `E_PROGRESS_STALE` |
| 4 | `py dispatch/PIN-REV31/arch_placeholder.py` | 0 | 写 `reviews/ARCH-0001.rev17.placeholder.json`；`arch_hash=aa524085…a77c` |
| 5 | `py -m codist.arch check arch/ARCH-0001.md`（注册前） | 0 | 14 条 `W_ARCH_REQ_UNCOVERED`（`registered=False` 时的草稿提示，注册后消失） |
| 6 | `py -m codist.arch register arch/ARCH-0001.md` | 0 | `arch.registered` **seq234**；快照 `arch/ARCH-0001.rev17.md` |
| 7 | `py -m codist.arch check arch/ARCH-0001.md`（复核） | 0 | 同上，绿 |
| 8 | `py -m codist.impact diff --base arch/ARCH-0001.rev16.md --head arch/ARCH-0001.rev17.md` | 0 | diff 全空（无模块增删/换层、无组件增删），`diff_sha256=575a3b8b…94ad4` |
| 9 | `py -m codist.impact record --prd-rev 31 --arch-rev 17 --level minor … --write` | 0 | 落 `arch/impacts/PRD-0001.rev31__ARCH-0001.rev17.json` |
| 10 | `py -m codist.impact check` | 0 | `记录可用：…rev17.json（等级 minor）`；无 `E_IMPACT_*` |
| 11 | `py -m codist.impact status` | 0 | 对 `PRD-0001.rev31__ARCH-0001.rev17`；`hold=True`（minor 的全局 hold）；通道③/④ 可用，①/② 不可用；授权 `GRANT-M5C-M6-2026-11-12` 到期 2026-11-30 |
| 12 | `py -m codist.milestones check docs/MILESTONES.draft.md`（重钉后、确认前） | 0 | 绿 |
| 13 | `py dispatch/PIN-REV31/ms_placeholder.py`（第一次，用原始块 hash） | 0 | 写了错口径占位（`a4586ec8…5909`），被下一步拒绝 |
| 14 | `py -m codist.milestones confirm docs/MILESTONES.draft.md`（第一次） | 2 | `E_PLACEHOLDER_SHAPE /artifact/hash`：占位 `a4586ec8…` ≠ 本次注册 `14577f45…e3df`。**门禁正确生效** |
| 15 | `py dispatch/PIN-REV31/ms_placeholder.py`（改用 `content_hash(plan_document(block))`） | 0 | 占位 hash `14577f45…e3df` |
| 16 | `py -m codist.milestones confirm docs/MILESTONES.draft.md` | 0 | `影响面 gate=channel③（通道③解除，等级 minor）`；写 `docs/plan.milestones.json`；`milestones.confirmed` **seq235** |
| 17 | `py -m codist.plan --write` | 0 | 重写 `docs/PROGRESS.md` |
| 18 | `py -m codist.plan --check` | 0 | `docs\PROGRESS.md 与派生结果一致` |
| 19 | `py -m codist.milestones check docs/MILESTONES.draft.md`（再跑） | 0 | 绿 |
| 20 | `py -m codist.impact check`（确认后再跑） | 0 | 绿 |
| 21 | `py -m codist.prd check prd/PRD-0001.md` | 0 | 73 条 `E_AC_UNREACHABLE` 告警（未实现入口，既有存量，非本轮） |
| 22 | `py -m codist.ledger verify --full` | 0 | 链完整，235 事件 |
| 23 | `py -m codist.ledger verify --schema` | 0 | `封套 11 字段 / 39 类 / 235 事件` |
| 24 | `py -m unittest discover -s tests -t .`（最终树） | 1 | `Ran 2530 tests … FAILED (failures=2)`；两条都是 EP-02 图纸旧 pin（预期保留）。首跑同结果（`full-suite-r1.log`，388.058s） |
| 25 | `py dispatch/PIN-REV31/assert_scope.py`（只读） | 0 | 除 `revision/prd/confirmation` 与 `prd/arch` 外，逐字段相同 |
| 26 | 从 `C:\` 跑两个占位脚本 `--dry-run`（`--revision 22`） | 0 | 与既有占位 hash 一致；证明脚本不再依赖机器路径、且 dry-run 不写盘 |
| 27 | `codex exec … -s read-only`（三轮） | 0 | r1 pass-with-notes 0 条；r2 fail p2×1（脚本写死机器路径）；r3 pass-with-notes，R2-01 关闭，p0/p1/p2=0 |

## 2 三个制品各改了什么（逐字段）

### 2.1 `arch/ARCH-0001.md`（rev16 → rev17）

| 字段 | 改前 | 改后 |
|---|---|---|
| `revision` | 16 | **17** |
| `prd.rev` | 30 | **31** |
| `prd.hash` | `c2b9b9bb…6a9458` | **`f90f4a5e…9f450d`** |
| `confirmation.at` | 2026-11-11T21:10:00+08:00 | **2026-11-12T22:22:00+08:00** |
| `confirmation.capability_ref` | `operator@2026-11-11T20:20+08:00:M5C 与 M6 需求及计划由督导代签…` | **`operator@2026-11-12T21:55+08:00:PRD rev31（AC-132/c5 判据与命令对齐、RV-11/RV-12 措辞）由督导代签（操作员本会话明确授权：第一件，你代我签）`** |
| `confirmation.reason` | 重钉 PRD rev30；补 req_refs；加 7 个评审模块… | **机械重钉：只把上游 pin 从 PRD rev30 换到 rev31；组件、层、依赖、technology、build_buy 与 ADR 不变** |
| `title` | `codist 的系统架构（rev15：跟随 PRD rev29 重钉，…）` | 未动（p3 残留，见 §5） |

`by` 仍是 `supervisor`。**其余顶层字段逐字段相同**（`assert_scope.py` 输出）：
`schema / arch_id / components / layers / modules / drivers / current_state / conflict_rule /
technology / build_buy / adrs / title` 全部 `= 相同`。正文无「钉 rev30」之类人读描述需要改数字。

### 2.2 `reviews/ARCH-0001.rev17.placeholder.json`（新增）

`schema=codist/placeholder@1`；`artifact={kind: arch, id: ARCH-0001, rev: 17,
hash: aa524085d37d896457b625e6fc216997b15d43037e122ab08119eb0eceffa77c}`
（= `arch_schema.content_digest`，去 `confirmation` 口径）；`created_by=supervisor`；
`target_milestone=M6`；`prompt` 由 `review_placeholder.PROMPT_TEMPLATE` 渲染；
`reason` 说明「只换 pin」；`at=2026-11-12T22:22:30+08:00`。

### 2.3 `arch/impacts/PRD-0001.rev31__ARCH-0001.rev17.json`（新增，保留 rev16 那条）

| 字段 | 值 |
|---|---|
| `pair` | `PRD-0001 rev31` × `ARCH-0001 rev17` |
| `level` | `minor`（diff 为空、无模块增删换层；按既有口径 minor） |
| `affected.components` | 10 个：`adapters, closure, dispatch, gates, ledger, ownership, review, spec-arch, spec-drawing, spec-prd`（= rev31×rev16 的集合；PRD 候选下界 9 个全含，多出 `ownership`） |
| `affected.modules` | 22 个（= rev31×rev16 的集合；PRD 候选下界 19 个全含，多出 `declarations, drawing_checks, drawing_schema`） |
| `affected.milestones` | `M5C, M6` |
| `affected.drawings` | `DRW-0016` |
| `evidence.diff` | base rev16/hash `68dbb623…` → head rev17/hash `aa524085…`，`components/modules/drawings` 增删与 `flags` 全空 |
| `evidence.diff_sha256` | `575a3b8bc6e9c73a5fc5e20bce4c538ff24140ae23ee64dab0e2eabd30794ad4` |
| `evidence.verified_content` | `true`（`impact check` 的 `verify_content` 重算通过） |
| `decided_by` / `capability_ref` / `at` | `supervisor` / 同 ARCH 的 operator 授权串 / `2026-11-12T22:25:00+08:00` |
| `revision` / `schema` | `1` / `codist/impact@1` |

「只加宽不减」落实方式：新集合 = rev31×rev16 集合 ∪ PRD 候选集（结果与旧集合相同，没有收窄）。

### 2.4 `docs/MILESTONES.draft.md`（机器块）

| 字段 | 改前 | 改后 |
|---|---|---|
| `prd.rev` | 30 | **31** |
| `prd.hash` | `c2b9b9bb…6a9458` | **`f90f4a5e…9f450d`** |
| `arch.rev` | 16 | **17** |
| `arch.hash` | `68dbb623…1f4fcd` | **`aa524085…ffa77c`** |

`milestones` 数组（10 个）、`req_refs`（139 条）、`scale_hint` **逐字段相同**（`assert_scope.py`）。

### 2.5 `reviews/MILESTONES.rev22.placeholder.json`（新增）

`artifact={kind: milestones, id: MILESTONES, rev: 22, hash: 14577f456f46bd5e33697d3036216a5f5e49b8484a6214aa0e5ebe4d5115e3df}`
（= `content_hash(plan_document(block))`，与 confirm 的评审门**同一口径**，不是原始机器块 hash）；
`created_by=supervisor`；`target_milestone=M6`；`prompt` 为模板渲染；
`reason` 说明只换两个 pin；`at=2026-11-12T22:26:00+08:00`。这条事件本身不签个人名
（`actor={id: codist.milestones, role: validator}`）。

### 2.6 `docs/plan.milestones.json` / `docs/PROGRESS.md`（CLI 派生）

- `plan.milestones.json`：只有 `prd{rev 30→31, hash}` 与 `arch{rev 16→17, hash}` 两处变化
  （逐字段对比 `git diff` 确认）。
- `PROGRESS.md`：由 `plan --write` 重生成，变化 3 处——REQ-127 / REQ-130 两条正文（PRD rev31 的措辞，
  旧文件是 rev30 的），以及删掉一行重复的 `| DRW-0016 | M6 | rev3 | … |`。
  删除原因未证明（见 §5），但当前文件与 `plan --check` 的派生结果逐字节一致。

## 3 注册事实

- `arch.registered` **seq234**：`object={id: ARCH-0001, kind: arch, rev: 17}`，
  `arch_hash=aa524085d37d896457b625e6fc216997b15d43037e122ab08119eb0eceffa77c`，
  `prd={id: PRD-0001, rev: 31, hash: f90f4a5e…9f450d}`，`component_count=13`、`module_count=89`，
  `snapshot={path: arch/ARCH-0001.rev17.md, sha256: eac6f6e419e06dd3e5a574fb93aec4d282efd0d1a2abef46d1381158e30028b8}`。
- `milestones.confirmed` **seq235**：`object={id: PLAN, kind: milestone, rev: 22}`，
  前一条确认为 seq225/rev21；payload `arch={rev: 17, hash: aa524085…}`、`prd_rev=31`、
  `milestone_count=10`、`requirement_count=139`、`gate=channel③`。
- 账本：235 事件；`verify --full` 与 `verify --schema` 均退 0；旧前缀未变，只追加 seq234/235。
- 两个新占位让 `test_artifact_review` 的「每个已注册版本都有评审证据」仍成立（13 tests OK）。

## 4 测试同步清单

**无。** `tests/` 零改动：`git diff -- tests/` 为空、`git status --untracked-files=all` 在 `tests/` 下无条目。

`dispatch/PRD-REV31/full-suite.log` 里 13 条 FAIL 的处置：

| 失败 | 处置 |
|---|---|
| `test_cli_exit.CliExitTest.test_clean_copy_commands_succeed`（2 条断言） | 转绿（pin 修好后 `milestones check` / `plan --check` 在干净副本上退 0） |
| `test_half_ledger_commands_have_coded_refusal`、`test_milestones_check_reads_the_registered_pin` | 转绿 |
| `test_contract_e2e.RealRepoE2ETest.test_plan_check_is_green`、`test_install_clean_env.RealRepoPlanCheckTest.test_plan_check_is_green`、`test_m5_gates.GatesTest.test_plan_check`、`test_write_then_check_matches_real_progress`、`test_editable_install_then_plan_write_and_check` | 转绿（PROGRESS 重生成） |
| `test_m5_gates.GatesTest.test_arch_check` / `test_milestones_check` | 转绿 |
| `test_contract_e2e.EightEntrypointsE2ETest.test_each_entrypoint_exits_zero` / `test_first_line_matches_entrypoint` | **仍红（2 条，预期保留）**：EP-02 是 `DRW-0016` 的 `prd_revision scan`，rev3 钉 PRD rev30，报 `E_PRD_HASH_MISMATCH /prd`。属下一轮 drw rev4，本轮不动 `drawings/` |

即 13 条里 11 条转绿、2 条按合同保留。没有为了变绿删断言、改 `src/` 或放宽判据。

## 5 未证明 / 残留

1. **`DRW-0016` rev3 仍钉 PRD rev30** → 全量套件的 2 条 EP-02 失败保留（预期，下一轮 drw rev4）。
   本轮没碰 `drawings/`，也没有为它造豁免。
2. **ARCH `title` 人读残留（p3，评审两轮确认非阻塞）**：仍写「rev15：跟随 PRD rev29 重钉」。
   `title` 参与 `content_digest`（快照 hash 已按此注册），原地改会让 rev17 正文与已注册 hash 不一致，
   所以本轮不改；应在下一次合法升版时改成不带版本号的标题并同步注册。`title` 不参与任何机器判据。
3. **MILESTONES 正文一处人读残留**：`docs/MILESTONES.draft.md` 第 38 行仍写「指向已注册且已签字的
   `ARCH-0001` rev4」。合同只允许改机器块 pin，正文未动；无机器门读它。
4. **时间戳口径**：`confirmation.at=22:22:00` 比 `arch.registered` 事件时钟（22:21:32）晚约 28 秒，
   `reviews/ARCH-0001.rev17.placeholder.json` 的 `at=22:22:30` 同理；没有任何门比较这两者，
   且 rev16 是同一模式（占位/签字 21:10:00 vs 事件 21:07:59）。如实记录，不伪造成「恰好相等」。
5. **PROGRESS 里重复 `DRW-0016` 行的来历未证明**：旧文件在 HEAD 上有两行同内容，当前派生只出一行；
   `plan --check` 退 0 说明当前文件 = 派生结果。没有改 `src/`，也无法从现有证据判断旧行是
   更早的生成器写的还是被手工加的。
6. **`plan --check` 在 codex 的只读沙箱里打不开 `ledger/.lock`**（r1 报告）：那是评审沙箱的限制，
   真仓库里本轮实跑退 0（证据表 #18）。评审者改用同源派生函数逐字节比对，结论一致。
7. **`prd check` 的 73 条 `E_AC_UNREACHABLE` 告警**（未实现的 `codist.review` / `codist.supervisor` /
   `codist.rules` 等入口）是既有存量，与本轮 pin 无关，未处理（`prd check` 退 0，只有 warn）。
8. **评审债未补**：RV-13/14/15/16 与 21 条制品评审债仍在 supervisor 名下；本轮只按合同登记了
   两个新占位（ARCH rev17、MILESTONES rev22），没有替督导清债。
9. **未改 Git**：没有 `git add/commit/checkout/reset`；工作区留给督导验收。
   `dispatch/PRD-REV31/receipt.md` 在我开工前就已是 ` M` 状态（上一轮遗留），本轮未触碰。
