# 2026-12-06 修复 V3：需求讨论与 PRD rev54 补丁草案

> 状态：需求 worker 草稿，不是权威文件，不签字、不注册、不派工、不改已跟踪文件。操作员已确认的决策逐条记录如下；机器权威仍是已注册 PRD/ARCH/图纸与账本。

## 01 授权、输入与 worker 权限

- 本稿只依据操作员已确认的修复 V3 决策起草 reqdiscuss、coverage 与 PRD rev54 补丁；不替督导裁决，不代操作员签字。
- 起草前完整阅读 AGENTS.md、CLAUDE.md、REMEDIATION-PLAN-V2.md、SUPERVISOR.md、PRD rev53、ARCH rev75、plan rev42、DRW-0064 rev3、HANDOFF-SUPERVISOR-r5.md 与 investigation-t01-repair-recurrence.md，并核对现有 reqdiscuss/coverage/claims 结构。
- 所有草稿与临时夹具只写 docs/claude/scratch/remediation-v3/requirements/；不改 reqdiscuss/、prd/、arch/、drawings/、ledger/、REGISTRY.json、docs/plan.milestones.json 或任何已跟踪文件。

## 02 T01 冻结与 OP-01 隔离验证边界

- DRW-0064/T01 保持冻结；本轮只做 D-1～D-3 裁决，不自动恢复，不派 r22，不直接跑官方 HostReview。
- OP-01 只在隔离 worktree 验证恢复链；先找不依赖 ledger_time_view 的匹配版本，找不到无 T01 依赖版本就停止。
- 不把尚未验收的 ledger_time_view 并入主干，不把隔离验证结果写成 T01 已验收或已注册事实。

## 03 claims 普通路径统一 target 归一化

- 新增 REQ-212：claims 普通 prd/to_prd 校验统一 target 归一化，字符串去首尾空白，单元素列表展平为同一字符串；strip 后为空即非法。
- 非法 target 形态统一报 E_CLAIM_SHAPE 并以退出 2 拒绝，不得崩溃；合法未知 REQ 仍报 E_CLAIM_TARGET_UNKNOWN。
- E_CLAIM_SHAPE 的 fix 文案必须点明 target 形状并给出可执行修法；claims CLI 的内置拒绝码与 fix 写入 stderr 首行，满足 REQ-75，首图可修改 claims.py。
- strict 与 merged 语义仅回归不改；首张 fix-only 图只修普通路径，不夹带 portability、repair 派发或架构投影修复。
- 实现归属为 src/codist/claims_check.py 与 src/codist/claims.py，ARCH 组件 spec-sources、层 service/cli；不是新增组件。

## 04 repair 派发准入与授权绑定

- 新增 REQ-213：零在途复核与修复图激活必须在同一账本写锁/CAS 事务或共享串行化锁内完成；队列锁不能替代派发写锁。
- 复核主轮与 adhoc 均零在途、无未决 hold、活动图与修复图 pins/hash 合法；拒绝时零入队、零激活且账本字节不变。
- repair 授权必须绑定图 id/revision、任务 id 与修复轮次；task_guidance 只能补充说明，不能充当授权。
- REQ-213 废止 V2 OP-08a「guidance 或授权即可派发」的 guidance-充分分支，只保留显式授权。
- 保留并验证现有关图后弹回原活动图的既有行为，不因新增准入检查丢失弹回语义。

## 05 有界架构投影

- 新增 REQ-214：仅对 code worker 的 code 当前任务上下文，在 tracing 含 REQ-214 时允许有界投影；非 code 保持旧切片。
- 派生输入包括已注册 ARCH、受控源码 import/AST 调用图与有界依赖锥，不能只靠 ARCH；输出层序、模块坐标、相邻允许依赖层的复用入口与公开函数、下游生产调用方。
- 源码调用方经既有 io/domain 接口提供，例如 impact_cone_inputs.source_callers_hint() 与 arch_layers.scan_imports()；二者只提供模块边，不提供公开函数。
- 公开符号由 domain 层 arch_layers 的纯 AST 解析接口提供（可扩展纯解析接口），枚举非下划线顶层函数/类与 __all__ 显式导出；动态或不可判定项标 indeterminate/warn，不得编造。
- 源码字节由既有 io 层 impact_cone_inputs 读取；arch_compass service 只消费结果，不直读盘，也不得扩大 domain 直读盘面；c2 的公开函数要求不降级为只有模块。
- 实现归属为 worker-runtime/service；计划新增 arch_compass（planned），通过既有 io/domain 接口取数，本轮不新增 arch_compass_io。
- REQ-214 只在上述 code 当前任务上下文局部取代 REQ-160 与 AC-186 c2/c3 的上下文限制；历史正文与 M8 归属不改。
- 仍拒整图与其他任务正文；preview 与实际派工必须使用同一投影结果。

## 06 M10C claims 交付归属

- REQ-212 归 M10C；本补丁不直接改里程碑计划，后续由正常确认与出图流程承接。

## 07 rev54 授权签名物化、独立评审与注册顺序

- 操作员授权已明确后，先在候选正本用 prd confirm --by operator --authorized-by 落最终 confirmation 字节；at、authorization 与 digest 由正式入口产生，不能手填或由 worker 代签。
- confirmation 是授权签名物化，不是绕过评审；随后对同一字节做覆盖 214 REQ/240 AC 的独立 PRD review@2，增量报告或占位不算。
- 采用 rev53 实际先例：2026-12-05 12:48 先 confirm、12:52 review r4、后 register；confirmation 不参与内容哈希，同一受审字节上完成评审。
- review fail 则修订候选、重签并重审；review pass 后才 register，注册后不改字节。
- 首个钉 PRD rev54 的图纸仍须按 REQ-187/AC-213 c6 另行取得覆盖全部 REQ/AC、绑定正文字节的独立 review@2；这是另一道门。
- 本补丁不改 REQ-187 与 AC-213 正文，也不把授权签名物化误解为豁免 PRD 或首钉版评审。

## 08 历史 REQ-160、AC-186 与 M8 归属保持不变

- REQ-160 与 AC-186 的历史正文逐字不改，M8 归属不改，避免 DRW-0023 历史复验债。
- REQ-214 是有范围的新能力，只对 tracing 含它的任务生效；不把局部取代写成全局改写。

## 09 portability 坏编码契约不在首图修改

- 当前 portability 坏编码是已测试的输入错误契约；本轮不把它改成续扫。
- 首张 fix-only 图不包含 portability 改动，也不把该行为变化混入 REQ-212 验收。

## 10 明确不做与暂缓

- 不自动恢复 T01，不把 OP-01 隔离验证结果并入主干，不合并未验收 ledger_time_view。
- 不改 REQ-160、AC-186、M8 归属或历史讨论锚点，不重跑伪造旧证据。
- 首张 fix-only 图不做 portability 续扫、repair 派发修复或有界架构投影。
- 不允许 guidance 冒充 repair 授权，不允许建设图直接 activation.activate 插队，不允许修复图关图前督导仍在运行。
- 不向 REQ-214 任务注入整图或其他任务正文，不把 preview 与实际派工分成两套投影。

## 11 待办与缺口对照

| 来源 | 处置 | 理由 |
|---|---|---|
| claims 普通路径 target 崩溃与口径分歧 | 覆盖 | REQ-212/AC-238，首张 fix-only 图只修普通路径；strict/merged 仅回归。 |
| repair 无授权插队与锁内零在途缺口 | 覆盖 | REQ-213/AC-239，零在途复核与激活共享派发写锁，归 M10C 正常队列。 |
| 架构导航不足与越界上下文风险 | 覆盖 | REQ-214/AC-240，只对 code worker 的 code 当前任务放开。 |
| T01 r8–r21 复发与 D-1～D-3 | 暂延 | T01 冻结，只裁决不自动恢复。 |
| OP-01 恢复链依赖闭包 | 暂延 | 只在隔离 worktree 验证，找不到无 T01 依赖版本即停。 |
| portability 坏编码续扫 | 明确不做 | 当前已测试的输入错误契约，首图不改。 |
| REQ-160/AC-186 历史正文与 M8 归属 | 明确不改 | 避免 DRW-0023 历史复验债。 |
| rev54 首钉版全量独立 review@2 | 保留门禁 | 已由 REQ-187/AC-213 c6 承载，不新增豁免。 |

## 12 验证与正式落地交接

- 临时夹具分别运行 sources check --prd、claims check、claims check --strict 与 prd check --stage list，并记录真实退出码。
- AC-238 c1–c3 引用 tests.test_remediation_claims.ClaimsTargetNormalization，c4 同时引用该类与 tests.test_claims_strict；DRW-0065 为满足 red 窄探针门新增该测试模块，不改既有 test_claims_check.py。
- 正式落地时先追加讨论与 coverage/claims 判定，再按补丁插入 REQ/AC 与版记；操作员授权明确后先用 prd confirm --by operator --authorized-by 物化最终 confirmation 字节，再对同一字节完成覆盖 214 REQ/240 AC 的独立 PRD review@2，pass 后才 register；fail 则重签重审，注册后不改字节。
- 首钉图评审是另一道门；ARCH/计划归属、图纸注册与施工均由后续正式流程完成，本 worker 不签字、不注册、不派工。

## 13 M10C repair 交付归属

- REQ-213 归 M10C；建设图走正常队列，不得用直接 activation.activate 插队。
- 修复图 close 前必须执行 supervisor pause --drain，持久化 adhoc_state.status=drained；AdhocDrainCoordinator._gate_from_state 对 drained 返回 TickGate(frozen)，即 before_tick=frozen，并要求零在途。
- 督导重启也拒绝正常派发，不得自动回 DRW-0064/T01；关图弹回沿用 REQ-173/AC-199 c3，恢复调度必须取得新授权，并由持租约督导按届时合法入口只恢复一次，不得把未来 REQ-213 的实现当作恢复前置；验收必须检查没有越权 dispatch.requested。

## 14 M10C 有界架构投影交付归属

- REQ-214 归 M10C，由 worker-runtime/service 的计划模块 arch_compass 承接；通过既有 io/domain 接口取数，不新增 arch_compass_io。
