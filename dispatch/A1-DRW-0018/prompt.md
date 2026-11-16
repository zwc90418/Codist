# A①-1：重开 DRW-0018（M5C）→ rev4 修掉 3 条 P2，并迁到 `codist/drawing@7`

你是本仓施工 worker。督导已经为这张图写好解冻授权（`operator.override`，
`scope={drawing_id:"DRW-0018", revision:4}`，账本可查）。本轮只做这一张图：修 findings、迁 @7、
复核、写评审记录与干跑记录。**注册不归你**（督导在真账本上跑 `drawing check --stage full`）。
不 Git，不调 `ask_user_question`（无人值守；卡住写 `blocked.md`）。

> 注：本仓账本**没有** `drawing.closed` 事件（收口事实只在 `milestone.closed`），所以不走
> `drawing reopen`；M5C 的里程碑冻结由上面的 `operator.override` 解。

## 事实

- `drawings/DRW-0018.md` 是 rev3、`codist/drawing@6`；M5C 已收口（账本 seq218），本轮是
  收口后修复，操作员 2026-11-16 裁决 A① 授权重开逐条修。
- 补审记录 `reviews/DRW-0018.rev3.review.json`（`codist/review@2`，`pass-with-notes`）逐条列出 3 条 P2：
  - **F1** `drawings/DRW-0018.md:337`「machine 断言超出所绑定命令的证明范围」：X-01 绑 C-05
    却声称 TechSubset 四条 case 全绿；X-02（:478）只绑 c4 却声称四条全绿；X-03（:628）只绑 c5
    且仍写「四条」；`done_when.evidence` 已列全各 case，所以是**单项 machine 结论不可由命令推出**。
    建议：逐 case 绑定，或加一条跑整个测试类的汇总命令；X-03、D-06 改为五条。对应 AC-149～151。
  - **F2** `:146`「声明入口无法证明四条 wiring 的实际接通」：EP-01/C-05 检查本张 `@6` 图且用
    `--stage list`；技术选型/创建覆盖对 `@6` 直接返回（`drawing_checks.py:1139/1343`），list 分支
    在注册检查之前返回（`drawing.py:911`）。建议：增加真实入口处理 `@7` 正反夹具的证据；注册门
    在隔离夹具里验证并断言预期错误码；保留本图检查作为兼容性证据。
  - **F3** `:582`「T03 完成条件未绑定 REQ-126 的配套验收」：PRD `:1593` 要求夹具迁移、skill 教学与
    RUN6 收据；T03 evidence 只有 c1～c5。迁移记录与 RUN6 收据已存在 → 这是图纸验收合同缺口。
    建议：把迁移清单、skill 核对结果、RUN6 收据纳入验收证据。
- **@7 是首次注册新 revision 的硬门槛**（`MIN_REGISTERABLE_SCHEMA = 7`）：rev4 必须是
  `codist/drawing@7`。督导已在临时副本里做过一次探针（只把 `schema` 改 @7、`revision` 改 4，
  其余不动），`check --stage list` 列出 **74 条**，分类如下——这就是迁 @7 的完整工作量：

  | 数量 | 码 | 要做的事 |
  |---:|---|---|
  | 42 | `E_STEP_INTENT` | **每一步**补 `do`（这一步做什么，一句话） |
  | 13 | `E_AC_CASE_UNPROVEN` | T01/T02/T03 认领的 AC-149/150/151 的每个 case，都要有某一步的 `expect` 点名 `AC-xxx/cN` |
  | 10 | `E_DELIVERABLE_INDEX` | 每个交付物补 `produces` 或 `infrastructure{owner,reason}`；`owner` 取 ARCH 里该路径所属模块，`reason` 写「本图只登记归宿，产物消费由 ARCH 与实现承担」 |
  | 4 | `E_WIRING_NO_NEGATIVE_CODE` | 每条 wiring 的 `negative` 补 `error_code`（这条负例证明哪个拒绝码） |
  | 1 | `W_WIRING_NEGATIVE_REUSED` | wiring[0] 与 wiring[3] 复用了同一条 negative.cmd；换一条能区分两者的输入 |
  | 1 | `E_DRY_RUN_OPEN` | 见第 4 步 |
  | 1 | `E_PRD_HASH_MISMATCH` | 本图现在钉 PRD rev30，rev4 必须重钉 **rev33**（`133accf1…`） |
  | 1 | `E_ARCH_STALE` | `architecture.arch` 现在钉 rev16，必须重钉 **rev19**（`9377c816…`） |
  | 1 | `E_PLACEHOLDER_MISSING` | 评审记录（第 5 步）落地后自然消失 |

  另外：`schema` 改 `codist/drawing@7`、`revision` 改 4、`confirmation` 按图纸 schema 更新
  （`by: "supervisor"`、`capability_ref: "operator@2026-11-15T23:40+08:00:夜间这一轮授权"`、
  `reason` 写「重开修复 rev3 补审 3 条 P2 + 迁 @7」）。`handover[]` 本图没有硬性要求（探针没报），
  若你认为该写就写，不写不扣。
- 旧图已有 `drawings/DRW-0018.rev3.json` 快照可作差集门比较对象。
- 探针文件在 `%TEMP%\codist-drw18-probe`（可复用其副本做 `--stage full` 试验，用完不必删）。

## 要做的事

1. **修 3 条 findings**（逐条真修，不许改测试/删断言）：
   - F1：按 case 逐条绑定（每条 machine 断言必须由它绑定的命令直接推出），或补一条执行整个
     测试类的汇总命令；X-03/D-06 的「四条」改「五条」。
   - F2：补一条走真实入口的 `@7` 正反夹具证据（在隔离副本里跑注册门、断言预期错误码），
     并把 C-05/EP-01 的说明改成「兼容性证据」，不再声称证明 wiring 接通。
   - F3：把迁移清单、skill 核对结果、RUN6 收据路径写进 T03 的验收证据，并让 `done_when`
     逐条引用；缺的收据文件先用真实存在的路径（先 ls 核对，不许编）。
2. **迁 @7**：按上面「@7 硬要求」补齐 `infrastructure`/`handover`/schema/revision/confirmation；
   任务、步骤、traces、AC 与 rev3 逐字保留（除 F1/F3 明确要改的断言与证据）。
3. **自检**：`py -m codist.drawing check --stage list drawings/DRW-0018.md` 必须 pass；
   再在隔离副本里跑 `--stage full` 验证注册门能过（**不许**在真仓库跑 `--stage full`）。
4. **干跑**：`dispatch/DRW-0018/dry-run.md` 写 `## rev4 干跑` 一节：逐任务、逐步骤记录
   `cmd`/`exit`/输出摘要，缺口编号唯一、逐条处置、无「待定/未决」字样，并出现 `rev4` 与
   `drawing_hash` 前 8 位。
5. **评审**：`dispatch/A1-DRW-0018/review-task-r1.md`（只读：修的是不是 findings 说的那三处、
   有没有顺手改别的、@7 迁移对不对、证据是否可复跑）→ codex（`gpt-6-astra` / `high` /
   read-only / 不跑套件）`-o dispatch/A1-DRW-0018/codex-r1.md`；修到 0/0/0 再复审一轮。
   然后写 `reviews/DRW-0018.rev4.review.json`（`codist/review@2`，`type:"drawing"`、
   `mode:"delta"`、`stage` 由 `codist.review check` 算出、`artifact.sha256` = rev4 的
   `drawings/DRW-0018.md` **文件字节** sha256、`pins` = 块里的 prd/arch pin、
   `coverage` = 全部 traces 的 REQ/AC + 全部 task id、`conclusion` pass 或 pass-with-notes）。
6. `py -m codist.review check --type drawing --root .` 验证记录形状与三轴。

## 硬规矩

1. **只在范围内工作**：可写 `drawings/DRW-0018.md`、`dispatch/DRW-0018/dry-run.md`、
   `dispatch/A1-DRW-0018/`、`reviews/DRW-0018.rev4.review.json`。不碰其它图纸、`prd/`、`arch/`、
   `ledger/`、`reviews/P2-DEBT.json`；不 Git。
2. **不注册、不写账本**：真仓库只用 `--stage list`；`--stage full` 只在 `%TEMP%` 副本里跑。
3. **不许把 red 改 green**、不许删断言/删 case；findings 的修法要能由命令推出。
4. **报告只能在评审落盘后写**；`gates.log` 只许工具追加。
5. 若发现需要改 ARCH/PRD 才能修 → 写 `blocked.md` 停下（那是架构/需求变更）。

## 证据

```bat
set PYTHONPATH=src
py -m codist.drawing check --stage list drawings/DRW-0018.md   > run/01-check-list.out 2>&1
py -m codist.review check --type drawing --root .              > run/02-review-check.out 2>&1
py -m unittest discover -s tests -t .                          > run/03-unittest-all.out 2>&1
rem 隔离副本里的 --stage full 也落 run/04-full-copy.out（含退出码）
```

## 回执

`report.md`（`STATUS: done`）+ `receipt.md`：3 条 findings 的逐条处置（改了哪行、为什么能由命令推出）、
@7 迁移新增的 `infrastructure`/`handover` 清单、rev4 的 `drawing_hash` 与 md sha256、
干跑缺口与处置、评审计数、测试计数、明确「没注册 / 没 Git / 没碰账本」。
