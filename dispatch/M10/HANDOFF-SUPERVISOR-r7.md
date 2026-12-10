# Codist 督导交接 r7 — DRW-0064/T01 写入口收敛与 Batch 3c

交接时间：2026-12-11T00:28:56+08:00  
前任会话：`session-93c30e3e-1e71-44d3-a674-5705d2576fc3`  
新任会话：`session-37037605-d0de-4663-ab7c-752631fe9954`  
新任模型：DSH `standard`，`provider=step`，`model=step-5`，`reasoningEffort=xhigh`  
Workspace：`codist` / `9db2834c-84db-43b5-a9a5-4b52b4b3c4cf`

> **本班唯一任务**：完整阅读本交接与指定权威文件，核对现状，向操作员复述理解、权限、停点和下一步，并询问方向是否正确。**本班不裁决 wake、不派工、不受理、不合并 PR、不改生产代码/测试、不写 Git、不启动 T02。** 等操作员确认后再推进。

---

## 1. 角色、权限与授权承继

### 1.1 角色

- 你是 Codist 的本地 DSH 根督导，不是 worker、reviewer 或子代理。
- 开工先读 `AGENTS.md`、`docs/roles/SUPERVISOR.md`，再跑督导 preflight；需要判阶段时跑 `codist.next`，但 `next` 的建议不等于越过当前停点的授权。
- 保持工作偏好：中文、结论先行、手机可读；时间统一写 `+08:00`；危险文件操作前核对绝对路径；不伪造命令、证据或历史事实。

### 1.2 当前授权

- 操作员已授予无人值守权限，非四禁区问题尽量代决、优先自愈；授权随督导职责转授，范围不变。
- 当前工程豁免：允许直接工程修复；嵌套 `codist.supervisor` 保持暂停；小模块、单文件 ≤ 基线 +50%、直接相关文件可放行。新增文件/写集由督导核 scope、架构归属、棘轮、权限和行为门后自主放行。
- 一次性超级授权只覆盖**不影响实际效果**的历史证据缺失与工程严谨性缺口。凡涉及行为、判据、证据强度、安全、并发、时间、权限、隐藏事实放行或验收结论的缺口，不得据此绕过。
- C-01 历史红证按 `operator-waived` 处理，但机器事实仍保留 `missing/open`；不得伪造、倒填、改名或把当前绿输出冒充历史红证。
- 本交接**不授权 T02**，不授权正式 `task.accepted` 或里程碑收口。

### 1.3 四禁区（不转授、不扩张）

1. 无操作员授权串的 PRD 代签；实质性需求调整始终归操作员。
2. 删除或推翻 ADR、删层或既有层间边、增删 technology。
3. 收窄范围、豁免 P2、调整 REQ-39 预算上限。
4. 第二次 `argue`：挂 `BLOCK_VERDICT_CONFLICT`，交操作员。

证据豁免、正式 `operator.override` / `grant.recorded` 不得凭本交接自动追加；每项仍需操作员逐项确认或已有明确授权覆盖。

### 1.4 硬纪律

- 不手改、不截断 `ledger/*.jsonl`；不手改 `REGISTRY.json`、图纸机器块、正式评审报告、`docs/PROGRESS.md`。
- 不修改不可变 `prd/arch/drawings/*.rev*` 历史快照。
- 不削弱断言、不跳过测试、不写 expectedFailure、不 monkey-patch 校验器求绿。
- 不用宿主 Goal、Stop-Hook 或自循环；长程目标只归 `codist.supervisor`。
- 不在回合内 `job_output(wait=true)`、`Start-Sleep` 轮询或阻塞等文件；需要等待时用受管后台任务并结束回合。
- 施工轮运行期间不写 Git；Git 只由督导在验收/PR 节点精确暂存，禁止 `git add -A`。
- `run/` 是运行时状态，不得提交；不得为了干净工作区 reset/checkout/clean/stash 他人改动。
- 一个事实一个权威；worker 只申请不自裁；异步结果不进同步判据。
- 两轮修复不收敛立即停止原样补丁，转只读独立调查；调查结论是建议，不是命令。

---

## 2. 当前权威状态（接班后必须用命令复核）

### 2.1 项目阶段

- 活动图纸：**DRW-0064 rev3**。
- 活动任务：**DRW-0064/T01「锁内单调有效时间与单一可见账本」**。
- T01 **尚未** `task.completed` / `task.accepted`；没有正式收口事件。
- `codist.next` 当前仍建议“派工 DRW-0064/T01”，阻塞原因是尚未受理；**不得据此直接派工或跳裁决**。
- T02 未启动、未授权。

### 2.2 仓库与 PR

- 当前分支：`batch3-evidence-waiver`。
- 当前分支 HEAD：以 `git rev-parse HEAD` 为准；交接初稿时为 `3d0e51a6`，后续文档修订可能继续推进。会话启动后前任新增的通道/交接文档提交属预期，不是越权。
- Batch 3c 代码提交：`4af15fa370636ce4f07d8e19111c2598153305ea`。
- 本仓为 `src/` 布局：PowerShell 先设 `$env:PYTHONPATH='src;.'`、`$env:PYTHONDONTWRITEBYTECODE='1'`，再运行 `py -X utf8 -B -m codist...`；裸 `py -m codist...` 会 `ModuleNotFoundError`。
- `origin/main`：`2e91bc003b87fdd70a31f2e6ed95fa37782d38a8`。
- PR #6 已合并：merge commit `652c966685c8272f1353aad138c8f4862098ed50`。
- PR #7、PR #8 已合并；Batch 3a/3b 已进入 `origin/main`。
- Batch 3c 分支已推送，**PR #9 尚未创建**；当前无 open PR。
- PR #9 正文已备：`run/drive-upload/pr9-body.md`（ignored，本地文件）。
- 创建链接：<https://github.com/zwc90418/Codist/pull/new/batch3-evidence-waiver>。

### 2.3 账本与运行态

- 账本：`last_seq=2196`，`last_hash=2df5e3925bcbee96421c3e55a853917b4938bcac6de69fcce484ff2b879899fa`。
- `doctor --preflight supervisor`：通过；wake packet 缺席；图纸 pin 与 rev3 一致。
- 历史时间倒序：56 条，属已登记历史事实；不得“修历史”。
- 无遗留 wake packet、无 Python supervisor 进程、无在途后台 job。
- 工作树仅有既有 `run/` 督导运行时改动，未暂存；不得提交。

### 2.4 当前验证快照

Batch 3c 最终验证：

- 定向套件：**162/162 OK**。
- 正式 20 套件：**328/328 OK**。
- 独立复审：**PASS，P0=0 / P1=0 / P2=0**；最终 delta 复核 P0=0/P1=0。
- `arch_ratchet check`、`rules check`、`ledger verify --full`、`git diff --check`：通过。
- `arch check`：保持既有 23 项 unmapped/layer 例外，无新增。
- `tests.test_registration_write_tx`：仅既有 `test_5` / `test_6` 基线失败。

---

## 3. 90 轮工作全史（按阶段）

> 完整逐轮事实在 `dispatch/M10/status.md`、`dispatch/M10/defect-log.md`、`dispatch/M10/operator-authorizations.md`。本节给下一任完整地图，不要求凭记忆复述全部 90 轮。

### 3.1 M10A / M10B / M10C 前期

- 完成 M10A 授权、棘轮、关图/重开、证据豁免、评审通道、督导恢复与预算等基础施工。
- 处理大量工具缺陷：影响面 pin、Windows ACL、派工死锁、宿主评审生命周期、恢复投影、时间因果集合、通道适配等；逐项记入 defect-log。
- DRW-0065 完成 V3 合法化、PRD rev54 / ARCH rev76 / plan rev43 / 首钉评审与注册，PR #3 已合并。
- 形成当前执行基线：`docs/REMEDIATION-EXECUTION-V3.md`、`docs/REMEDIATION-PLAN-V2.md`、`docs/codist_optimal_remediation_plan.md`。

### 3.2 DRW-0064/T01 初轮与多轮有界修复

- T01 目标是锁内单调有效时间、单一可见账本、隐藏/延期事实不得放行。
- 早期形成 24 路径 WIP；多轮正式 HostReview 反复发现新入口/可见性缺口。
- 2026-12-09 直接接任后，按操作员逐轮授权执行四轮有界修复；每轮均先补反例、再修生产代码、再官方复核。
- 关键共同根因：入口虽持锁或调用时间地基，后续判据仍取得另一份事件集合；手工拼接可见前缀与手列测试矩阵无法覆盖所有公开包装器和恢复入口。
- 多轮调查分别由 agy Neon、Codex astra 完成；确认隐藏 accepted、物理全链、空 `at`、锁外判门、回收竞态、grant 重入等真实缺陷。

### 3.3 全写入口根治方案

- 操作员 2026-12-10 批准“全部写入口统一收敛”根治方向。
- 三方会审：agy Carbon 调查 → 督导修订 → Codex astra 独立审查 → 汇合为 `dispatch/M10/root-convergence-final-plan.md`。
- 核心不变量：持久化投影 `T = F(L[:P])`；无可变孤儿状态；调用方本地 `target_rev` 不进入持久身份。
- 中央写事务：`ledger_write_tx.WriteTxSession`、`WritePlan`、`WriteView`、`SuffixPolicy`、物理头 CAS、唯一权威锁内时钟读取。
- 发布状态：`prepared → atomic target replacement → committed`，支持幂等崩溃恢复。
- 采用显式入口策略、不可变可见视图、可恢复副作用意图、真实启动门与分批 Strangler 迁移。

### 3.4 Batch 0–2 与 PR #6

- Batch 0：官方评审提示词链接化，>64 KiB baseline diff 改为仓库相对 path/SHA-256/bytes 链接；评审标准、完整上下文与报告绑定不变。精确提交 `5ff0f4dc`。
- Batch 1：中央写事务、纯域时间视图、账本存储、grant 服务；修复隐藏行篡改、隐藏同键冲突短路、显式历史 `at` 读全局墙钟等 R1–R3。
- Batch 2：四类投影、milestones 不可变快照、发布记录、注册/重建崩溃恢复、隐藏 API、两阶段锁边界、semantic_match 与 PRD 重签路径。
- Batch 2 经 R-01–R-37 多轮修复与独立复审，最终 PR #6 合并，R-33/R-26 关闭。
- 全量 unittest 存在大量既有红测；验收采用专项全绿 + C-02–C-08 + 失败集合差分无新增，不冒充全仓全绿。

### 3.5 Batch 3a/3b/3c

- Batch 3a：grant 记录/撤销接入中央写事务，PR #7 合并。
- Batch 3b：drawing activation 接入中央写事务，PR #8 合并。
- Batch 3c：evidence waiver 接入中央写事务，并修复前两批合并后暴露的契约回归；当前分支 `batch3-evidence-waiver@4af15fa3`，待建 PR #9。

---

## 4. Batch 3c 技术细节（下一任必须理解）

### 4.1 中央入口与时间策略

`EntrypointSpec` 现在拥有时间策略旗标：

- `clock_gate`：仅 `drawing.record_evidence_waiver=True`。
- `validate_legacy_at`：仅 `drawing.activate=True`。
- `allow_planned_at`：仅 `drawing.activate=True`。
- `WriteView.validation_at` 分离 legacy 容差检查时钟与显式历史 `gate_at`。
- 未授权 `planned_at` 在锁前拒绝；foundation-active 后显式 `at` 在读钟前拒绝。

### 4.2 Grant 语义

- `GrantCli.record` 使用 `AUDIT_APPEND_ONLY`；精确重复与不同 scope 都追加。
- `GrantCli.record` 返回物理追加的隐藏 grant 事件。
- 低层 `Ledger.record_grant` 保持既有隐藏 `LedgerBusy` 行为。
- evidence waiver 幂等键保留 legacy 精确事件身份，同一 finding 可有多条不同 waiver。

### 4.3 Evidence waiver 两阶段协议

- Phase A 只从 `prepared_visible` 准备，记录物理 `prepared_head`。
- Phase B 要求物理头 CAS、精确可见前缀 `(seq, hash)` 相等。
- `decide(view)` 内重验 live review 字节、当前树、`HostRun`、source map、snapshot digest、eval day、manual AC 与 `evidence_waiver.decide`。
- 可见重放仍重跑当前树校验。
- `APPENDED_HIDDEN` / `DEFERRED_HIDDEN` 统一抛 `LedgerBusy`，带 `seq`/`hash`。
- 注册 Phase B 调用同一最终 verifier，关闭 Phase A/Phase B TOCTOU。
- 仅排除 Phase A 新建快照；既有 orphan/replay 快照仍参与当前树比较。

### 4.4 直接相关文件

- `src/codist/ledger_write_tx.py`：中央入口 registry 与时间策略。
- `src/codist/ledger_store.py`：`planned_at` 传递；物理历史语义保持。
- `src/codist/ledger_time_view.py`：`validation_at`。
- `src/codist/activation.py`：锁内 preflight、foundation-aware `at`/`planned_at`。
- `src/codist/grant.py`：waiver adapter 与两阶段协议。
- `src/codist/drawing.py`：薄 wrapper、visible preparation、最终 verifier。
- `src/codist/drawing_rituals.py`：Phase B 共享 verifier。
- `tests/test_ledger_write_tx.py`、`tests/test_ledger_time_view.py`、`tests/test_m10_tolerance.py`、`tests/test_m10_waiver.py`、`tests/test_registration_write_tx.py`。

---

## 5. 当前通道设置（2026-12-11 最新，覆盖旧记录）

### 5.1 worker

1. **Codex `gpt-6.2-sol` / effort `xhigh`**：`custom-cli` 包装，`danger-full-access`，priority 1。
2. **agy Neon / effort `xhigh`**：原生 `agy`，model slug `gemini-4-neon-xhigh`，priority 2。

### 5.2 review

1. **Codex `gpt-6.2-astra` / effort `xhigh`**：原生 `codex`，只读，priority 1。
2. **Codex `gpt-6.2-sol` / effort `xhigh`**：原生 `codex`，只读，priority 2。

### 5.3 重要澄清

- 操作员明确：`xhigh` 和 `extra high` 都指思考强度，不是模型名称。
- 本机 agy CLI 的 effort 闭集为 `none|low|medium|high|xhigh|max`；Neon 的 xhigh 档位只以 `gemini-4-neon-xhigh` slug 提供。
- `channel_adapter._native_argv` 已在模型 slug 已含相同 effort 时省略冗余 `--effort`，修复 B109。
- 配置 digest：`a29a7a4a7dbd9cc56e249c732e2d83e79b0a554c6b9ba14f0e15f36cd7b77d32`。
- 75 项通道回归通过；配置内 worker p1/p2、review p1/p2 真实探针均成功。
- agy 已由操作员手动完成 Google Antigravity 登录；当前直连可用。旧代理 `127.0.0.1:10808` 曾拒绝连接，不要无证据继续强设代理。

### 5.4 DSH 会话桥

- `DSH_HOME` 是 profile 根，不是 `DSH_PROFILE_DIR`；凭据文件在 `$DSH_HOME/.credentials.yaml`。
- 新建会话必须显式钉 `provider=step`、`model=step-5`、`reasoningEffort=xhigh`。
- 不重启 DSH、不另起 `dsh web`、不读/打印/落盘凭据。
- `scripts/dispatch_session.py` 不读取 `.codist/agents.json`，用它时必须显式指定模型。

---

## 6. GitHub 与 Drive Review 规则（每班必须复述）

1. 每个任务正式 `task.accepted` 后，立即精确提交、push、向 `main` 开 PR 或更新对应 PR；不得等待云端 Review，不得攒到里程碑收口。
2. 云端报告缺失或 SHA 未对齐，只阻断对应 PR 合并，不阻断本地 accepted 与 PR 同步。
3. 合并前必须满足：
   - Drive 报告 SHA 与 PR 最新完整 commit 严格一致；
   - P0/P1 逐条有修复或明确裁决证据；
   - CI/工作树干净；
   - 合并方式合规；
   - Drive Review 清单全部满足。
4. 收到 review 通知不得自动停摆；只有督导基于证据明确决定暂停才暂停，修复/裁决/PR 推送完成后立即续推。
5. 督导与云端判断不一致时，复核文档必须随下一次 PR 推送提交，并在 PR 正文指向。
6. 当前 Batch 3c：先建 PR #9，再从 GitHub 读取 PR 最新完整 commit SHA，查绑定该 SHA 的 Drive 报告；代码提交为 `4af15fa3`，但文档/配置提交可能使 PR head 不同。**没有 SHA 对齐报告不得合并**。

---

## 7. 已知债务与未决项

- **T01 未正式 accepted**：不得因 Batch 3c 测试全绿而跳过正式生命周期。
- **C-01**：机器 `missing/open` + `operator-waived`；历史红证未伪造。
- **B78**：seq 2079 `doc_review_effective@1` 已全局启用文档评审政策；未手改账本，后续文档注册或 PR 合并前需操作员决定处置。
- **B74**：全量 unittest 大批既有红测；必须用 base/head 失败集合差分，不得冒充全绿。
- **B75**：`Activation.test_c5` 既有 `prev_hash` 基线红。
- **B105**：`tests.test_review_record_gate` 27 failures/2 errors 为 HEAD/current 同集基线红。
- **B109**：已修复，agy Neon xhigh 冗余 effort 参数问题关闭。
- ARCH 仍有 23 项已登记 unmapped/layer 例外；不得改红为绿或偷偷扩例外。
- `run/` 下历史 ACL 不可读目录仍可能存在；不得清删求绿，按既有隔离/基线对照处理。

---

## 8. 下一步安排（必须等操作员确认方向）

### 8.1 新任督导第一班

1. 读本交接、`AGENTS.md`、`docs/roles/SUPERVISOR.md`。
2. 跑 `codist.doctor --preflight supervisor`、`codist.next`、`git status`、`git log`，核对第 2 节事实。
3. 读 `dispatch/M10/HANDOFF-SUPERVISOR-r6.md`、`dispatch/M10/root-convergence-final-plan.md`、`dispatch/DRW-0064/T01/review-brief.md`、`dispatch/M10/defect-log.md` 的 B78/B108/B109。
4. 向操作员复述：
   - 当前活动图/任务、T01 未 accepted、T02 未授权；
   - Batch 3c 已完成但 PR #9 未建、Drive 报告未绑定；
   - 新 worker/review 优先级与 agy effort slug 语义；
   - 四禁区、C-01、B78、`run/` 不提交；
   - accepted 即 PR、Review 通知不停摆、SHA 对齐才合并。
5. 询问操作员：“以上理解和下一步方向是否正确？” 得到确认前不推进。

### 8.2 操作员确认后的推荐顺序

1. 创建 PR #9，正文使用 `run/drive-upload/pr9-body.md`，明确 T01 尚未 accepted、T02 未启动。
2. 用 `drive-review` 技能查绑定 `4af15fa3` 的报告；无报告或 SHA 不齐则只记录，不合并。
3. 根据 Drive findings 决定修复/裁决；不得自动暂停无关本地工作。
4. PR #9 合并门过后，继续 Batch 3 close/reopen、amend/queue 多事件迁移，再拆 Batch 4–5 小 PR。
5. 所有代码稳定后，才按正式流程处理 T01 受理与收口事件；不得提前追加。
6. T02 必须等待 T01 accepted、GitHub 同步完成后的新指令。

---

## 9. 接班确认清单

新任督导请逐项回答“已核对/有偏差”：

- [ ] 活动图纸 DRW-0064 rev3，T01 未 accepted，T02 未授权。
- [ ] 分支 `batch3-evidence-waiver`，HEAD `4af15fa3`，PR #9 未创建。
- [ ] 账本 seq 2196 / hash `2df5e392…`，无 wake packet，无在途 job。
- [ ] 新 worker：Codex sol xhigh → agy Neon xhigh。
- [ ] 新 review：Codex astra xhigh → Codex sol xhigh。
- [ ] agy xhigh 是 effort；CLI slug 为 `gemini-4-neon-xhigh`，适配器已省略冗余 effort。
- [ ] C-01 仍 missing/open + operator-waived；B78 未处置。
- [ ] 不手改账本/不可变快照/正式报告，不弱化断言，不提交 `run/`。
- [ ] accepted 即 PR；Drive 通知不停摆；SHA 对齐才合并。
- [ ] 第一班只读复述，等待操作员确认方向。
