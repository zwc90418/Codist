# 2026-11-01：M2 可执行性（PRD → 里程碑 → 图纸）与制品评审

> 来源：operator 2026-11-01 两段对话。第一段指出症状——"图纸可能无法执行某个任务：依赖前序缺失、PRD 层漏掉的中间层隐形需求、任务顺序、REQ/AC 选取不匹配，最终造成图纸阻塞"，并要求 M2 把这条件做到"生成 PRD、图纸时的 L1/L2 真实校验"，收口后用自己的需求讨论跑一遍，量"机器校验与手工调整的差距"。第二段要求：评审现在只针对代码施工，PRD/里程碑/图纸除了机器校验还要过一次 agent review，且评审排在机器校验之后。
> 依据：调查 A（12 组反例）、调查 B（追溯现状）见 `docs/M2-EXECUTABILITY-DESIGN.md` §1.1/§1.2；Claude（opus 5-5 / xhigh）评审与取舍见 `docs/M2-DESIGN-REVIEW.md`。
> 追加式记录；本节标题已判定，不要再改。

## P1 交付物与 AC 必须被认领任务真跑

症状来自调查 B 的 D 类与 S4：`traces` 只证明引用存在。实测把某个任务的 step 换成无关测试、`traces` 仍写 AC-59，图纸照样 pass；把 REQ-44 加进 scope 与 traces 而不加任何步骤或交付物，也照样 pass。按 "AC 的 `verify.cmd` 是否出现在认领任务 steps 里" 比对，**10 条 AC 从未被认领任务跑过**。

决定：交付物必须回指它兑现的 REQ/AC，或登记 `infrastructure`；每条 command 型 AC 的 `verify.cmd` 必须出现在认领该 AC 的任务 steps 里，按归一化后的测试/模块集合比对而不是比字面（`unittest` 的目标写法不统一）。轨迹只算证据入口，不算兑现。

## P2 公开码、开关、子命令反向追溯

调查 B 的 A 类：图纸交付了没人要求的能力。T01 的 `--require-checks`、`CHECK_MODULES`、`E_CHECK_MISSING`、`E_REGISTRY_MISMATCH` 在 PRD 全文 0 次出现，而现有字段里没有任何地方让交付物声明"我新增了什么开关/码"。

决定：每个公开错误码、开关、子命令必须被某条 REQ/AC 认领，或在图纸里登记 `infrastructure`（owner、理由、回指），否则拒。存量按棘轮处理——冻结当前基线、只判新增，不允许一次把 80 个码全登记成 `infrastructure` 了事；同一 owner 的 `infrastructure` 条目数设上限，超了拒。Claude 评审也认为一次认领全部存量会把 `infrastructure` 变成橡皮图章（C-5）。

## P3 不可达 AC 在出图与收口是硬门

调查 B 的 E 类：16 条不可达 AC 全是 warning，注册不拦、收口也没有代码；`--strict` 没有消费者；AC-72 自己的 `tests/test_milestone_close.py` 都不存在。

决定：注册 PRD 时仍只报 warning（需求先于实现是常态，REQ-53 已定），但在**出图**与**收口**两处是 block；`--strict` 必须有真实消费者（出图校验与收口检查默认带上），没有消费者即视为该需求未实现。

## P4 里程碑覆盖闭包由计算得出

调查 B 的 F 类：`requirement_milestone` 只给进度表用，没参与任何判定。DRW-0001 的 scope 含 REQ-06（plan 属 M3）仍然 pass；scope 减少没有记录；M1 曾出现"只覆盖 8 条需求的图"却无人拦。

决定：覆盖闭包双向计算，不靠声明——图的 scope 必须是该图 milestone 的 REQ 子集；该 milestone 的每条 REQ 必须被该里程碑内至少一张已注册图的 scope 覆盖；每条 AC 必须被某张图的 `traces.ac_refs` 引用且在同一张图里被某个任务认领。缺一条即 L0 不绿，收口被拒。

## P5 PRD 升版的影响面

调查 B 的 G 类：`changed_refs` 只比 statement、criterion、verify；acceptance 链接、source_refs、glossary、out_of_scope 改了全返回空，图也不失效。

决定：升版必须给出影响面，覆盖 statement、criterion、verify、acceptance 链接、source_refs、glossary、out_of_scope 七类；受影响图按 scope 与变更 REQ/AC 求交标记失效并进复验，不在 scope 内的图不受影响。

## P6 骨架生成器与注册门

operator 要求"生成 PRD、图纸这块全部实现"。原设计把门放在生成期（生成完立刻跑 L1/L2），Claude 指出生成器还不存在、门应挂在注册口（D-3）。

决定：做骨架生成器 `codist.scaffold`，从已注册 PRD 与已确认里程碑表出任务、依赖、交付物与 traces 草稿；门挂在**注册口**——骨架必须通过 `drawing check --stage full --require-checks`（含 L0/L1/L2 与产物闭包）才允许落盘为候选，生成器自己不判绿，只把缺口清单打出来。生成器不生成 PRD 正文。

## P7 评估器：机器通过率与待评审清单

operator 的验收目标是"收口后拿我的需求讨论跑一遍，看纯机器校验和后续手工调整的差距有多大"。Claude 主张删掉评估器、用反例夹具替代（D-1），我不采纳：它是只读跑检查出报告，不生成内容，可以确定性。

决定：做 `codist.evaluate`，输入是已存在的 PRD、图纸、里程碑表与显式基线（不读工作树、不调生成器），输出确定性 JSON——机器通过率、逐条失败、`review.pending[]`（机器判不了、必须留给评审的条目）。它是差距度量工具，不是门禁。operator 追加：报告之后还要接一道 agent review，所以评估器的流程是"机器校验 → 报告 → agent review → 人工授权"三段，`review.pending[]` 就是差距的量化。

## P8 图纸自证一致性

调查 A 的 12 组反例里有一半靠现有字段就能堵住，根因是"只判声明在不在，不判声明与事实一不一致"：`created_by` 改个标签就过（判据只看创建者在闭包）、`created_by="T99"` 只判字符串、`task_accepted` 自证死锁只看 `depends_on`、`prd_registered(PRD-0001, 999)` 不查版本、步骤跑没入口的新命令只判可移植性、`wiring` 声明了没人走也 pass、`e2e.cmd` 与 `invoke` 不一致也 pass。

决定：六条各自独立判——`created_by` 要么是 authority 属主、要么显式 `resolution_by`（Claude C-6：与 REQ-58 的双属主对齐）；`task_accepted(X)` 的 X 在依赖闭包里且不是自己；`prd_registered(PRD,N)` 的 N 必须真实；step 命令必须解析到入口、已声明模块或显式 runner 白名单；wiring 的 from 入口必须被下游步骤走到；`e2e.cmd` 签名必须等于 `invoke`。新规则只对 `@3` 生效，`@2` 只读兼容（Claude C-1：否则 DRW-0002 会被判红、M1 收不了口）。

## P9 锚点内容哈希

调查 B 的 C 类：32/61 条 REQ 由 ≥2 个锚点拼成，最长 41 行正文压成 1 条 REQ；锚点基线只存 verdict 与 target，正文改了但标题没变，判定就永远停在旧的上面——"标题没变"被当成"内容没变"。

决定：基线除 verdict/target 外再存正文摘要与行区间；正文改动即要求重判，对不上时报漂移，不许只看标题。

## P10 产物闭包：先产后用

调查 A 的 01/02/03/04 四类：交付物只判形状，不判"谁生产、谁消费"；步骤调后置任务的符号只匹配 `entrypoint.invoke`；交付物没人消费不报；traces 认领了但没有任何步骤生产它要的能力。

决定：图纸 `@3` 起任务声明 `produces[]`/`consumes[]`，默认从 `declarations`、`authority_of` 与命令派生，派生不出的才显式登记并回指 REQ（Claude D-4 的折中：不引入步骤级字段）。按图建 DAG 判六件事：先产后用、消费在依赖闭包内、产物有人生产、生产有主、被认领的需求有产物兑现、声明依赖与产物依赖不矛盾（不一致先只报 warning）。

## P11 制品评审：机器校验之后再过一遍

operator 第二段：评审现在只针对代码施工；PRD/里程碑/图纸除了机器校验，还要过一次 agent review；评审排在机器校验之后，reviewer 能看到机器结果。理由是机器判不了语义：PRD 机器校验全绿，但评审者可能看出"有 2 条 REQ 应合并"、"有 2 条 REQ 互相矛盾"、"按当前架构这条需求要调整"；里程碑与图纸同理（切分粒度、边界划错、顺序对但划分错）。

operator 随后澄清收据含义：所谓"收据"就是来自会话的授权，**不需要机器强制校验**；授权方式与现状一致——**PRD 每版都要 operator 确认**，不能一次性授权督导随意调整；**里程碑与图纸可以一次性授权督导**，由督导按情况签收并注册。

决定：登记 REQ-72（制品评审，挂 M4，不在 M2 实现）。M2 内只做两件事：把评审侧重与待细化项写进缺口清单；从 PRD rev13 起每次注册前写 `reviews/<ARTIFACT>-rev<n>.md`（机器结果 + 逐条意见 + 结论 + 授权来源），不设 `--receipt`、不绑内容哈希、不做机器校验。评审结论的归宿复用 REQ-57：要么关闭，要么立一条可复核的欠账。

## P12 范围变更账并入 REQ-35

调查 B 的 F 类还发现 scope 减少没有记录：减掉的 REQ 去了哪里、谁批的，全凭口头。原设计单立一条"范围变更账"（REQ-67），Claude 指出 REQ-35 原文已经要求"谁批、增删了什么、减掉的去了哪里"（C-3）。

决定：不新立 REQ，改为把 `removed_refs[]`（ref / 去向 / 批准人 / at）与"旧任务不得继续认领已移出的 REQ"补进 REQ-35，并扩写 AC-52 的判据。

## 不做与暂缓的取舍

- **PRD `capabilities[]` 与 prd `@3`**：暂缓。Claude 主张删掉（AC 的 verify 本身就是能力），我部分采纳——rev13 不升 prd schema，能力靠交付物回指与 `infrastructure` 追溯；等反例夹具跑完一轮再评估要不要这个字段。
- **子句 id（`REQ-x.y`，一条 REQ 一个决定）**：暂缓到 prd `@3`。没有子句 schema 就没法机器判，硬塞进 rev13 会变成不可判的散文。它的语义判断部分（该合/该拆、矛盾、架构不适）由 REQ-72 的 PRD 评审侧重接住。
- **术语使用侧闭环**：暂缓到 M3 及以后（Claude D-5）。rev13 只补术语表缺的词，不新增"定义必须被使用"的判据。
- **步骤级 `produces/consumes`**：不做。任务级够用，步骤级会变成两份事实源。
- **符号/配置类产物**：不做。只登记文件、入口、事件类型与错误码，其余等有真实缺口再加。

## 落点索引

| 锚点 | 落点 |
|---|---|
| P1 | REQ-62 + AC-81 |
| P2 | REQ-63 + AC-82 |
| P3 | REQ-64 + AC-83 |
| P4 | REQ-65 + AC-84 |
| P5 | REQ-66 + AC-85 |
| P6 | REQ-67 + AC-86 |
| P7 | REQ-68 + AC-87 |
| P8 | REQ-69 + AC-88 |
| P9 | REQ-70 + AC-89 |
| P10 | REQ-71 + AC-90 |
| P11 | REQ-72 + AC-91 |
| P12 | REQ-35 + AC-52（扩写） |
