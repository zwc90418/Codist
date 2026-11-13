# M6 开工就绪清单（2026-11-12 23:55，督导核验）

**结论：M6 可以开工，但本轮不派工。** 判据、图纸、覆盖、门禁、授权五项都已就位；
`closure check --milestone M6` 的 186 条缺口**全部是"还没施工"**，没有一条是"没规划／没认领／
契约矛盾"。剩下的两件事都不阻塞开工：DRW-0016 rev4 的一段归属措辞（§5 与 §1 不一致，记债）、
以及 grant 是否收紧到逐图（授权粒度问题，需操作员裁决）。

## 1 事实表（都可复跑）

| 项 | 值 | 怎么核 |
|---|---|---|
| PRD | rev31，`f90f4a5e…`，164 AC / 139 REQ | `prd/REGISTRY.json`、ledger seq233 |
| ARCH | rev17，`aa524085…`（只换 pin） | `arch/ARCH-0001.md`、ledger seq234 |
| MILESTONES | rev22（pin 到 rev31/rev17） | ledger seq235 |
| M6 范围 | 30 REQ / 35 AC | `plan --check` exit 0 |
| 图纸 A | DRW-0016 **rev4**，`17433b5f…`，seq236，12 任务 / 44 步 / **23 AC** | `drawing check … --stage list` = pass |
| 图纸 B | DRW-0019 **rev3**，`4216a19c…`，seq237-239，3 任务 / 27 步 / **12 AC** | `drawing check … --stage list` = pass |
| 覆盖 | 35 / 35 AC、30 / 30 REQ 都有图认领 | `closure check -m M6` → 「没有图认领」= **0** |
| 缺口 | 186 = 114 条步骤/case 证据「实际退出 1」+ 67 条 AC 的 unittest 目标还不存在（`E_AC_UNREACHABLE`）+ 5 条 AC 判据（`prompts/review.md` 缺、4 条人工记录缺）——全是未施工 | `dispatch/DRW-0016/rev3/m6-gaps-after19.txt` |
| 测试 | 全量 **2530 tests OK**（含此前两条 EP-02 红） | `dispatch/DRW-0016/rev4/verify-sup-full.log` |
| 其他门禁 | `plan --check`／`review_debt check`／`claims check`／`doctor`／`registry rebuild --check`（108 条与账本一致）全 exit 0 | 各自命令 |
| 评审债 | `REVIEW-DEBT.json` 21 条未清 + PRD rev31 的 6 条 open（RV-11…RV-16，含 RV-17 流程债） | `review_debt check` |
| 授权 | `GRANT-M5C-M6-2026-11-12` 有效至 2026-11-30，`scope.milestones=[M5C,M6]`、`scope.drawings=[DRW-0016]` | `impact status` 通道④ |

## 2 第一条派工（等指令）

- 顺序：DRW-0016/T01 → T02 → … → T12；DRW-0019 的 T01–T03 与 T07–T12 可并。
- 派工门禁：`dispatch_request` 对 DRW-0016 由 grant 的 `scope.drawings` 放行；DRW-0019 的派工
  目前靠同一 grant 的**里程碑相交**放行（见 §3 第 1 条）。
- 每个任务开轮前：`drawing check … --stage list` 复核、读 rev31 的 AC 原文、按 `dispatch/<图>/<任务>/prompt.md` 派。

## 3 开工前已知的、不阻塞开但必须记账的事

1. **grant 粒度**：DRW-0019 注册时 `E_IMPACT_HOLD` 没触发——因为 `grant_allows` 在拿不到任务号时
   退回"图纸或里程碑相交"，而 grant 的 `scope.milestones` 含 M6。`scope.drawings` 只写了
   DRW-0016 却放行了 DRW-0019。要么承认"里程碑相交即放行"是设计，要么把 grant 收紧到逐图
   （后者需要操作员重签一条 grant）。**建议**：M6 期间承认现状，收口前由操作员裁决是否收紧。
2. **DRW-0016 rev4 §1 的归属措辞**：那里说 8 条横切 REQ「由各自里程碑的图纸与收据证明」，
   与 §5「12 条横切 AC 由 DRW-0019 承接（其中 AC-27/28/41/73 的实现模块还不存在）」矛盾。
   rev4 已注册、改措辞要一次新 revision，本轮不动；记为债，owner=supervisor，到期=M6 收口前。
3. **DRW-0019 自评审剩 1 条 P2**：`closure#run_cases` → `review_checks#gates` →
   `review_debt#closure_gate` 的委托链要改 DRW-0016/T12 的调用点，本图无权改；随 T12 施工轮解决。
4. **码表缺口**：DRW-0019 需要 `E_SKILL_DRIFT` / `E_RULE_STALE` / `E_PROGRESS_STALE`
   三类静态判据，当前码表没有，本轮按已登记码绑定并记录——属 M6 施工轮要补的规则。
5. **仍未建**：`ManualPolicy`（AC-141/c1…c5）、`ReviewRecord` c5/c6（AC-132）、四条探针
   （T02/C-03、T04/C-03C-04、T05/C-02）、T06 的 grant-channel 夹具、以及 DRW-0019 的 12 条 AC。
6. **`task.*` 事件从未写过**：M6 的收口证据靠 closure 的执行收据；任务走账本从 M7 运行时重开。
7. **RUN7 → RUN8 的判据修复已生效（`dispatch/RUN7/verdict.md`、`dispatch/RUN8/verdict.md`）**：
   RUN7 的两条 P1 已修好——负例码闭集改成全仓错误码（RUN8 的 13 条负例各写真实账本码，无一条
   `E_FIELD_MISSING`），`e2e.covers` 出口让入口回到真实 CLI（RUN8 的 7 个 EP 全是
   `codist.ledger …`，不再是 13 个测试套件）。首轮结构失败 39 → 3。**仍欠两处教程修正**（我上一轮
   写进 skill 的）：`consumes` 不能写空数组（实现报 `E_FIELD_OUT_OF_RANGE`）、red 示例必须点名
   真实入口/wiring 边（否则 `E_STEP_INTENT`）；另欠 §3 的 `resolution_by`/`created`/豁免/闭包码
   四处文案。这些**不阻塞开工**，但下一张冷启动图会照错教程写；建议开工前用一轮小修解决。
8. **DRW-0019 的证据形态偏弱（`dispatch/RUN8/compare.md` §4）**：16 个入口里 **12 个是
   `-m unittest` 目标**、16 条负例里 **13 条是 unittest 探针**，没有一条用 `e2e.covers`——
   和 RUN7 同型（测试当入口、探针当负例）。成因是这批 AC 是库级行为（评审通道/退避/规则注入），
   产品入口只有 3–4 个。**处置建议**：收口前决定"补真实 CLI 入口"或"在图里写明这些 AC 的可执行
   面就是测试并给理由"；在此之前不要把它的入口当产品入口证据引用。DRW-0016 rev4 接近 RUN8
   的形状（7/9 真 CLI、15 种负例码），不用动。

## 4 这一份不能证明什么

- 不证明任何一个 M6 任务的实现存在（186 条缺口每条都在说"还没建"）。
- 不证明真实外部评审通道可用（通道 ①–④ 与探针都还是夹具级）。
- 不证明 M6 能收口；只证明"开工不会因为规划/契约/授权卡住"。
