# 接班理解（2026-11-30T00:05+08:00，本会话）

## 1 现状

**账本**：`ledger/HEAD.json` 的 `last_seq` 是 **1309**（交接书写 1308；实测多出 seq 1309，见 §5）。`py -X utf8 -m codist ledger verify --full` 退出 **0**。seq 1308 是 `drawing.validated`（DRW-0048 rev1），seq 1309 是 `capability.denied`（`supervisor.handover`，actor `anonymous`，reason=missing supervisor lease credentials，2026-11-30T00:02:02+08:00）。

**上游三件**（均已按账本核对）：

| 对象 | 版本 / 事件 | 关键事实 |
|---|---|---|
| PRD-0001 | rev51，`prd.registered` seq 1304 | **202 REQ / 228 AC**；`prd_hash 7f839cd5…`；正文 SHA-256 `6e2d9efd…`，354541 字节 |
| ARCH-0001 | rev52，`arch.registered` seq 1306 | 钉 PRD rev51；4 个 planned 模块 `grant`/`review_docs`/`rebind`/`inbox`；层、依赖、棘轮内容未变 |
| plan | rev35，`milestones.confirmed` seq 1307 | M10A 10 / M10B 5 / M10C 6；plan 摘要 `e5ecddc5…` |

**首图 DRW-0048**：rev1 已注册（`drawing.validated` seq 1308，`drawing_hash c9b986559bb1eb06…`），milestone **M10A**，`entry=T01`，任务 **T01–T04**，scope = **REQ-186 / 190 / 192 / 201 ↔ AC-212 / 216 / 218 / 227**。依赖：T01 为入口；T02、T04 依赖 T01；T03 依赖 T01 + T04。

| 任务 | 范围 | 交付（机器块） | 证据 |
|---|---|---|---|
| T01 | REQ-201 / AC-227 | 新建 `src/codist/grant.py`、`tests/test_m10_grant.py`；改 `src/codist/ledger_shapes.py`；`grant` 是 ARCH rev52 的 planned 模块，T01 唯一生产者 | C-01…C-08（AC-227/c1–c6） |
| T02 | REQ-186 / AC-212 | 改 `src/codist/drawing.py`（`close_drawing` 增 `basis`）、`src/codist/closure.py`；新建 `tests/test_m10_close_basis.py`、`dispatch/M9/historical-close/manifest.json`（21 图） | C-01…C-08（AC-212/c1–c7） |
| T03 | REQ-190 / AC-216 | 改 `src/codist/flow_model.py`（`BLOCK_CODE_TABLE@2` 增 `BLOCK_NO_ROUTE`）、`src/codist/supervisor_judge.py`；新建 `tests/test_m10_redispatch.py`、`dispatch/M9/redispatch-list.json` | C-01…C-06（AC-216/c1–c5） |
| T04 | REQ-192 / AC-218 | 改 `src/codist/doctor.py`（`--preflight worker\|supervisor`）、`src/codist/worker.py`（预检、运行时行限、仓外 TEMP、`--dispatch-target`）；新建 `tests/test_m10_preflight.py` | C-01…C-05 |

**首图放行记录**：`reviews/PRD-0001.rev51.review.json`，`codist review check --type prd` 退出 0（`records=ok`）。结论 `pass-with-notes`，**P0=0 / P1=0 / P2=2 / P3=0**，`coverage.req_refs=202`、`ac_refs=228`，`input.artifact.sha256` 与当前 `prd/PRD-0001.md` 逐字一致（`6e2d9efd…`）。两条 P2 均为 `owner=supervisor`、机器字段 `due=2026-12-31`（正文写「到期=M10 收口」）。注意其 `mode` 字段是 **`delta`**，见 §5。

**两笔 P2 债**（不阻断首图）：

1. `AC-167/c7–c10`：四个指定旧测试方法不存在，不能当 M9 已验收证据，合并记一项测试债。销债须分别证明 c7 旧收据只读回放不写状态、作新提交被拒且不进 `completed`；c8/c9 未达上限时 `argue`/`propose` 停止调用、封存材料并进入对应 pending；c10 两轮自审从 P1 到清零、提交后获受理且无第三次调用。
2. `AC-167/c11`：新目标只证明了「同派发、相邻轮」，这条命令单独证明不了「前报已落盘」；须把持久化接缝（真实候选文件的生成、删除后拒绝、恢复）纳入 c11 的可执行证据。

两笔均 `owner=supervisor`，due 机器值 `2026-12-31` / 正文口径 M10 收口。

**仓库**：`git rev-parse HEAD` = **`c742e1ed15e82b3997b3eede76f45df617e4e6c3`**。`git status --porcelain` 有 270 项，含 `run/`、`inbox/`、`workers/`、`briefs/`、`codist/` 等运行时/派工产物与既有未提交工作树（另有 `run/t05-tmp-*` 读取告警）；我没有逐项归类，只确认它们不是本轮新增。`run/supervisor/wake_packet.json` **不存在**（起督导前无需清遗留包）。

**开图前检测**：`dispatch/DRW-0048/pre-construction-check.md` 十项全绿；收据时序为干跑 23:53:55（`c9b98655…`）→ confirmation 23:56:36（`operator@2026-11-29:fix-1-6#DRW48`）→ 注册 23:56:40（seq 1308），顺序成立、无倒填。

**`codist.next`**：`阶段=dispatch`，建议 `激活候选 DRW-0048/T01`，阻塞原因「T01 尚未激活为 current_task」。

**scope 边界**：M10A 共 10 条 REQ；首图只做 186/190/192/201。**182/184/193/196/197/198 六条尚无图纸，不做。**

## 2 下一步

前提：§5 的通道与评审归属问题先由前任确认；确认后按下面顺序执行。所有命令前设 `$env:PYTHONPATH='F:\codist\src'; $env:PYTHONIOENCODING='utf-8'`。

1. **两条激活**（先不带 `--write` 看形状，再用**执行时的真实墙钟**写入；不写未来、不倒填）：
   ```
   py -X utf8 dispatch/M9/ledger_task_event.py --type task.activated --drawing-id DRW-0048 --task-id T01 --revision 1 --capability-ref "operator@2026-11-29:fix-1-6#M10A" --reason "M10A 首图开工" --at <now> --write
   py -X utf8 dispatch/M9/ledger_task_event.py --type drawing.activated --drawing-id DRW-0048 --revision 1 --reason "M10A 首图开工" --at <now> --write
   ```
   图级 `drawing.activated` 必须补：活动图引脚只认它，缺了督导第一个 tick 就 `E_SUPERVISOR_WAKE_INVALID`。

2. **入队**：`py -X utf8 -m codist.supervisor queue add DRW-0048`。

3. **写 T01 派工书并派工**：
   - 新建 `dispatch/DRW-0048/T01/prompt.md`，按 `docs/DISPATCH-TEMPLATE.md`，范围只取 T01 与 REQ-201/AC-227；禁区、证据命令、`report.md`/`blocked.md` 规则照模板；明确「不跑全量套件、不 Git、不自评审（若走 codex 通道）」。
   - 交接书字面命令：
     ```
     py scripts/dispatch_session.py new --title "DRW-0048/T01 授权命令" --prompt-file dispatch/DRW-0048/T01/prompt.md --workspace-path .
     py scripts/dispatch_session.py wait --session-id <sid> --until-file dispatch/DRW-0048/T01/report.md
     ```
     其中 `wait` 必须挂受管后台任务，起完立刻结束本回合。
   - 但操作员通道优先级写的是 worker 走 codex `gpt-6.2-sol`：
     ```
     cmd /c codex exec --skip-git-repo-check -m gpt-6.2-sol -c model_reasoning_effort="high" -s workspace-write -C F:\codist -o <out>.md -
     ```
     两条路不一致，先按 §5 确认再执行。

4. **起督导**：`py -X utf8 scripts/supervisor_watch.py`，**只这一条命令**、挂 `run_in_background`，然后结束回合等通知。退出码 0=有唤醒包 / 1=等待超时 / 2=督导异常且无包。

5. **验收口径**（收到回执后，只读核验，不代改代码）：
   - `report.md` 首行 `STATUS: done`；被引用的 `codex-r*.md`（或等价评审产物）真实存在，轮次数=文件数，P0/P1/P2 计数与评审文件逐条一致；评审未落盘前只能是 `blocked.md`。
   - T01 证据 `C-01…C-08` 分别对应 AC-227/c1–c6 与整包入口/账本边界；`tests/test_m10_grant` 全绿；`ledger_shapes` 只登记本图批准的三个可选字段，未改历史必填键。
   - 工作区写集只含 T01 声明文件，未改账本/图纸/评审/计划，未 Git；`E_AC_UNREACHABLE` 只是 warning，不能当验收通过。
   - P0/P1 清零、P2 有 owner+due 且经督导接收后，才写 `task.accepted`；评审由 worker 发起（或按 §5 确认的通道由督导另起只读 astra），模型名写全 `gpt-6.2-astra`。

## 3 我会遵守的硬约束

1. **一个事实一个权威**：`current_task` 只由督导写；图纸机器块只由校验器写；任务/图状态只从账本事件派生，不手改 `HEAD`、`REGISTRY`、`current.jsonl`。
2. **worker 只申请不自裁**：缺口只走 `propose(repair|fix-only|continue)` + 理由，不改图纸、不自行决定停不停；我裁决后重派，不替它绕门。
3. **异步结果不进同步判据**：本轮验收只看轮内可确证的 `report.md`、证据文件与命令退出码；评审结论与远端回执归下一个 tick。
4. **施工轮督导不碰代码与 Git**：不写 `src/`、不改图纸、不 `git add/commit`；轮外提交只小批次暂存本任务文件，绝不 reset/checkout/clean 覆盖他人改动。
5. **授权归操作员**：PRD/需求授权、历史关图授权、豁免授权只认操作员当班签署的 `capability_ref`，不跨 revision 复用，不代签。
6. **scope 纪律**：首图只认 186/190/192/201；不顺手验收 182/184/193/196/197/198，也不声称 `REQ-187` / `REQ-202`（M10B）已实现。
7. **长程只由 `codist.supervisor` 持有**：我不开宿主 Goal；入队或派工后立即结束回合等唤醒，不用 `job_output(wait)`、`Start-Sleep` 硬等。
8. **不伪造证据**：不编造命令输出，不把没跑的测试写成已跑，不删验收用例/AC case 换绿灯；卡住就写 `blocked.md` 并点名缺哪条事实。
9. **时间真实**：激活、签署、干跑、注册一律用执行时的真实墙钟，不写未来、不倒填、不改旧事件；事件读取按 `now` 过滤。
10. **收口前先对账**：`ledger verify --full`、`review_debt check`、`plan --check`、`codist.next` 都过一遍再声明完成。

## 4 易踩坑

按我会遇到的顺序：

1. **只补任务级激活**：漏 `drawing.activated` 时，账本有 `task.activated` 但督导第一个 tick 报 `E_SUPERVISOR_WAKE_INVALID: active drawing does not match the verified next route` 并停机。
2. **`--at` 写成未来**：账本读取按 `now` 过滤，到点前事件不可见；现象是「账本里明明有 rev 激活，督导仍按旧 rev 停」。必须用执行时真实墙钟。
3. **遗留唤醒包**：`run/supervisor/wake_packet.json` 有上一轮包时，新督导会当「已唤醒」立即停机，或 watch 误判（实测 25 秒内被杀）。本次起督导前已确认该文件不存在；每次起之前仍要查。
4. **回合内阻塞等待**：`job_output(wait)` / `Start-Sleep` 会让回合收不到外部投递（2026-11-27 实测白等半小时）。任何等待只能「挂后台 → 结束回合 → 等通知」。
5. **派错通道/模型**：施工必须 `gpt-6.2-sol`、评审 `gpt-6.2-astra`，名字写全；`gpt-6-astra` 会静默落到旧模型。`dispatch_session.py` 默认是 DSH `deepseek-flash`，与「worker 双 codex 优先」不一致（见 §5）。
6. **worker 自评审**：codex worker 内起嵌套 codex 会 `failed to initialize in-process app-server client: 拒绝访问`；评审必须另起一条只读 astra 命令。派工书里要写清由谁发起（见 §5）。
7. **报告抢在评审前**：`report.md` 先于 `codex-r1.md` 落盘即流程违规（RUN8 形状：21:10 写 done，21:15 评审才出现）。评审未落盘只能有 `blocked.md`，不得提前创建 `report.md`。
8. **`gates.log` 手记**：非 `ANNOTATION` 行必须带真实 `run/*.out` + 64 位 SHA-256；`ANNOTATION` 不写精确时刻。F1–F4 拿不到就写 `blocked.md`，不能用 mtime/sha256 冒充「同次调用」。
9. **评审记录形状**：`codist/review@2`；`mode` 只能 `baseline|delta`；`stage` 是中文枚举；`coverage.req_refs/ac_refs` 必须列全；P2 必带 `owner`+`due`，否则注册门 `E_FIELD_MISSING /findings`。
10. **增量评审当全版**：首图放行必须 coverage 全量（202/228）并绑 PRD 正文字节；当前记录 coverage 是全量，但 `mode=delta`，见 §5。
11. **`E_AC_UNREACHABLE` 当证据**：`tests/test_m10_*` 未实现时它只是 warning；不能因为 `prd check` 退 0 就声称对应 AC 验收通过。
12. **同图模块写权冲突**：一个模块只能一个属主，`depends_on` 不转移写权，`handover` 只跨图；T01 独占 `ledger_shapes.py`、T04 独占 `worker.py`、T03 独占 `flow_model.py`/`supervisor_judge.py`，其它任务只读复验。冲突会报 `E_OWNER_DUPLICATE`，只能督导裁决。
13. **`forbidden` 宽 glob**：`src/codist/supervisor*.py` 会误伤 `supervisor_judge.py`；必须逐文件枚举，只给 T03 放行 `supervisor_judge.py`。
14. **PRD 改一处级联**：`prd confirm --resign` + `prd register` → ARCH 跟 pin（还要 `grant.recorded` + 棘轮快照 + marker）→ plan 跟 pin → `impact_cone record --pair` → 三份新占位 → `plan --write`；漏一环即红（`E_PRD_HASH_MISMATCH` / pin 不一致 / `E_FIELD_MISSING`）。
15. **ARCH 注册缺授权**：注册前必须有 `grant.recorded`，`reason` 逐字等于 `arch_ratchet._reason(marker, parent_sha, changes)`，marker 指新快照；否则注册门拒绝。
16. **图纸哈希口径**：`drawing_schema.drawing_hash(block)` **不含 confirmation**；干跑收据的 `drawing_hash` 必须逐字相同。内容一改，旧干跑收据立即作废。
17. **未注册图升 revision**：首次注册必须 rev1；直接改 rev1 内容，别写 rev2，否则 `E_REVISION_NOT_MONOTONIC`（`E_ALIGNMENT_REQUIRED` 会跟着来）。
18. **图纸注册后漏收尾**：`review_debt check` 要求该图在 `reviews/REVIEW-DEBT.json` 有条目；`plan --check` 会 stale，需 `plan --write`。
19. **`impact_cone` 用错入口**：它是模块，`py -m codist.impact_cone check --pair …`；`codist impact` 是另一回事。
20. **astra 评审耗时**：10–40 分钟，必须后台起、结束回合等通知；codex `console.log` 在结束前 0 字节是正常，不是卡死。
21. **重测试整包跑**：`tests.test_supervisor_*` 会跑十几分钟；先跑 `test_next` / `test_review_lenses` / `test_p2_debt_gate` / `test_review_debt_dispute_atomic` 子集。
22. **worker 的 blocked 是真的**：前两轮 codex worker 都因真门禁停过（模块写权冲突、未注册图升版）并留 `repair-blocked.md`；别让它绕门，先裁决再重派。
23. **动手验收 scope 外 REQ**：前三轮评审反复咬「顺手验收 scope 外 REQ」；T01 只对 REQ-201/AC-227。

## 5 不确定或需要确认的点

1. **账本 head 与交接书不一致**：交接书写 1308，实测 **1309**；多出的 seq 1309 是 `capability.denied`（`attempted_type=supervisor.handover`，actor `anonymous`，reason=`missing supervisor lease credentials`，2026-11-30T00:02:02+08:00），`ledger verify --full` 仍为 0。请确认：这是前任一次预期的交接写入尝试（被拒、无状态变更，可忽略），还是需要我先查清再开工？
2. **T01 走哪条施工通道**：交接书 §2.3 写 `py scripts/dispatch_session.py new`（DSH，默认 `deepseek-account/deepseek-flash`），但同书「通道优先级」写「worker 双 codex 优先，施工 `gpt-6.2-sol`」，`docs/M8/OPS-LOG.md` 也记录过把 `dispatch_session.py` 当施工 worker 通道属偏差。请确认 T01 用哪条；我倾向 **codex `gpt-6.2-sol` 直派**，`dispatch_session.py` 仅作兜底。
3. **评审由谁发起**：交接书 §2.5 说「评审由 worker 自己发起」；`docs/DISPATCH-TEMPLATE.md` 的 codex 表却说 codex worker 内起不了嵌套 codex、评审必须由督导另起 astra；`AGENTS.md` 又说督导「不替 worker 发起评审」。三处口径不同。请确认 T01 的 astra 评审是 worker 起、督导起，还是另有固定入口（`scripts/review.py`）。
4. **放行记录的 `mode=delta`**：`reviews/PRD-0001.rev51.review.json` 的 coverage 是全量 202/228、绑定了 PRD rev51 正文字节，但 `mode` 字段是 `delta`（r4 全版复核）。请确认这满足「首图放行记录必须是全版收据」的门槛，还是需要把 `mode` 改成 `baseline` 后重新验门。
5. **P2 债的到期口径**：机器字段 `due=2026-12-31`，正文写「到期=M10 收口」。请确认销债跟踪以哪个为准（我暂按机器字段记录，收口前按 M10 口径清零）。
