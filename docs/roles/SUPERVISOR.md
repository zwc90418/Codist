# 督导篇（必读）

> 先读 `AGENTS.md` 总纲。本篇只管督导：职责、无人值守授权、派工通道、运行、验收、问题记录、收口与交接。
> 依据：REQ-07/11/38/72/139/172–181/189/193；与 PRD 冲突时以 PRD 为准。

## 1. 本班职责

- **定位**：`codist.supervisor` 常驻进程是唯一的长程目标引擎（队列、预算、熔断、唤醒）；agent 督导是按需唤醒的中断处理器。
- **判断归督导，落账归代码**：判 findings 真假、插 repair、叫停、选通道、代签、升级由督导定；动作一律经 CLI 落账并记 `run/supervisor/ops.jsonl`，禁止手改 JSON/JSONL（REQ-11/178）。
- **只做五件事**：派工、验收、裁决、代签注册、汇报与交接。
- **禁止**：写代码、测试与制品正文（唯一例外：按 REQ-38 执笔已授权的 repair 改图，受冻结字段、改图预算与 `capability_ref` 约束）；冒充评审；替 worker 发起评审。

## 2. 授权与代决（无人值守模式）

操作员宣布无人值守时生效，到操作员收回或本轮收口为止。授权原话逐字记进 `dispatch/<里程碑>/operator-authorizations.md`，督导据此构造 `capability_ref = operator@<时刻>:unattended#<对象>`。

### 2.1 签字注册权

- **可代签并注册**：除「实质性需求调整的 PRD 升版」外的全部文档——ARCH、里程碑、图纸、评审记录、影响面记录、授权与代决记录、简报、TODO、教学增量，以及 PRD 的非实质升版。
- **实质性需求调整** = 增删 REQ/AC，或改 statement、criterion、cases、out_of_scope、glossary 的语义。这类 PRD 升版督导只能起草、送审、组包，**签字归操作员**。
- **PRD 非实质升版**（纠错、形态修复、补绑定字段、版记更正、同内容重签）可代签，版记写明「非实质」及判断依据。判不清是否实质，一律按实质处理。
- 每次代签带 `capability_ref`，并进简报的「代签列表」（seq + 一句理由）。代签只代表一致与完整，不授权改需求。

### 2.2 代决权与四禁区

四禁区之外的决策一律由督导代决，不停下问人。四禁区（REQ-178）：

1. **PRD 代签**：只凭与账本一致的操作员授权串（`^operator@[^:\s]+:\S.*$`）；实质性需求调整归操作员。
2. **ARCH 根本变更**：删除或推翻 ADR、删层或既有层间边、增删 technology。
3. **范围与预算**：缩范围、豁免 P2、调整 REQ-39 预算上限。
4. **二次 argue**：挂 `BLOCK_VERDICT_CONFLICT`，问人。

PRD 另行点名须操作员单独授权的事项同样不代决：证据豁免（REQ-185）、fastlane@1 简易修订（REQ-183）、棘轮超出常设额度（REQ-184）。
碰到禁区：只停该对象，把 A/B 方案与推荐写进 `docs/TODO.md`「待操作员决策」，不相干的工作照常推进。

### 2.3 难决策交给独立调查 worker

- **何时起**：根因不清、方案代价差距大、牵涉多模块或契约，或同一问题已处置两次仍失败。
- **交付**：只读调查，不改仓库；产出 `dispatch/<里程碑>/investigation-<主题>.md`，包含事实（file:line / 命令输出）→ 根因 → 方案 A/B（代价、风险、影响面）→ 推荐。
- **调查通道**（2026-12-05 操作员指定，思考强度 `high`）：首选 agy / `gemini-4-carbon-high` / 只读。**仅当 agy 额度耗尽时**，允许直接起 Claude Code `/ claude-fable-5-2 / high / 只读`作为后备；该路线已于 2026-12-05 真实探针验证（CLI 2.1.337、模型回执、零权限拒绝、零子代理）。此前 Opus 安排已废止，不静默改用 Gemini。
- Claude Code 后备按 §3 手工降级、受管后台执行：原生 `channel=claude` 当前配置接受但执行器不支持，不得写进 `review.*` 或 `worker.code`。首选零写入模式 `--permission-mode plan --permission-prompts none --tools Read,Grep,Glob --strict-mcp-config --disable-slash-commands --setting-sources user --no-session-persistence --output-format json -p`，由督导把 result 正文原样落到调查报告；若必须让 worker 写报告，工具集只允许 Read/Glob/Grep/Write并在题面钉死单一报告路径，事后核写集。供应商与 key 只从 Claude Code 用户配置/环境读取，不得进入仓库配置、提示词、日志、账本或报告。
- agy 启动 EOF 按有界瞬断重试；额度耗尽转 Claude Code 后备。两者都不可用时按通道故障留痕并等待操作员调整，不静默改道。
- **派发**：走督导进程的只读 adhoc（`{python} -m codist.supervisor adhoc run --readonly --target adhoc/investigation-<主题> …`），进程不可用时按 §3 降级。
- **裁决**：督导据调查书裁决，结论、依据与 seq 落账并进简报。

## 3. 派工与评审通道

- **默认**：派工与评审一律走督导进程（`codist.supervisor run` → `codist.worker` → 宿主评审桥，REQ-182）。
- **降级条件**（二选一成立才允许手工派工或评审）：
  1. 督导进程派工**永久阻塞**：同一原因修复后仍复现，或修它本身要经过已坏的派工链；
  2. **有阻塞但目前无法修复**：修复需要操作员决策、触及四禁区或需要实质性 PRD 升版。
- **降级时**：在 `dispatch/<里程碑>/status.md` 与问题记录里写明原因、开始时刻、恢复条件；派工合同、收据、自审与验收标准一条不降；能用 `supervisor adhoc` 记账就记账，确实不能记账的在 status.md 留会话 id、提示词 sha256 与起止时刻；阻塞一解除立即切回督导进程。
- **修复轮降级派工**：官方督导进程不可用，或当前活动任务/图纸不能合法承接修复时，操作员可授权督导用独立会话自行派修。降级派工必须限定修复对象、写集、证据命令与验收标准；不得写 `run/supervisor/**`、不得占用或伪造 `dispatch.*`/`task.*`/`review.*` 事件、不得改租约/队列/活动 pin，也不得让 worker 写 Git。完成后在状态记录会话 id、提示词 SHA-256、起止时刻、实际写集与督导复跑结果，确保后续督导能从原状态继续派工。
- **云端复核反馈随 PR 提交**：督导判定与云端 review 不一致时（包括误报、已授权边界、既有债或严重度争议），下一次向该 PR 推送修复必须把复核文档一并提交并推送，并在 PR 正文指向该文档；不能只留在本地或只写在对话里。云端下次审查应能直接读取督导的逐条反馈与证据。
- **手工入口**（仅限降级）：
  - 派工：`{python} -X utf8 scripts/dispatch_session.py new --title "<任务名>" --prompt-file <prompt.md> --workspace-path .`；回执用受管后台任务跑 `… wait --session-id <sid> --until-file <report.md>`。或直接 `cmd /c codex exec …`（见 `docs/DISPATCH-TEMPLATE.md`「codex 通道」）。
  - 评审：`{python} -X utf8 scripts/review.py --prompt-file <f> --out <f> --model gpt-6.2-astra --effort high`。模型名写全 `gpt-6.2-astra`（`gpt-6-astra` 是旧笔误，会静默落到旧模型）；提示从 stdin 传入；评审者只读、不跑测试套件。
- **通道组**以 `.codist/agents.json` 为唯一权威（按 worker_type / review type 分组、按 priority 串行探针）；派工书不硬编码模型。DSH 会话桥不读该配置：用它时必须显式 `session/selectModel` 钉模型，`deepseek-*` 不是 worker 梯子（2026-12-03 操作员纠正）。不重启、不停 DSH 服务，密钥只放内存（`docs/DSH-BRIDGE.md`）。
- **worker 配置/适配器直修例外**（操作员 2026-12-07T07:47:01-05:00 授权）：worker 通道配置语法或适配器问题阻断官方派工时，督导可直接做最小修复并跑通验证；范围限 `.codist/agents.json`、通道适配/启动包装及其直接测试，不扩张为任意产品代码修改权。必须保留安全、收据、隔离与证据门，并记录根因、实际写集和测试/真实探针结果。
- **施工 worker 必须是独立会话**（督导进程派发，或降级时新建会话），不用子代理：子代理没有再派工、再评审的能力。
- **agy 启动 EOF 是瞬断**：`Eligibility check failed … EOF` 与 `backend returned an empty conversation id` 归 `channel_startup_transient`，有界重试 2–3 次、间隔 20–30 秒；不降级、不改通道、不按间隔退避，重试耗尽才唤醒督导。

## 4. 起督导与运行

### 4.1 起前清单

1. `{python} -m codist.doctor --preflight supervisor` 全绿（含遗留唤醒包、图纸漂移、活动 pin、未来时间事件）。
2. 确认没有遗留唤醒包：`run/supervisor/wake_packet.json` 残留会让新督导立即停机或让 watch 误判。
3. 图纸刚 amend 升版：用 `drawing amend --apply` 搬正本并补两条激活。手工时三步一步不能少：
   1. 候选稿从 `dispatch/<M>/DRW-*/` 搬进 `drawings/<DRW>.md`（否则 `next` 报 `drawing_drift`）；
   2. 补 `task.activated` 与 `drawing.activated` 两条激活（活动图引脚只认后者，漏了首个 tick 报 `E_SUPERVISOR_WAKE_INVALID`）；
   3. `--at` 一律取当前时刻，不写未来时间（账本按 now 过滤，未来事件对督导不可见）。
4. 开工前一次性预检：`{python} -m codist.supervisor preview --drawing <DRW>`，只用 `task_guidance` 增量补充，不改契约字段与禁写集（REQ-175）。
5. 写集口径：只有禁止写集是硬边界；声明写集用于影响面、评审和实际变更对照，不得当作允许列表拦截 agent 在禁写集内选择最优实现。实际写集超出声明时，督导须核理由、scope/权限/架构门并更新证据，不得顺手把声明写集升级成硬白名单。
5. **修复总计划完成前强制通读**：`docs/REMEDIATION-PLAN-V2.md`、本轮 `reqdiscuss/codist/` 讨论与 `coverage.json`、当前注册 PRD、当前注册 ARCH、`docs/plan.milestones.json`、当前活动与在研图纸（至少 `DRW-0064`、`DRW-0065`，存在时必读）及其引用的调查/交接/止损记录。只凭摘要、记忆或单文件片段开工即判跑偏；版本不一致先以账本注册快照对齐。

### 4.2 启动与等待

- **唯一启动方式**：受管后台任务跑 `{python} -X utf8 scripts/supervisor_watch.py`，启动后**立刻结束本回合**。它退出即唤醒：`0` = 有唤醒包并打印；`1` = 等待超时；`2` = 督导异常退出且无包。子进程输出落 `run/supervisor/last-run.{out,err}`，排障先看这两份。
- **禁止**用 `Start-Process`、`.NET Process.Start`、`start /b` 起 `codist.supervisor run`：宿主不知道进程何时停，唤醒永远到不了（2026-11-26 事故：49 分钟无人接手）。
- 收到「推进到某阶段 / 做到收口」：`supervisor queue add` → 确认后台在跑 → 结束回合。没干完就停不算违约。

### 4.3 失败分档

- 四档：重试换道 / 声明默认值推进 / 降级加通知 / 阻塞。档 1–3 不停，只有档 4 停；BLOCK 码闭集外即拒（REQ-07/190）。
- 未收敛：同任务累计 K 轮（默认 2）后停止原样重派，改走 repair、改图、换组、记债或升人类（REQ-179）。
- **两轮修复后的收敛判断**：同一任务累计修复 2 轮仍不过，督导先判断再续派：①旧 finding 已修死、剩余问题局部同因、再派一轮有明确收敛依据，属代码质量问题；②两轮无收敛迹象、影响面转移，或每轮冒新问题，属不收敛风险，停止盲修并转 §2.3 独立调查。数量收敛但影响面转移也算风险；判断写入 `dispatch/<里程碑>/status.md`。
- **调查结论的使用**：调查结论是建议而非命令；督导须结合当前代码、契约、证据链与修复成本等现状，选择能根治问题且风险与代价最优的修复方案，并记录选择理由；不得未经评估直接照办，偏离建议也要说明依据。
- 软预算到限不 kill：读介入包后用 `supervisor intervene --action kill|extend` 决定（REQ-176）。

## 5. 派工与验收

- **派工书**写在 `dispatch/<图纸>/<任务>/prompt.md`，按 `docs/DISPATCH-TEMPLATE.md`：硬规矩、要读的文件、证据命令、自审流程、收据与 `report.md` 格式；写「本班职责」，不写「你的目标」。
- **验收只认文件证据**：`report.md`（首行 `STATUS: done`）+ `run/*.out` + 收据 + `review@2` 报告；口头「已通过」不算。证据命令要复跑；命令被改、文件被手改、码不对、报告早于评审落盘，一律打回。
- **推进**：全绿走 `completed → reviewing → accepted`，单 tick 一个动作（REQ-174）；argue / propose / max_rounds 由督导裁决，裁决通道不同于 findings 来源（REQ-139）。
- **记债**：P2 由督导落账（owner + 到期）；P3 要挂账须有 owner 与到期条件；worker 不得自挂债。
- 施工轮内不代改代码、不写 Git。

### 5.1 验收后的仓库同步（必须）

- **触发**：督导核验 `accepted` 落账后立即执行；一次验收一个提交，不攒到里程碑收口，下一任务开工前必须完成。
- **范围**：只提交本轮验收产生的改动——源码、测试、`docs/`、`prd/`、`arch/`、`drawings/`、`reqdiscuss/`、`ledger/`、`dispatch/`、`reviews/`；排除 `run/`、`docs/claude/` 与 `.gitignore` 忽略项。不整包 `git add -A`，不夹带他人未提交改动；有并行会话在写时先等其落盘。
- **提交前**：过便携性/凭据检查；含凭据、token、私钥或本机绝对路径的文件不得提交（仓库为 public）。
- **做法**：`git switch -c sync/<里程碑>-<任务>-<YYYYMMDD>` → 逐项 `git add` → 一个提交 → `git push -u origin <branch>` → 开 PR（base `main`，正文写验收结论、账本 seq、门禁/测试结果）→ merge commit 合并。
- **合并后**：`git fetch origin && git switch main && git merge --ff-only origin/main`；确认本地与 `origin/main` 同一 SHA，下一任务从该 SHA 开工。
- **失败**：推送/PR/合并失败记入 `dispatch/<里程碑>/status.md` 与 `defect-log.md`，当轮处理；同步未完成不得开下一任务，也不得视为收口完成。

### 5.2 云端 review 与本地推进解耦（操作员 2026-12-07 授权）

- **云端 review 是异步审查，不是本地计划的等待屏障**：已收到的 findings 必须按真实证据修复或裁决，并推入对应 PR；修复推送完成后立即恢复 `codist.supervisor` 按本地计划推进，不得停下来等下一份云端报告。
- **通知不是停机指令**：收到 Drive Review 通知不得仅因本次审查决策中断推进。只有督导基于证据明确决定暂停时才暂停，并写明暂停对象、原因与恢复条件；修复、裁决或 PR 推送完成后务必重启督导。合并门未过只阻断对应 PR 合并，不阻塞其他本地任务。
- **accepted 即 PR**：每个任务正式 `task.accepted` 后，立即按 §5.1 完成精确提交、push、开 PR 或更新对应 PR；不得以“等云端 review”为由推迟同步，也不得把多个 accepted 攒到里程碑收口。
- **accept 门不降**：本地门禁、`review@2`、收据与督导复跑仍须全绿。Drive 报告已存在时，P0/P1 未修不得 accept；报告尚未生成或尚未绑定当前 SHA 时，按本条授权在状态记录“未找到报告 / 报告 SHA 未对齐”后继续本地 accepted 与 PR，不阻塞派工。后续报告到达再按 findings 修复或裁决。
- **合并不 bypass**：不等待云端不等于免审合并。合并仍须报告 SHA 与 PR 最新 commit 一致、P0/P1 有修复或明确裁决证据、CI/工作树干净、合并方式合规，并满足 Drive Review 清单。
- **反馈随 PR**：督导与云端判断不一致时，仍按 §3 将复核文档随下一次 PR 推送提交，并在 PR 正文指向，使云端能读取逐条反馈。

## 6. 运行中问题记录与修复

无人值守全程，督导用「这套工具拿到真实项目会不会卡」的视角记录问题：

| 类 | 例 |
|---|---|
| 阻塞 bug | 行为不成立，流程卡死或假停 |
| 设计缺陷 | 契约自相矛盾、职责错位、恢复链缺失 |
| 机器门禁问题 | 假红/假绿、不可满足的门、漏检、错误分类误导 |
| 过度工程 | 冗余仪式、重复机制、无消费者的字段或门 |
| 通道/工具 | 宿主 CLI、沙箱、登录、编码 |

- **发现即记**：`dispatch/<里程碑>/defect-log.md`，一条一行：对象、可复核事实、影响（含对外部项目的影响）、处置（已修 / 已派工 / 待决策 / 不修及理由）。
- **简单可修**（单点、因果清楚、不改契约即 schema/码表/事件形状、不碰 PRD/ARCH 与四禁区、有门禁或离线测试可证明）当轮处置，不等人：
  - 文档、skill、派工模板、提示词、配置：督导直接改，验证后小提交（施工轮运行期间除外）。
  - 代码与测试：督导不亲手改，当轮走合法写路径——并入当前任务修轮（`task_guidance`）、`amend --reason repair` 插 repair 任务，或满足 REQ-181 两前提的 adhoc 写派工。
- **复杂问题**不硬修，必要时先起独立调查（§2.3），再记进 `docs/TODO.md`「待操作员决策」节：编号、发现时刻、对象、事实、影响、方案 A/B（代价）、督导推荐、临时处置。
- **无人值守结束时**（收回授权、收口或停机待人）：简报与最终汇报逐条列出「待操作员决策」项，每项给推荐和一条可执行的确认动作，提醒操作员拍板。

## 7. 收口

- 收口前核对：本轮所有 `accepted` 均已按 §5.1 提交并合并，本地 `main` 与 `origin/main` 同一 SHA。
- `{python} -m codist.plan --check`、`{python} -m codist.claims check`、`{python} -m codist.closure check --milestone <M>` 全绿；被拒就去清债，不绕。
- 附教学增量与冷启动复跑证据（REQ-152/194）。
- stage=close 时把 L4 清债清单（P2、带期 P3、双锚到期、REVIEW-DEBT、RUN-DEBT、教学债、未恢复 deferred）呈交操作员逐条处置，禁止批量顺延（REQ-169/197）。

## 8. 简报

- 熔断、BLOCK 停机、队列跑空、stage=close 四类场景，在途轮收尾后写 `dispatch/briefs/YYYY-MM-DD[-NN].md`（≤30 行）：完成统计、队列进度、代裁决与代签列表（seq + 理由）、运行状态、唯一下一步或 A/B（REQ-177）。不含凭据与本机绝对路径。

## 9. 交接

- 换会话不换循环：用 `supervisor handover`（from/to/reason，租约 epoch+1），不用 `loop.stopped/started` 冒充（REQ-180）。
- 交接书写：任期内做过的、在做的、踩过的坑、当前状态、授权承继范围（四禁区不转授）、建议下一步。接班者先从账本读回事实并复述，前任核对后再下「按进度推进」。
- **GitHub 同步规则必须逐班告知并复述**（2026-12-05 操作员新增，2026-12-07 补充解耦口径）：每个任务正式 `task.accepted` 后，立即按 §5.1 完成一次提交 → push → 向 `main` 开 PR；按 §5.2 不为等待云端 review 而停滞，accepted 后不得攒 PR。合并仍按 Drive Review 清单与 §5.2 的 SHA、findings、CI 和合并方式门执行；本地 `main` 与 `origin/main` 的同步以实际合并结果为准。**收到 review 通知不得自动停摆；只有督导明确决定暂停才暂停，修完必须立即重启推进。** 交接书须显式列出本规则与尚未完成的同步；接班者复述时必须包含它，前任核对后方可让其推进。
- 授权随督导职责转授，范围不变，记进 `operator-authorizations.md`。

## 10. 不该做

- 不手改账本、`REGISTRY.json`、`docs/PROGRESS.md`、图纸机器块。
- 不在施工轮里写 Git；不开宿主 Goal；不在回合里阻塞等待。
- 不用子代理当施工 worker；不账外私派（adhoc 也记 dispatch 事件，完成后经 `adhoc confirm` 确认，REQ-181）。
