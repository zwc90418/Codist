# 督导交接书 r3（M10A 已收口 → 下一任：M10B 收口）

> 写给**接手督导**（新的 DSH 会话）。前两任的交接在 `HANDOFF-SUPERVISOR.md`（r1）与 `HANDOFF-SUPERVISOR-r2.md`（r2）；
> 本文件只写"r3 交班时的事实"，不复述旧内容。
> 时间：2026-12-02T09:35+08:00（美东 2026-12-01T20:35-05:00）。

## 0. 一句话现状

**M10A 已收口**：`milestone.closed M10A` 在账本 seq **1610**，`closure confirm` 输出「缺口 0」，
12 REQ / 12 AC、三栏 verified 199 / 性质豁免 0 / R1 限期例外 1，图级收口 accepted_task 4。

## 1. 交接物（都可复核，别凭本文件相信）

| 对象 | 状态 |
|---|---|
| 账本 | `ledger/current.jsonl` head **1610**，`ledger verify --full` 通过 |
| 里程碑 | M1–M9 已收口；**M10A 已收口**（seq 1610）；M10B/M10C 未开始收口 |
| ARCH | rev **66**（`gate_adjudication` 已转正 existing） |
| 里程碑计划 | rev **38**（ARCH pin 66，PRD pin 52，209 条 REQ 全覆盖 15 个里程碑） |
| M10A 图纸 | DRW-0048 rev12 / DRW-0049 rev20 / DRW-0054 rev1 / **DRW-0057 rev12**，四张都已 `drawing.closed` |
| DRW-0057 任务 | 受理：T01–T05、T08、**T13**（AC-211）、**T14**（AC-214）、**T18**（收口证据链）、**T19**（staged 空 run/）、T04（AC-224）；**未终态**：T06、T07、T09、T10、T11、T12 |
| 教学 | `docs/teaching/M10A.json` 的 `rerun` 指向 **RUN13**（真实冷启动：6 关，1 次 wall hit = `closure_debt` exit 2），教学债 `closed` |
| 发布卫生 | `LICENSE`(MIT)、`CHANGELOG`(0.1.0)、README 快速上手、`docs/PROGRESS.md`、仓根 590 项临时残留已移入 `run/legacy-root-tmp/` |
| Git | **自 `e734a301` 之后没有新提交**，工作树是脏的（M10A 全部改动都在工作树里）。是否分批提交由你决定；施工轮运行期间不得写 Git |

## 2. 必须如实延续的两个"没做完"

1. **T06/T07/T09–T12 未终态**：它们是 AC-211/AC-214 的返工链，交付分别由 T13 / T14 整体承接。
   **不要用 `task.skipped{kind:superseded}` 去销**——见坑 #1。
2. **`closure_debt --milestone M10A` 仍 exit 2（7 笔 blocked）**：4 笔急债（AC-40/43/46/47）+ 3 条评审债行。
   根因是账本**没有"单笔急债授权"事件契约**（`closure_debt._authorization` fail-closed）。
   这是 M10B 的第一条契约，不是 M10A 能绕的；四笔急债即使修好 PRD 也不会自动转 `cleared`。

## 3. 授权与边界（操作员已书面交接，同等适用于你）

- 原话：「所有授权沿用上一次给你的授权」「我对你的所有授权对新督导同样授权」「下一任督导的目标是M10B收口」。
- 可代决范围：除**四禁区**外的全部事务；文档可代签；棘轮审批可代签；无人值守阶段可代决。
- **四禁区（不可代决，必须先上呈）**：
  1. 超出已讨论范围的 PRD 共签；
  2. 删除/翻转 ADR、层级、层间边、技术选型；
  3. 收窄验收范围、豁免 P2、改 REQ-39 上限；
  4. 第二次 `argue` → `BLOCK_VERDICT_CONFLICT`。
- 停止条件（操作员明确要求）：「不得在没有碰到四禁区问题，或者复杂问题还没有派独立调查 worker 就停下来」。
  同一任务修 ≥2 次仍不收敛、且不是代码质量问题 → **必须**派 `codex exec -m gpt-6.2-astra -c model_reasoning_effort="high" -s read-only` 独立调查。

## 4. 通道事实（2026-12-02 实测，别再试错）

| 用途 | 形态 |
|---|---|
| 施工 worker | `Get-Content -Raw -Encoding UTF8 <prompt.md> \| & agy --output-format stream-json --model gemini-4-neon-high --mode accept-edits --dangerously-skip-permissions --add-dir F:\codist --print-timeout 7200s *> <console.log>` |
| **agy 不再接受 `--effort`** | 该模型自带 high；加 `--effort` 直接报 `--effort is not supported for model "gemini-4-neon-high"` |
| 评审 | `py -X utf8 scripts/review.py --prompt-file <f> --out <f> --model gpt-6.2-astra --effort high --retries 1 --timeout 2400` |
| 独立调查 | `Get-Content -Raw -Encoding UTF8 <prompt> \| cmd /c codex exec --skip-git-repo-check -m gpt-6.2-astra -c 'model_reasoning_effort="high"' -s read-only -C F:\codist -o <out.md> *> <log>` |
| 后台作业 | 一律 `run_in_background`，起完**立刻结束回合**等通知；禁止回合内 `job_output(wait=true)` 硬等 |
| 会话创建 | `py -X utf8 scripts/dispatch_session.py new --title <T> --prompt-file <P> --workspace-path .`（`DSH_WEB_URL`/`DSH_HOME` 已在环境里） |

## 5. 踩坑清单（r3 这一班新增/亲历，按对象分组）

### 账本
1. **`task.skipped{kind:superseded}` 会炸图纸**：DRW-0057 的每个后继任务都在 `depends_on` 里写前驱，superseded 会被 `resolve_dependency` 改指成使用者自己 → `E_DEPEND_SKIPPED` 自环；删边又违反 `E_STEP_USES_LATER_ENTRYPOINT`。**返工链就让前驱保持未终态**。
2. 撤销自己刚写错的管理事件：只能「备份 → 截断 `current.jsonl` → 手写 `HEAD.json`（last_seq/last_hash）→ `ledger verify --full` 复核」，并在 `status.md` 留痕。别假装追加能抵消。
3. `--at` 必须带时区偏移；`activate` 只容忍 5s 未来偏差。

### 图纸与 amend
4. 候选稿先 `py -X utf8 -m codist.drawing check <candidate> --root . --stage list`，红一条改一条；`amend` 只注册**最新**候选，`--of` 必须是 prev rev。
5. **deliverable id 空间只有 D-01…D-99，r3 已用满**；跨任务复用 id 是允许的（本班 T19 复用 D-32/D-33），但每个任务至少 1 条交付物且要回指 `req_refs`。
6. `authority_of` 对 build/fix/repair **和 fix-only** 都是必填；它必须有 wiring 触达（`E_ORPHAN_AUTHORITY`），且一项能力只能有一个属主（`E_AUTHORITY_DUPLICATE`）。
7. EP 的 `e2e` 要么与 `invoke` 同签名，要么写 `e2e.covers`——`command_key` 的"模块"是工具名（`unittest`），`covers` 要写 `unittest`，不是测试模块名。
8. 新增 EP 时**别复用已有步骤正在用的命令签名**：否则那个更早的任务会报 `E_STEP_USES_LATER_ENTRYPOINT`（本班用 class 级命令给 T19 的 EP-16 避开）。
9. 已关图的图纸要改：`drawing reopen --approved-by operator --capability-ref <授权> --scope <TASK>`，再 amend 升版、搬正本、补 `task.activated` + `drawing.activated`。
10. `amend` 只注册不搬文件：记得 `Copy-Item candidate → drawings/<DRW>.md`，再跑一次 `drawing check`。
11. `review_placeholder` 必须用 `make_placeholder` 生成；手写的 `prompt` 会报 `E_PLACEHOLDER_SHAPE`。

### 收口与隔离门
12. `closure check/confirm` 会把工作树复制成 **staged 副本**，`run/` 与 `.git` 都被排除（`waiver_snapshot.EXCLUDED_TOP`/`EXCLUDED_DIRS`）：
    - staged 要**补空 `run/`**（T19），否则 `test_root_clean` 必红；
    - staged 要**建只读 Git 视图**（T18，alternates 借用对象库、剥离全部 `GIT_*` 继承），否则冻结锚读不到；
    - **不许**把 `.git` 复制进快照或计入输入身份。
13. 隔离门只对 `close_evidence + unittest` 放行（路线 A）；普通 `_run_command`、`drawing check --stage full`、waiver 路径仍走隔离。**别整体关隔离门**。
14. `E_TEST_ISOLATION` 在 `evidence_waiver.NON_WAIVABLE_CODES` 里，**不可豁免**；41 条这类缺口只能靠接线修复。
15. `closure check/confirm` 一次约 **20 分钟**，跑起来期间**任何写盘都会让输入快照漂移**（`E_HEAD_MISMATCH`）——后台跑，别动树。
16. 时区：显式 `--now 2026-11-22T12:00:00+08:00` 在 `-05:00` 主机上曾被折算成前一天（T18 修）；日期判据一定带偏移并显式验证。
17. 教学 `rerun` 必须是真跑：`dispatch/RUN*/run.json`（`codist/run-baseline@2`，17 个键一个不多一个不少）+ 至少两份证据 + **恰好一份** `gates.log`，行格式 `<RUN_ID> | <cmd> | exit=N`；`wall_hits` 必须等于非零调用数。宁可删掉整个 `rerun` 块，也别写半截。

### 测试与工具
18. `evidence.waived` 需要：独立性质评审 + 操作员授权 + 宿主在同树复跑 + 哈希绑定；`finding.adjudicated@2` 只对**门禁误报**，六键 `schema/source/code/ruling/reason/artifact{kind,id,rev,hash}`，禁 `fid`/`verdict`。
19. `closure_debt` 的四笔急债要靠「单笔授权事件」——M10B 第一件契约；六类非 PRD 债表的逐笔现场检查也还没做。
20. PowerShell：**没有 heredoc**、反引号是转义符、`py -c` 里写带引号的中文极易炸 → 一律写 `run/m11/*.py` 脚本再 `py -X utf8` 跑。
21. **绝不用 `Get-Content -Raw | Set-Content` 处理中文文件**（会变乱码，本班被坑过两次）。
22. 始终 `$env:PYTHONPATH='F:\codist\src'`；仓根有个未跟踪的 `codist/` 目录会遮蔽 `src/codist`。
23. `pwsh` 每次调用都是新进程；环境变量要在同一条命令里设。

## 6. M10B 的第一批动作（建议顺序，不是硬性）

1. 读 plan rev38 的 M10B `to_state`（门禁说真话：受理钉 basis、收口两栏、红绿配对、负例阻断、证据豁免、文档评审桥、裁决扩展、跨派发 delta 前报、REQ-207～209 文档类评审执行面）。
2. **先补"单笔急债授权"契约**（REQ-197）：让 `closure_debt._authorization` 能核一笔真实授权事件，四笔急债才有机会转 `cleared`；同时给六类非 PRD 债表配逐笔只读检查。
3. 再落 REQ-187 的 M10B 实现（文档评审执行面，`DRW-0056` 的起草在本班之前已开过头，去 `dispatch/M10/` 找）。
4. 收口前记得：每个 M10B 里程碑都要自己的 teaching 增量 + 真实 RUN 记录；`plan` 的 ARCH pin 跟着 ARCH 升版重钉。
5. 建议把 M10A 的成果分批提交（本班没提交），但**不要在施工轮运行期间写 Git**。

## 7. 三条硬纪律（本班踩出来的）

1. **不采信任何自证**：worker 回执只是主张；C-id 命令、行数表、写集 mtime，全部自己复跑。
2. **先绑定再执行**：对账/验真一律"从冻结事实推出要查什么"，不许从提交者给的 JSON 里取可执行命令或期望值。
3. **不停**：没碰四禁区、没派过独立调查，就不许把回合停在"等"；停在等 = 违约（等待只能是结束回合等通知）。
