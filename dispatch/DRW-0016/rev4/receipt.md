# DRW-0016 rev4 注册收据

**结论：rev4 已注册**（`drawing.validated` seq **236**，`revision=4`，`reason=scope`，
`drawing_hash=17433b5f00a88fb1d331c3b0abe482ce83f82ee2aad081f5de5e41e74238423c`）。
机器块 `codist/drawing@7`，pin **PRD-0001 rev31** / **ARCH-0001 rev17**；scope 22 REQ / **23 AC**、
12 个任务、milestone M6；`scope_change.added_refs = ["AC-141"]`、`removed_refs = []`。
本版做四处调整：pin 换 31/17、认领 AC-141、删掉自指的 C-01 并新增 C-05、T02 的 AC-132 对齐 c1…c6。

## 1. 逐条命令与退出码

命令均在 `F:\codist`，每条前设 `PYTHONPATH=src`、`PYTHONIOENCODING=utf-8`。

| # | 命令 | 退出码 | 说明 |
|---|---|---|---|
| 1 | `py dispatch/DRW-0016/rev4/build_rev4.py` | 0 | 从 rev3 源（备份 `dispatch/DRW-0016/rev4/DRW-0016.rev3-source.md`）生成 rev4 正文 + 机器块；revision=4、重算 confirmation hash |
| 2 | `py dispatch/DRW-0016/rev4/verify_rev4.py` | 0 | 56 条自检全 OK：pin / prerequisite / 计数 / scope+traces / D-08 / C-01 删除 / C-05 / X-03 / T02 c1…c6 / T07 / T08 / §5 / placeholder / dry-run 绑定 |
| 3 | `py -m codist.drawing check drawings/DRW-0016.md --stage list`（首跑） | 2 | 预期失败：`E_DRY_RUN_OPEN`、`E_PLACEHOLDER_MISSING`、`E_WIRING_UNWALKED`（删 C-01 后 EP-03 没人走）；先补 dry-run 与占位 |
| 4 | `py dispatch/DRW-0016/rev4/make_placeholder.py` | 0 | 用 `codist.review_placeholder.make_placeholder` 生成 `reviews/DRW-0016.rev4.placeholder.json`（`created_by=supervisor`，`target_milestone=M6`） |
| 5 | `py -m codist.review_placeholder check reviews/DRW-0016.rev4.placeholder.json` | 0 | 占位形状合法 |
| 6 | `py -m codist.drawing check drawings/DRW-0016.md --stage list` 二跑 | 2 | `E_E2E_MISMATCH`（EP-03 的 invoke/e2e 不同签名）；把 e2e 一并换成 `CasesExecution` 后清零 |
| 7 | `codex exec -m gpt-6-astra -c model_reasoning_effort="high" -s read-only -C F:\codist -o ... -`（r1） | 0 | 只读静态评审：P0 无、P1 无、3 项 P2（T07 权限冲突、W-08 负例超出证据、§5 静态边界缺失） |
| 8 | 同上（r2，修完 r1 三项后） | 0 | r1 三项 P2 关闭；新增 1 项 P2（dry-run hash 更新错段）+ 1 项 P3（§5 边界范围过宽） |
| 9 | 同上（r3，再修后） | 0 | **P0/P1/P2/P3 全清** |
| 10 | `py -m codist.drawing amend drawings/DRW-0016.md --reason scope --of 3` | 0 | `pass`；写入 seq **236**。**裸 CLI 直接成功，没有用注入时钟的 wrapper**（原因见 §4.1） |
| 11 | `py -m codist.plan --write` | 0 | `docs/PROGRESS.md` 显示 `DRW-0016 rev4`、账本 seq 236 |
| 12 | `py -m codist.impact status` | 0 | 当前对 minor；hold=True，通道③/④可用；授权 `GRANT-M5C-M6-2026-11-12` 未过期 |
| 13 | `py -m codist.drawing check drawings/DRW-0016.md --stage list` 复跑 | 0 | `pass` |
| 14 | `py -m codist.prd check prd/PRD-0001.md --stage list` | 0 | 只有既有的 `warn`（AC-13/16/18/21/23/24/26/27/28/41/73/152…164 的施工前未解析），**没有 AC-141 相关报错** |
| 15 | `py -m codist.drawing check drawings/DRW-0016.md`（full） | 0 | `pass`；已注册内容的重放不过注册门 |
| 16 | `py -m codist.drawing registry rebuild --check` | 0 | `drawings/REGISTRY.json 与账本一致：105 条` |

## 2. 十四项改动逐项落点

行号指注册后的 `drawings/DRW-0016.md`。

| # | 合同项 | 落点（行） | 一句话 |
|---|---|---|---|
| 1 | pin 换 rev31 / rev17 | 图级 `prd` :123-127、`architecture.arch` :129-133；正文 :6、:30-31；12 个 `traces.prd` :1369、:1622、:1839、:2075、:2259、:2447、:2634、:2820、:2995、:3199、:3410、:3741 | 13 个 PRD 对象逐字段等于 `f90f4a5e…`；ARCH 是 `aa524085…` |
| 2 | prerequisite 30→31 | :1163、:1423、:1680、:1903、:2128、:2306、:2497、:2695、:2885、:3072、:3266、:3481 | 12 个任务全部 `prd_registered(PRD-0001,31)` |
| 3 | 计数 22→23 AC | :1、:10-11、:16、:19、:83 | §1 改为 `AC-132…AC-141（10 条）+ AC-152…AC-164（13 条），共 23 条` |
| 4 | scope + T01 traces 加 AC-141 | `scope.ac_refs` :1062；T01 `traces.ac_refs` :1379 | 两处一起加，避免 `E_TRACE_AC_UNCOVERED`；AC-141 在 AC-140 之后 |
| 5 | T01 边界扩到 command/manual | 标题 :1158；§3 表 :39；`authority_of` :1389；模块职责 :195（closure_model）、:202（prd_schema） | authority 由 `closure_model#case_results` 改名为 `case_and_manual_policy`，W-08 的 `to` 同步（:607） |
| 6 | 新增 D-08 | :1348-1364 | `tests/test_m5b_checks.py`、`kind=artifact`、`infrastructure.owner=T01`；**不用 `created`** |
| 7 | 删除 C-01 | 旧步骤已删；`done_when.evidence` :1217-1222；§5 :85-88；`must_not` :1255 | 整步删除（不是改命令）；§5 与 `must_not` 各写「不得把 `closure check` 本身写成步骤命令」 |
| 8 | 新增 C-05 | :1203-1214；`done_when.evidence` :1221 | `{python} -m unittest tests.test_m5b_checks.ManualPolicy`，green/exit 0，`expect` 点名 AC-141/c1…c5 |
| 9 | X-03 + fail + must_not 反例 | X-03 :1244-1249；fail :1228；must_not :1256 | 五种形态各自结论；反例是「两判据塞一条 command / manual 缺 why·judge·due 仍通过」 |
| 10 | T02 对齐 c1…c6 | action :1429、do :1435、expect :1437、X-01 :1509、fail :1501、D-04 :1568 | D-04 点名 `test_c5_incomplete_axes_rejected` / `test_c6_pass_with_notes_registrable` 由施工轮补 |
| 11 | T02/C-05 读 rev31 | :1477 | `do` 从 rev30 改为 rev31 |
| 12 | T07 / T08 措辞 | T07 D-01 :2554、`must_not` :2626/:2629；T08 do/action :2725/:2728、X-01 :2808、D-02 :2765、D-04 :2792 | T07 补 REQ-127 主体边界；T08 限定为「同一输入快照下报告本身的校验与序列化」 |
| 13 | §5 整段重写 | :81-113 | 删旧文本债段；写四处调整、12 条横切 AC 由 DRW-0019 承接（:97-98）、EP-03 只登记不收口证据（:99-104）、静态边界（:105-108） |
| 14 | 干跑记录 | `dispatch/DRW-0016/dry-run.md` :38-56 | 绑定 rev4 与 `17433b5f`，链接 `rev4-dryrun/report.md`，逐条采纳/不采纳 + 理由 |

## 3. 注册事实

- 事件：`drawing.validated` seq **236**，`at=2026-11-12T15:14:00.869Z`，`reason=scope`。
- `drawing_hash`：`17433b5f00a88fb1d331c3b0abe482ce83f82ee2aad081f5de5e41e74238423c`（前 8 位 `17433b5f`）。
- `json_hash`：`853d12f23ed0305334bc47600a6d8aaa51f3aa080581b4b3e3deaf12c40d0a0f`。
- `scope_change`：`added_refs=["AC-141"]`、`removed_refs=[]`；`task_ids=T01…T12`（未增删）。
- 派生产物：`drawings/DRW-0016.rev4.json`（`codist/drawing-json@1`，由 amend 写）、
  `drawings/REGISTRY.json` 追加 rev4（`at=2026-11-12T15:14:00.869Z`）。
- 占位：`reviews/DRW-0016.rev4.placeholder.json`，`artifact.hash` 为全值，`created_by=supervisor`，
  `at=2026-11-12T23:00:00+08:00`，`target_milestone=M6`。
- confirmation：`by=supervisor`、`at=2026-11-12T23:00:00+08:00`、
  `capability_ref=arch/grants/GRANT-M5C-M6-2026-11-12.json#grant_id`、`drawing_hash` 已覆盖当前内容。

## 4. 与干跑报告的差异处置

干跑报告见 `dispatch/DRW-0016/rev4-dryrun/report.md`；逐条采纳/不采纳记录在
`dispatch/DRW-0016/dry-run.md` 的 `## rev4 干跑（2026-11-12）`。以下是**与合同预期不同的三处**：

### 4.1 注册没有用注入时钟的 wrapper（裸 CLI 直接成功）

合同 §3.4 预期：`amend` CLI 缺 `--now`，有独立任务授权时会报 `E_IMPACT_GRANT_SHAPE`，因此要用
`dispatch/DRW-0016/rev3/amend_with_clock.py` 同款入口注入时钟。实测**裸 CLI 直接 `pass`（exit 0）**：

- 原因：当前对 `PRD-0001.rev31__ARCH-0001.rev17` 判定 minor，且这是**单边再升版**，影响面 hold 由
  **通道③**（`impact status` 明示「通道③ 可用」）解除；`drawing_register` 点位的 hold 已清，
  不需要读授权过期时间，因此没有触发 `E_IMPACT_GRANT_SHAPE`。
- 因此本轮**没有运行 `amend_with_clock.py`，也没有任何 `--now` 注入**；事件 `at` 是 CLI 自身写的真实墙钟
  `2026-11-12T15:14:00.869Z`。这不是「用了 CLI 的 `--now`」（CLI 仍没有该参数），而是「这次不需要读时钟」。
- 工具缺口仍在：只有通道④ 单独放行时，裸 `amend` 仍会 fail-closed；该缺口留待单独一轮修 `--now`，
  本轮不动 `src/`。

### 4.2 EP-03 的 invoke/e2e 被换掉（合同只要求「只作入口登记」）

删掉 C-01 后，`E_WIRING_UNWALKED` 要求 EP-03 的 `created_by`（T01）或其下游有步骤执行它的 `invoke`，
而把 `closure check` 写回步骤又违反第 7 条的自指禁令；`E_E2E_MISMATCH` 还要求 `invoke` 与 `e2e.cmd` 同签名。
所以把 EP-03 的 invoke/e2e 都换成 `{python} -m unittest tests.test_audit_fixes.CasesExecution`（C-04 真的跑它），
`closure check --milestone M6` 只保留在 W-07/W-08 的 `negative` 与 §5 说明里，并明确**不作为 M6 收口证据**。
这是合同字面与机器判据的冲突；按「机器能判的必须过」处理，并在 §5（:99-104）写清。

### 4.3 T01 `must_not` 合并到 5 条

`codist.drawing_task.MAX_MUST_NOT = 5`。既有 4 条 + 合同要求的 closure 与 AC-141 各一条 = 6 条会
`E_FIELD_OUT_OF_RANGE`。把既有第 1 条（多数 case 通过不算整条）与第 4 条（只认领一条 case 不算整条）
合并为一条（:1252），保留两条语义，再加 closure（:1255）与 AC-141（:1256）两条，合计 5 条。

### 4.4 其它与报告不同、但不属「采纳/不采纳」的处置

- r2 指出 dry-run.md 第 3 行被误改成 rev4 的 hash：已恢复 rev3 历史值 `32c48592…`，rev4 段改为
  `17433b5f…`；干跑门禁接受 revision 或 hash 前缀，现在两者都满足。
- §5 新增「静态检查的边界」（:105-108）：类级目标只做文件级覆盖，`--stage list` pass 不证明
  `ManualPolicy` 存在，也不证明 `ReviewRecord` 的 c5/c6 已执行；施工验收必须核对实际方法与逐 case 收据。

## 5. 未证明 / 残留

1. **AC-141 的 5 条 case 仍待施工轮**：`tests/test_m5b_checks.py` 目前没有 `ManualPolicy` 类，
   C-05 现在会 `AttributeError`；本图只声明交付与覆盖，不把「测试还没写」当成已通过。
   `drawing check` 对类级目标不做方法级 AST，这条边界已写进 §5。
2. **AC-132 的 c5/c6 仍待 T02 施工轮**：`tests/test_audit_fixes.py:ReviewRecord` 目前只有 c1…c4；
   C-01 现在会退 0 但只跑 4 条。两个新方法
   `test_c5_incomplete_axes_rejected` / `test_c6_pass_with_notes_registrable` 已写进 D-04，由施工轮补。
3. **`amend --now` 工具缺口仍在**：本轮因通道③ 清 hold 而没有触发；通道④ 单独放行时仍会 fail-closed。
   未改 `src/`，建议单独一轮给 `amend` 补 `--now`。
4. **12 条横切 AC 不在本图**：AC-22/26/27/28/40/41/42/43/46/47/48/73 由 DRW-0019 承接
   （owner=supervisor，到期=M6 收口前）；本图不认领，也不出 DRW-0019。
5. **EP-03 / W-07 / W-08 的 `closure check` 仍是 negative 命令**：negative 不执行、不作为收口证据；
   M6 收口按 PRD 逐 case 执行，证据由各任务真测试与收据承担。
6. **`docs/MILESTONES.draft.md` 的旧计数**（报告 §4.1 #17）：不在本轮写权，属外部文档问题，
   不是 DRW-0016 的签名阻塞。
7. **本轮未跑全量测试套件**：合同未要求；评审者也只做只读静态复核（未跑测试）。C-05/C-01 的
   真实运行结果以施工轮收据为准。

## 6. 评审

- `codex-r1.md`：P0 无、P1 无、P2×3（T07 新旧权限冲突、W-08 负例超出证据、§5 静态边界缺失）。
- `codex-r2.md`：r1 三项 P2 关闭；新增 P2×1（dry-run 历史 hash 被覆盖）+ P3×1（§5 边界范围过宽）。
- `codex-r3.md`：**P0/P1/P2/P3 全清**；确认 pin/scope/D-08/C-01/C-05/T02/T07/T08/§5 未回退。
- 三轮均为 `-m gpt-6-astra`、`model_reasoning_effort="high"`、`-s read-only`、stdin 传提示，
  评审者未运行测试套件、未改文件。
