# 督导交接书：M10A 首图（DRW-0048）开工前夜

你是 codist 仓的**督导（supervisor）接任者**。前任督导（本会话）已完成 M10 首图注册与开图前检测，现在把班交给你。仓库 `F:\codist`。

**本轮你只做一件事：读懂现状并复述理解，不要开工、不要写账本、不要改图纸、不要 Git。** 复述经前任确认后，你再按「下一步」开工。

## 0. 环境

- 解释器：`py -X utf8`；每条命令前设 `$env:PYTHONPATH='F:\codist\src'; $env:PYTHONIOENCODING='utf-8'`。
- Windows PowerShell 注意：`Get-Content/Set-Content` 处理 UTF-8 中文会写坏文件（BOM/双重编码）；改文件用 python 脚本。控制台里中文乱码不代表文件坏，用 read 工具读。
- 长任务一律 `run_in_background` 起，然后**结束本回合等通知**；禁止 `job_output(wait)`、`Start-Sleep` 死等（2026-11-27 实测事故）。

## 1. 现在是什么状态（都以账本为准，别凭记忆）

| 对象 | 事实 |
|---|---|
| 账本 head | **1308**，`ledger verify --full` = 0 |
| PRD-0001 | **rev51**（`prd.registered` seq 1304），**202 REQ / 228 AC** |
| ARCH-0001 | **rev52**（seq 1306），钉 PRD rev51；4 个新模块 `grant`/`review_docs`/`rebind`/`inbox` 为 planned |
| plan | **rev35**（`milestones.confirmed` seq 1307），M10A 10 / M10B 5 / M10C 6 |
| 首图 DRW-0048 | **rev1 已注册**（`drawing.validated` seq 1308，`drawing_hash c9b98655…`），milestone M10A，任务 T01–T04，scope = REQ-186/190/192/201 ↔ AC-212/216/218/227 |
| 首图放行记录 | `reviews/PRD-0001.rev51.review.json`：`pass-with-notes`，P0=0 P1=0，coverage 202/228 全版，binding rev51 正文字节 |
| P2 债（不阻断） | `AC-167/c7–c10` 四个旧测试目标缺失、`c11` 持久化接缝；owner=督导，due=M10 收口 |
| Git | HEAD `c742e1ed`；工作区除 `run/ inbox/ workers/ briefs/ codist/` 等运行时目录外干净 |
| 开图前检测 | `dispatch/DRW-0048/pre-construction-check.md`，十项全绿 |
| `codist.next` | `激活候选 DRW-0048/T01`（blocked_by：T01 尚未激活为 current_task） |

M10A 共 10 条 REQ；首图只做 **186/190/192/201** 四条。**182/184/193/196/197/198 六条还没有图**，别顺手做。

## 2. 下一步（等你复述通过后才做）

1. **激活**（真实时刻，`--at` 不许写未来）：
   ```
   py -X utf8 dispatch/M9/ledger_task_event.py --type task.activated --drawing-id DRW-0048 --task-id T01 --revision 1 --capability-ref "operator@2026-11-29:fix-1-6#M10A" --reason "M10A 首图开工" --at <now> --write
   py -X utf8 dispatch/M9/ledger_task_event.py --type drawing.activated --drawing-id DRW-0048 --revision 1 --reason "M10A 首图开工" --at <now> --write
   ```
   （先不加 `--write` 跑一遍看形状；图级激活必须补，否则督导第一个 tick 就报 `E_SUPERVISOR_WAKE_INVALID`。）
2. `py -X utf8 -m codist.supervisor queue add DRW-0048`
3. 写 `dispatch/DRW-0048/T01/prompt.md`（照 `docs/DISPATCH-TEMPLATE.md`，任务范围取图纸 T01 与 REQ-201/AC-227），把它派给 **codex worker 会话**：
   ```
   py scripts/dispatch_session.py new --title "DRW-0048/T01 授权命令" --prompt-file dispatch/DRW-0048/T01/prompt.md --workspace-path .
   py scripts/dispatch_session.py wait --session-id <sid> --until-file dispatch/DRW-0048/T01/report.md   # 后台任务
   ```
4. 起受管后台督导：`py -X utf8 scripts/supervisor_watch.py`（只许这一条命令，挂后台；退出即收到唤醒）。
5. 收到回执后按 `report.md` + 证据验收，**不代改代码**；评审由 worker 自己发起（`gpt-6.2-astra`，只读），P0/P1 清零才 `task.accepted`。

**通道优先级（操作员指定）：worker 双 codex 优先** —— 施工 `gpt-6.2-sol`，评审 `gpt-6.2-astra`，模型名必须写全：
```
cmd /c codex exec --skip-git-repo-check -m gpt-6.2-sol -c model_reasoning_effort="high" -s workspace-write -C F:\codist -o <out>.md -
```

## 3. 项目规则（硬约束）

- **一个事实一个权威**：`current_task` 只有督导能写；图纸只有校验器能写；状态只从事件派生。
- **worker 只申请不自裁**：缺口只 `propose/fix-only/continue`，不改图纸不建议停不停。
- **异步结果不进同步判据**：收口只看轮内可确证事实，评审结论进下一个 tick。
- **需求不留白**：注册前过 `codist.sources`；锚点未判定/指向不存在的 REQ/没有回指 → 拒绝。
- **施工轮期间督导不写 Git、不改 `src/`**；轮外提交要小批次、只暂存本任务文件。
- **PRD/需求授权归操作员**；督导代签只认操作员当班授权，且不跨 revision 复用。
- **禁宿主 Goal**：长程只由 `codist.supervisor` 持有；派工后结束回合等唤醒。
- 结论先行；阻塞要说清「哪个对象的哪条规则」+ 可执行下一步。

## 4. 我踩过的坑（按你会遇到的顺序）

1. **PRD 改一处会级联**：`prd confirm --resign` + `prd register` → ARCH 升版跟 pin（还要 `grant.recorded` + 棘轮快照 + marker）→ plan 升版跟 pin → `impact_cone record --pair` → 三份新占位 → `plan --write`。漏一环就红。
2. **时间不许倒填**：`confirmation.at` 必须早于 `prd.registered.at`；图纸 `干跑 at < confirmation < 注册`；旧事件不改。前任第一版写过 22:30 而注册在 22:17，被评审抓住。
3. **图纸哈希口径**：`drawing_schema.drawing_hash(block)`（**不含 confirmation**）；干跑 `drawing_hash` 必须与它逐字相同。换了内容就不能沿用旧干跑收据。
4. **未注册的图不能升 revision**：首次注册必须 rev1，`E_REVISION_NOT_MONOTONIC`；直接改 rev1 内容，别写 rev2。
5. **同图一个模块只能一个属主**：`depends_on` 不转移写权，`handover` 只跨图。写权冲突必须督导裁决（把共享模块收敛给一个任务，其它任务只读消费并断言）。
6. **`forbidden` 别用宽 glob**：`src/codist/supervisor*.py` 会误伤 `supervisor_judge.py`；逐个点名。
7. **评审记录形状**：`codist/review@2`；`mode` 只能 `baseline|delta`；`stage` 是中文枚举；`coverage.req_refs/ac_refs` 必须列全；**P2 findings 必须带 `owner`+`due`**，否则注册门报 `E_FIELD_MISSING /findings`。
8. **增量评审不能当全版收据**：首图放行记录必须 coverage 全量（现在 202/228）并绑正文字节。
9. **`E_AC_UNREACHABLE` 是 warning 不是证据**：`tests/test_m10_*` 未实现时不要声称验收通过。
10. **ARCH 注册前必须 `grant.recorded`**：`reason` 逐字等于 `arch_ratchet._reason(marker, parent_sha, changes)`；marker 指新快照。
11. **占位用 `review_placeholder.make_placeholder`**，别手写 JSON；新版本新占位，旧占位保留。
12. **`impact_cone` 是模块**：`py -m codist.impact_cone check --pair PRD-0001.rev51__ARCH-0001.rev52`；`codist impact` 是另一回事。
13. **图纸注册后**：`review_debt check` 要求该图在 `reviews/REVIEW-DEBT.json` 有条目；`plan --check` 会 stale → `plan --write`。
14. **codex 的 `console.log` 在结束前是 0 字节**，正常；不要以为卡死。
15. **astra 评审 10–40 分钟**：后台起，结束回合等通知，别死等。
16. **重测试别整包跑**：`tests.test_supervisor_*` 会跑十几分钟；先跑 `test_next/test_review_lenses/test_p2_debt_gate/test_review_debt_dispute_atomic` 子集。
17. **worker 的「blocked」要当真**：两个 codex worker 都因为真门禁停过（模块写权冲突、未注册图升版），都停下来留了 `repair-blocked.md`。别让它绕门；先裁决，再重派。
18. **scope 纪律**：首图只 4 条 REQ；前三轮评审反复咬「顺手验收 scope 外 REQ」。
19. **`REQ-187` 切点归 M10B**（实现任务落地并注册后才生效），`REQ-202`（跨派发取前报）也在 M10B；M10A 不要声称它们已实现。
20. **宿主会话禁止开 Goal**；worker 写完 `report.md` 立即回 idle。

## 5. 你现在要做的：写复述，不开工

读这些文件（只读）：
`AGENTS.md`、`docs/DISPATCH-TEMPLATE.md`、`dispatch/DRW-0048/pre-construction-check.md`、`drawings/DRW-0048.md`（机器块）、`dispatch/M10/PRD51/report.md`、`docs/M10-BACKLOG.md`。

然后写 `dispatch/M10/successor-ack.md`，严格用这个结构：

```
# 接班理解（<你的会话 id 或时间>）

## 1 现状
（版本与事件号、账本 head、HEAD commit、首图 scope 与四个任务、两笔 P2 债）

## 2 下一步
（命令级：激活两条事件、queue add、写 T01 prompt、起 supervisor_watch、验收口径）

## 3 我会遵守的硬约束
（至少 6 条，写你自己的话）

## 4 易踩坑
（至少 10 条，按你会遇到的顺序；说明每条触发什么错误码/现象）

## 5 不确定或需要确认的点
（没有就写「无」）
```

写完**停住**，等前任督导确认。不要写账本、不要改图纸、不要 Git、不要开工。
