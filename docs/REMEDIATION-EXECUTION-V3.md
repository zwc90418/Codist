# 修复总计划 V3 执行基线（2026-12-06）

> 状态：操作员已批准，执行中。本文件是 `docs/REMEDIATION-PLAN-V2.md` 的受控执行补充；冲突时以已注册 PRD/ARCH/计划/图纸与账本为准。
> 授权原文与 capability_ref 见 `dispatch/M10/operator-authorizations.md` 的 2026-12-06T05:05-05:00、2026-12-06T06:30-05:00 及后续“PR 后停止”停点；bootstrap 使用 06:30 独立前缀。后续停点收窄本次执行范围，但不改变未来任务 accepted 后的默认同步规则。

## 1. 强制通读

修复总计划完成前，所有角色在提出、修改、评审或执行设计前必须完整阅读：

1. `docs/REMEDIATION-PLAN-V2.md`；
2. 本轮 `reqdiscuss/codist/2026-12-06-remediation-v3.md` 与 `reqdiscuss/codist/coverage.json`；
3. 当前已注册 `prd/PRD-0001.md`；
4. 当前已注册 `arch/ARCH-0001.md`；
5. `docs/plan.milestones.json`；
6. 当前活动与在研图纸，至少 `drawings/DRW-0064.md`、`drawings/DRW-0065.md`（存在时）；
7. 上述设计引用的本轮调查、交接与止损记录。

不得只凭摘要、记忆或单文件片段开工。版本不一致时，先以账本注册快照对齐。

## 2. 对 V2 的执行级修正

1. **OP-01 不进入首张修复图**：只在隔离 worktree 验证真实依赖闭包；找不到无 T01 依赖版本就停止并请示，不通过 OP-01 提取或改写未验收 `ledger_time_view`。ARCH rev76 按工作树文件存在性将其标为 `existing` 仅为通过 ARCH 完整性门，**不等于 T01 验收，也不授权恢复 T01**。
2. **T01 冻结**：不自动恢复 DRW-0064/T01；只按交接书做 D-1～D-3 裁决。
3. **一次 PRD 升版**：PRD rev54 新增 REQ-212/213/214 与 AC-238/239/240，归 M10C；REQ-214 只在自身范围局部取代 REQ-160/AC-186 c2/c3，旧正文与 M8 归属不改。
4. **注册链**：PRD rev54 注册 → ARCH rev76 重钉并注册 → 影响面登记与解阻 → plan rev43 确认 → 图纸。PRD 采用 rev53 已验证的工具支持顺序：操作员授权已明确 → `prd confirm` 在候选正本物化最终 confirmation 字节 → 对同一字节做覆盖 214 REQ/240 AC 的独立 review@2 → 注册；失败则重签重审，注册后不改字节。本轮 REQ-212..214 是纯新增，`impact@2` 的 `mod_refs` 不覆盖纯新增；本对使用官方 `impact_cone.write_record` 的 @2 写入通道，由受控包装器显式加宽 `affected`，保留纯新增导致 `first_order` 为空的真实事实，不伪造 `mod_refs`；DRW-0065 注册后追加同 pair r2 纳入新图，避免 PRD floor 假绿。
5. **首图 DRW-0065**：M10C 独立 fix-only 图，只含 T01，修 `claims_check` 普通路径 target 归一化崩溃，并修改 `claims.py` 使内置拒绝码与 fix 写入 stderr 首行；声明写集为 `src/codist/claims_check.py`、`src/codist/claims.py` + 新测试 `tests/test_remediation_claims.py`，既有测试文件只读消费回归；不改 portability 既有输入错误契约。声明写集只用于影响面/评审/实际变更对照，不是允许列表；agent 可在禁写集内选择最优实现。
6. **repair 派发**：首图不使用尚未实现 REQ-213 的 `push_repair`。改为一次性、受审的 operator 授权引导：先经官方账本 API 写 `operator.override`，scope 精确绑定 `{drawing_id:DRW-0065, revision:1, task_id:T01, repair_round:1, purpose:one-time-repair-bootstrap}` 与 capability_ref；再由受控脚本按 adhoc state lock → `Ledger.locked()` 的锁序，在锁内用 `gate_view()` 重验 override、主轮/adhoc 零在途、无 hold、活动/修复 pin/hash 与依赖，然后以 supervisor actor 直接 append `drawing.activated`，`cause_seq` 绑定 override seq，`expected_head` 绑定物理头，不传外部 `at`。脚本拒绝 scope/actor 不符、重复激活与重复消费，只接受 DRW-0065 rev1/T01/round 1，不提供 build 插队或通用 `--repair` 后门。激活后启动官方督导，由 tick 自动 `task.activated` 并派工。REQ-213 后续实现通用锁内 admission 与 `--repair`。`task_guidance.md` 只能补充说明，**显式授权才是 repair 准入依据**。关图前执行 `supervisor pause --drain` 并核验 `adhoc_state.status=drained`、`before_tick=frozen`、零在途（持久化机器停点，重启也拒正常派发），验收无越权 `dispatch.requested`；恢复 T01 必须另有新授权。
7. **建设图**：走普通队列，等 DRW-0064 合法关闭后由 tick 激活；不直接调用 `activation.activate()` 插队。
8. **GitHub**：每个任务 accepted 后立即精确提交、push、开 PR；不得因等待云端 review 停摆，也不得攒 PR。合并仍按 Drive Review 清单核对完整 SHA、findings、检查与仓库合并方式，合并后验证本地 `main == origin/main`；施工轮运行期间不写 Git。

## 3. 当前执行状态

- 已完成：督导 preflight 全绿；V2 已移入本项目；强制通读与真实写集规则已写入 `AGENTS.md`、`CLAUDE.md` 与 `docs/roles/SUPERVISOR.md`；操作员授权已逐字登记；reqdiscuss/coverage/claims 已落真实树；PRD rev54 已由 operator 重签（prd_hash=`a40bd13d…`，文件 SHA-256=`53034294…`），`prd check --stage list/full`、sources 与 strict claims 均退 0。
- 已完成：PRD rev54 注册（seq 2021，正式 review@2 pass/findings=[]）；ARCH rev76 注册（seq 2022）；impact@2 r1 写入并通过检查；plan rev43 确认（seq 2023）。
- 已完成：DRW-0065 rev1 正式注册（seq 2026）、impact@2 r2、宿主保护扫描与一次性 bootstrap；T01 已 accepted（seq 2064），正式报告 P0/P1=0、P2=4，4 项 P2 已进入 `reviews/P2-DEBT.json`。
- 已完成：GitHub PR #3 已合并，merge SHA `2036d4e02909b7f5093fe54354a9126556729abc`；Drive Review 3 绑定 `d901e41e`，P0/P1=0。督导排空后官方关图 `drawing.closed DRW-0065 rev1 seq=2065`。
- 已完成：关图记录 PR #4 绑定 `ac265b8d`，Drive Review 1 为 P0/P1/P2=0、P3=1；PR #4 已按 merge commit 合并，merge SHA `016060c4eaad0228452ea8729b4f7c53603881ad`。P3-1 所指状态段已在本版同步。
- 进行中：操作员 2026-12-07T10:58:12-05:00 授权恢复无人值守；`drive-review` 技能已改为“通知不是停机指令，修完立即续推”，当前按既有门禁恢复 DRW-0064/T01。PR #4 审查提醒的 Linux/B14、`.tmp` 迁移与 review_debt 覆盖债继续保留，不冒充已清。
- 明确不做：自动提取未验收时间视图入主干、portability 行为变更、直接激活建设图插队、豁免 P2 或绕过合并门。
