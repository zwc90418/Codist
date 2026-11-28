# 交接书：M9 收口班

> 交接时刻：2026-11-28 22:20（Asia/Shanghai）｜上一班：把 M9 施工图全部收口的那一班
> 读这份文件的人：接手 M9 收口与 27 条 P2 修复的新督导会话。

## 0. 一句话现状

M9 的**施工**已经全部完成：`DRW-0029` 于账本 seq 1094 关闭（T01–T05 五任务全验收），仓库里 41 张图全部收口。
`codist.closure check --milestone M9` 现在**只剩 27 条 P2 债**挡着；操作员已裁定：**27 条全部修复，不许豁免**。
你的活就是把这 27 条修干净，然后做 ARCH 转正、教学材料、里程碑收口。

## 1. 交接时的硬事实

| 项 | 值 |
|---|---|
| 账本 head | **seq 1094**（`drawing.closed DRW-0029 rev1`） |
| Git head | **`7e62a8ae`**（DRW-0029/T05 验收） |
| PRD | `PRD-0001` rev43，hash `72944783618d535635e1f70ce3176d233016b135c2768650fa006bee66271181` |
| ARCH | `ARCH-0001` rev47，hash `68f57278cd69a580ef2f7a9e4f8d4ee08c92566a74f4848c07a6b7f2cc5dbd34` |
| 施工 worker | **首选 codex `gpt-6.2-sol`（priority 1）**，次选 agy `gemini-4-neon-high`（priority 2） |
| 评审 | 不变：codex `gpt-6.2-astra` 主、agy `gemini-4-carbon` 备（`effort=high`） |
| 配置摘要 | `config_digest = c89b905c7789bdea1c253b370568243b2191de2fed828aea14e9b960306b1b74`（`supervisor check-config` → `ok: true`） |
| 督导进程 | **当前没在跑**（上一班交接时已停） |

## 2. 你要做的事（按顺序）

1. **27 条 P2 全修** —— 建议分三张单任务 `fix-only` 修复图，见 §3。
2. **ARCH rev48**：把 7 个 `planned` 模块转 `existing`：`supervisor_brief`、`supervisor_lease`、`supervisor_handover`、`supervisor_adhoc`、`supervisor_judge`、`supervisor_authority`、`supervisor_converge`；同步 ratchet 基线重冻。ARCH 变更走 `codist.arch` 的 CLI，不自写 JSON。
3. **`docs/teaching/M9.json`**：照 `M8.json` 的形状补 M9 那份（现在只有 M7/M7B/M8）。
4. **`docs/plan.milestones.json`** 的 arch pin 还停在 **rev34**，升到收口时的 ARCH 版本。
5. `codist.closure check --milestone M9` 清零后执行里程碑收口。
6. 收口后更新 `docs/HANDOFF_TWO_MACHINES.md` 的状态段。

## 3. 27 条 P2 的分组建议

| 建议图 | 覆盖的派工与发现 | 条数 | 主要文件 |
|---|---|---|---|
| `DRW-0042` | `D-dda81180` F-01/F-02；`D-061b9533` F-09/F-10/F-11/F-12 | **6** | `supervisor_converge.py`、`supervisor_authority.py`、`supervisor.py`、两个对应测试 |
| `DRW-0043` | `D-24d8b225` F-05/F-06；`D-ceeceaf8` F-32-01/02/03；`D-c8f3d106` F-01；`D-5c37a92c` F-01/F-02；`D-71858d1e` F-01/F-02；`D-2a25889b` F-06 | **11** | `review.py`、`review_debt.py`、`review_report.py`、`ledger_view.py`、`supervisor_authority.py`（`input_hash` 绑定）等 |
| `DRW-0044` | `D-7cd482aa` F-01；`D-9b4d1b34` F-01；`D-21dc6411` F-01；`D-96e8c1ea` F-02/F-03/F-09；`D-33595e51` F-11/F-12；`D-136de556` F-10/F-11 | **10** | `supervisor_queue.py`、`supervisor_lease.py`、`supervisor_adhoc.py`、`supervisor_wake.py`（**只读**，别声明它）、`next_model.py` 等 |

取清单的权威来源：`reviews/P2-DEBT.json` 里 `status=open` 的 27 条（`run/investigations/p2_debt_dump.py` 可以直接打印）。

**每张图登记要点**：单任务、`kind: fix-only`、`traces.req_refs/ac_refs` 用该发现原本的 REQ/AC、写集只放该组要动的文件、红证门必须在首次改实现之前采集。

## 4. 每个施工轮的标准动作

- **起督导**（唯一入口，必须挂后台任务）：`py -X utf8 scripts\supervisor_watch.py --timeout-s 7200`，起完**立刻结束回合**。
- **收唤醒**：先核对 `run/supervisor/wake_packet.json` 的 sha256；对不上或没有包，**什么都别做**。
- **归档唤醒包**：把 `wake_packet/heartbeat/budget/stall.json` 拷到 `dispatch/M9/supervisor-runtime-archive/<时间戳>-<说明>/` 并写 `meta.json`，然后删掉 `wake_packet.json`。
- **恢复派工**：删 `~/.codist/runtime/codist-64bc8b2594fe6949/lease.json` → `py -X utf8 dispatch/M9/ledger_task_event.py --type task.activated --drawing-id <DRW> --task-id <T> --revision <rev> --reason … --capability-ref … --at <当前带时区时刻> --write` → 再 `--type drawing.activated --drawing-id <DRW> --revision <rev> … --write` → 起看门狗。
- **队列操作**（`queue add --repair` / `queue list`）要租约环境：`py -X utf8 run/investigations/op_cli.py queue add DRW-0042 --repair --json`。
- **guidance**：写 md → `py -X utf8 run/investigations/write_guidance_drw.py <md> <DRW> <TASK> <now-ISO>`；验证器会拒：正文里独立的 `/` 词、驱动盘冒号、受保护路径（要放 `## 只读引用`，且该节必须是最后一节、每行一条 `- path`）、以及 `scope|steps|expected|deliverables` 这类元词。
- **验收后关图**：`py -X utf8 -m codist.drawing close drawings\DRW-00XX.md --reason … --capability-ref "operator@2026-11-28:unattended-M9#…" --scope T01`。
- **提交**：只提交已验收的文件，轮次之间提交；未验收的代码保持未提交，否则下一轮评审 diff 变空。

## 5. 我踩过的坑（按痛感排序，全部实测）

1. **假 `stage=close`**：任务验收后督导会发一张 `stage=close` + 硬编码 `missing_projection: REQ-169` 的包，**既不写 `drawing.closed` 也不弹队列**。已复现 3 次（DRW-0030/T04、DRW-0041/T01、DRW-0029/T05）。看到 `stage=close` 先去账本确认最后一条是不是 `task.accepted`，然后**手动 `drawing close`**。
2. **软预算到点会杀进程**：`task_budget_s`（现 4800s）超时后，督导**先推唤醒包再 `request_stop()`** —— 你读到包时进程已经没了，`intervene --action extend` 永远够不着。后果是 worker 被孤儿化、没有 `dispatch.ended`。恢复=归档包 + 重新激活 + 重派。
3. **看门狗超时会掐死督导**：`--timeout-s 4800` 曾在派工 60 秒后杀掉进程，我一度误判成"任务失败"。**统一 7200**；判断"进程被杀"看 `run/supervisor/last-run.out` 里的 `stopped_by: signal`，别和任务失败混为一谈。
4. **`review run` 必须带 `--at <带时区当前时刻>`**：不写会落成 `"at": "unspecified"`，`review check` 容忍但 `check_release_basis` 拒绝，督导验收报 `E_FIELD_OUT_OF_RANGE: /at`。症状是「评审全绿、验收过不去」。
5. **400 行上限会逼出坏代码**：worker 为压行数写出过 `SyntaxError`（walrus 进 comprehension 的 iterable）和 `UnboundLocalError`（`pay :=` 只在三元真分支赋值）。督导**导入即崩**，表现是「每 tick 一崩、重启也崩」。重启前先探活：`py -X utf8 -c "import codist.supervisor"`。
6. **`kind=repair` 的任务会被督导停顿等人工指引**（`supervisor_wake` 的 repair 门），入队施工要用 `fix-only`（DRW-0041 rev2 就是这么改的）。
7. **已受理的图无法升版**：新 revision 必须钉最新 PRD，而 `task.traces` 是冻结字段、老 pin 还钉着旧 PRD，两门互斥（`E_REVISION_DROPS_ACCEPTED` + `E_PRD_HASH_MISMATCH`），`--ack-drop-accepted` 也绕不过。要改已交付模块就**另开单任务图**（DRW-0041 先例），别硬 amend。
8. **只有顶层 `prd` / `architecture.arch` 能改 pin**；`tasks[].traces` 一个字都不能动（冻结字段：`traces`、`expected`、`done_when.evidence`）。
9. **`dispatch/<DRW>/dry-run.md` 是首次注册的硬门**（`E_DRY_RUN_MISSING`）：前两行写 `drawing_hash: …` / `at: …`，后面逐条写干跑发现与处置。
10. **红证行六列契约**：门号 + 恰好一个 `run/*.out` 单元格 + 一个整数退出码 + 一个 64 位十六进制；文件在 `dispatch/<DRW>/<TASK>/run/<name>.out`，mtime 必须早于实现文件，sha256 要与收据一致。
11. **agy 4 倍扣费 bug**（1.5.17/1.5.18 的 `--agent`）：我们从不传 `--agent`，日志里是 `Starting new conversation (agent=false)`。**任何插件/命令行都不要加 `--agent`**，否则额度按 4 倍烧。
12. **不要在回合里等唤醒**：`job_output(wait=true)` / `Start-Sleep` 轮询会让回合不结束，而唤醒是外部投递 —— 实测白等半小时。看门狗只能挂后台任务，起完立刻结束回合。
13. **别把自己的判断当最终裁决**：我曾把 worker 的两条发现判成"评审误报"，结果它是真 bug。评审说真就当真，除非你能用账本或测试反驳。
14. **施工轮里不写 Git**：提交只在轮次之间，且只提交已验收文件；不要为了 `git status` 干净去提交 `dispatch/**`、`run/**` 里的派工产物。
15. **agy 启动偶发 EOF 是通道瞬断**（`Eligibility check failed … EOF`），不是通道坏了：有界重试 2–3 次、间隔 20–30 秒，别降级、别换通道。
16. **改 `agents.json` 会改 `config_digest`**：改完必须 `py -X utf8 -m codist.supervisor check-config` 看到 `ok: true` 再起督导。
17. **P2 项只有三种解法**：修好（`closed`）、operator 豁免入账（`status=waived` + `waiver{authorization,expires_at}`）、或裁决（`finding.adjudicated`）。操作员这次明确要求**全修**，不要走豁免。
18. **`closure check` 的两道机械门我已经修好**：幽灵 `DRW-0030 rev3` 债务行已改指真实制品（`DRW-0041 rev1`），并补登了 `DRW-0041 rev2`（`reviews/REVIEW-DEBT.json` 67→68 条，`tests/support.py` 的 `EXPECTED_DEBT_TOTAL` 同步改 68）。别再改回去。
19. **评审模型名必须写全 `gpt-6.2-astra`**；`gpt-6-astra` 是旧模板笔误，会静默落到旧模型。
20. **别让评审者跑测试套件**（会挂死），它只读代码 + 读证据文件。
21. **交督导验收前**先跑 `py -X utf8 -m codist.review check …` 确认 `records=ok`。
22. **交接班别改别人正在跑的东西**：确认没有在途派工（`dispatch.ended` 才落）再动配置和队列。

## 6. 禁止事项

- 不启用宿主 Goal / 自循环；不手改账本、图纸、评审记录、注册表（除规则允许的 `drawing close` / 登记新图）。
- 不 `git reset / checkout / clean` 覆盖他人改动；不碰 `prd/**`；`arch/**` 只经 arch CLI 改。
- 不把 `src/codist/supervisor_wake.py` 写进任何图的写集（它是保护路径）。
- **不豁免 P2**（操作员已裁定全修）。

## 7. 交接边界（上一班做完 / 没做）

**做完的**：DRW-0029 五任务验收 + 关闭；DRW-0041 修复图验收 + 关闭；两次债务清单机械修复；worker 优先级改 codex 优先；Git `7e62a8ae`。
**没做的**：27 条 P2 一条没动；ARCH 转正、`docs/teaching/M9.json`、`plan.milestones.json` pin、里程碑收口全部留给你。
