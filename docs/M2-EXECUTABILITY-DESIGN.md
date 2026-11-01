# M2 设计草案：让“PRD → 里程碑 → 图纸”生成出来的任务真的可执行

> 状态：**草案**，等两份调查（图纸可执行性盲区、PRD 追溯与隐形需求）回填证据后再定稿。
> 作者：督导。依据：operator 2026-11-01 指出的症状——“图纸可能无法执行某个任务：依赖前序缺失、PRD 层漏掉的中间层隐形需求、任务顺序、REQ/AC 选取不匹配，最终造成图纸阻塞”。
> 这不是 PRD，也不是图纸；定稿后要落成 reqdiscuss 记录 + PRD rev13 的 REQ/AC。

## 1. 问题（operator 的原话拆成可判现象）

| # | 现象 | 现在靠什么兜 | 兜不住会怎样 |
|---|---|---|---|
| S1 | 任务 A 的步骤要用任务 B 的产物，但 `depends_on` 没写 B | 只有 L1 判 entrypoint 的创建者 | 图纸 pass，施工时才发现缺前置 |
| S2 | 同一任务内步骤顺序错（先用后产） | 无 | 施工中途返工 |
| S3 | 步骤要调用某模块/符号，而它由后置任务创建或接线 | 无 | import 失败/功能缺失 |
| S4 | 任务“认领”了某 REQ/AC，但没有任何步骤真的生产它要的能力 | traces 只证明引用存在 | 需求被账面覆盖、实际没做 |
| S5 | 实现某 REQ 必须引入的中间能力（缓存层、事务边界、入口）没有任何 REQ/AC 认领 | 无 | 图纸只能临时发明，或漏掉 |
| S6 | 任务顺序由人手写 `depends_on` 自证，拓扑不对也不报 | 无 | 顺序错误被“声明”掩盖 |
| S7 | AC 的 verify 指向不存在的模块/测试，只报 warning | `E_AC_UNREACHABLE`（warn） | 验收面悬空 |

## 1.1 调查 A 的实证（2026-11-01）

调查 A 在 `%TEMP%` 构造了 11 个最小反例，全部在 `--stage full --require-checks` 下 **pass / exit 0**（仓库未写）：

| # | 反例 | 盲区 | 位置 |
|---|---|---|---|
| 1 | `01-missing-producer`：entry 任务 T01 跑 T02 才交付的测试 | 交付物只判形状，不判“谁生产、谁消费” | `drawing_task.py:51-97` |
| 2 | `02-later-symbol`：步骤调用后置任务的 authority 符号 | `E_STEP_USES_LATER_ENTRYPOINT` 只匹配 `entrypoint.invoke` 签名 | `drawing_relations.py:97-143` |
| 3 | `11-creator-relabeled`：把 EP-02 的 `created_by` 改成 T01 | 只判“创建者在闭包”，不判“符号真实属主” | `test_drawing_relations.py:106-110` 还明确断言改 created_by 就通过 |
| 4 | `08-unknown-creator`：`created_by="T99"` | schema 只判字符串，关系层只判重复 | `drawing_schema.py:238-245` |
| 5 | `03-unused-deliverable`：交付物无人引用 | 交付物无消费者不报 | `drawing_task.py` |
| 6 | `04/02`：traces 仍写 REQ-43/AC-59，步骤与交付物改成无关内容 | traces 只判 scope 集合覆盖 | `drawing_graph.py:212-264` |
| 7 | `05a-hidden-cycle`：`T01.prerequisite=task_accepted(T02)` + `T02.depends_on=[T01]` 死锁 | 环只看 depends_on；闭包读 prerequisite，两边不一致 | `drawing_graph.py:95-129` / `drawing_relations.py:52-76` |
| 8 | `05b/05c`：`task_accepted(T01)` 自证、`prd_registered(PRD-0001, 999)` | 谓词不查任务先后与 registry 版本 | `checklist.py:231-255` |
| 9 | `06a-wiring-unwalked`：`wiring` 声明了但没有任何步骤走 | wiring 只判端点/形状/authority 覆盖 | `drawing_arch.py:171-270` |
| 10 | `06b-step-without-edge`：步骤跑没有入口/接线的新命令 | 步骤命令只判可移植性 | `drawing_checks.py:157-178` |
| 11 | `07-scope-m2-req`：M1 图里写 REQ-34（属 M2） | 图纸检查不读 `requirement_milestone` | `drawing_graph` / `milestones` |
| 12 | `10-e2e-mismatch`：`EP-01.invoke=check`，`e2e.cmd=follow` | e2e 只判非空+整数 | `drawing_schema.py:80-81` |

**真实图纸也有实例**：`DRW-0002` rev15 的 T01/C-01、C-02 跑 `codist.plan`，T05/C-08 跑 `codist.milestones`，但 `architecture.modules`（18 项）不含这两个模块，也没有对应 authority/wiring，仍然 pass（`drawings/DRW-0002.md:1350、2787`）。

现有规则确实能判的：原始 `step-uses-later-entrypoint` 夹具、`depends_on` 成环、五个 relations 夹具（baseline/重复入口/未就绪里程碑/模块不可达）。所以问题不是“没有规则”，而是**规则只到入口/声明层，没到产物层**。

## 1.2 调查 B 的实证（2026-11-01）

现有追溯只闭合“引用”，不闭合“交付”：

| 类 | 现象 | 证据 |
|---|---|---|
| A | 图纸交付了没人要求的能力 | T01 的 --require-checks / CHECK_MODULES / E_CHECK_MISSING / E_REGISTRY_MISMATCH 在 PRD 全文 0 次出现；没有任何字段让交付物声明“我新增了什么开关/码” |
| B | REQ 的子决定无人交付 | REQ-27 有 4 个子决定（400/15/60、越线例外、代签 capability_ref、集成≤1），代码只落 2 个；E_SCOPE_FROZEN / E_AMEND_OUT_OF_SCOPE / E_REVISION_DROPS_ACCEPTED 在 src/ 0 匹配；codist.drawing amend 不存在 |
| C | 锚点粒度太粗 | 32/61 条 REQ 由 ≥2 个锚点拼成；最长 41 行正文→1 条 REQ；子决定没有 id，图纸/评审引用不到 |
| D | traces 只证引用 | 改 step 为无关测试、traces 仍写 AC-59 → pass；把 REQ-44 加进 scope 与 traces（不加任何步骤/交付）→ pass；按“AC verify.cmd 是否出现在认领任务 steps”比对，**10 条 AC 从未被认领任务跑过** |
| E | 不可达 AC 只是 warning | 16 条全部 warning，注册不拦、收口无代码；--strict 无消费者；AC-72 自己的 	ests/test_milestone_close.py 不存在 |
| F | 里程碑覆盖无判定 | 
equirement_milestone 只给进度表用；DRW-0001 的 scope 含 REQ-06（plan 属 M3）仍 pass；scope 减少无记录 |
| G | PRD 升版检不出语义变 | changed_refs 只比 statement/criterion/verify；acceptance 链接、source_refs、glossary、out_of_scope 改了全返回空；图不失效 |

**结论**：全绿只能排除“漏写引用”，不能排除“任务没实现 AC / 图纸自行发明能力 / 能力无人交付”。

## 3.6 根治模型：双向追溯图

一条决定要能被机器从两头夹住：

``
PRD 子句 (REQ-x.y)  →  AC  →  能力(capability)  →  deliverable  →  code symbol / test  →  证据命令
        ↑                                                                                    |
        └──────────────────────── 反向：每个码/开关/子命令/交付物必须回指某个子句 ─────────────┘
``

- **向下**：每个子句至少一条 AC；每条 AC 至少一个 deliverable/能力；每个能力至少一个 code symbol 或测试。
- **向上**：每个公开码/开关/子命令/交付物必须回指某个子句；无主者必须显式登记 `infrastructure`（带 owner/理由）。
- **里程碑层**：`milestone.req_refs` 与图 `scope` 双向覆盖；L0 由计算得出，不靠声明。
- **变化层**：PRD 子句/AC/scope 的任何变化进入 `changed_refs`，受影响图纸标记失效并复验。

## 2. 根因

现有检查是**语法/引用层**的：字段齐、id 存在、引用能解析、入口创建者在依赖闭包内、干跑记录有处置。
它们都不回答一个语义问题：**“这张图的步骤，按图自己的声明，能不能被顺序执行出来？”**

要回答它，图纸必须给出“**步骤吃什么、产什么**”的机器可读事实；现在没有这个事实，所以只能靠 `depends_on` 自证、靠 `traces` 声称。

## 3. 设计：能力图（capability graph）

### 3.1 三个新概念

1. **产物（artifact）**：文件、符号（`module#attr`）、入口（EP）、事件类型、配置项——任何“被生产出来、后面能被消费”的东西。
2. **任务契约**：每个任务声明 `produces[]` 与 `consumes[]`（在步骤粒度可选细化）。
3. **能力（capability）**：`produces` 的每一项必须回指 REQ/AC（“这条需求需要这个产物”）；无法回指的中间产物必须显式登记为 `infrastructure`，并写理由与所有者。

### 3.2 判定（新增一层，暂称 L1.5）

对整张图建 DAG：

- **顺序**：消费必须发生在生产之后——同任务内按步骤序号，跨任务按依赖闭包；违反 → `E_STEP_CONSUMES_BEFORE_PRODUCE`。
- **闭包**：某任务消费的产物，生产者必须在它的依赖闭包里（`depends_on` + `task_accepted` 传递）；否则 → `E_CONSUME_OUTSIDE_DEPENDENCY`。
- **无人生产**：消费的产物没有任何任务 `produces` → `E_ARTIFACT_UNPRODUCED`。
- **无主生产**：`produces` 里既没有 REQ/AC 回指、也没登记 `infrastructure` → `E_ARTIFACT_UNTRACED`。
- **需求未兑现**：某 REQ/AC 被 traces 认领，但其对应产物没有出现在任何 `produces` → `E_TRACE_WITHOUT_ARTIFACT`。
- **顺序自证**：`depends_on` 与产物依赖不一致（声明了依赖但没有消费关系，或有消费但没声明依赖）→ warning `W_ORDER_DECLARED_ONLY`（先报不拒）。
- **产物无人消费**：`produces` 的产物没有任何消费者、也不是最终验收产物 → warning `W_ARTIFACT_UNUSED`。

### 3.3 PRD 侧：能力清单

- PRD 增加 `capabilities[]`（或复用 `constraints` 的等价物）：每条 = 能力 id、说明、回指的 REQ、可观察的验收面（AC）。
- 每条 AC 的 verify 必须落到一个能力（命令/文件/manual 指向的产物），否则 `E_AC_WITHOUT_CAPABILITY`（block 或 warn 待定）。
- 图纸任务的 `produces` 只能引用 PRD 已声明的能力，或登记 `infrastructure`；这样 S5（隐形中间需求）在出图时就被逼出来，而不是施工时才发现。

### 3.4 生成期强制

`codist.scaffold`（D 包）生成图纸骨架后，立刻跑：
`drawing check --require-checks`（含 L1/L2）+ 新增 L1.5；
任一条不过 → 不落盘为候选，输出缺口清单。

## 3.5 分两阶段落地（重要）

调查 A 证明：12 个反例里有一半**不需要新 schema** 就能堵住，其余才需要产物清单。

### 阶段 1：收紧现有数据的判定（不加字段、不起新 schema）

| 判定 | 抓到的反例 | 规则 |
|---|---|---|
| created_by 必须是本图任务，且 wiring.to 的 authority 属主 == created_by | 08 未知创建者、11 改标签 | 新码 `E_ENTRY_CREATOR_UNKNOWN` / `E_ENTRY_CREATOR_NOT_AUTHORITY` |
| 	ask_accepted(X) 的 X 必须在 depends_on 闭包里、且不能是自己；把 prerequisite 边纳入无环/入口判定 | 05a 隐藏环、05b 自证 | 扩 `E_PREREQUISITE_UNKNOWN`/`E_DEPENDS_CYCLE` |
| prd_registered(PRD, N) 的 N 必须等于 `block.prd.rev` 或 registry 里存在 | 05c 假版本 | 扩 `E_PREREQUISITE_UNKNOWN` |
| 每条 step 的 `run.cmd` 签名必须落在 entrypoint.invoke / 已声明模块 path_prefix / 显式 runner 白名单里 | 06b、DRW-0002 的 plan/milestones | `E_STEP_CMD_UNRESOLVED` |
| 每条 wiring 的 `from` 入口 invoke 必须出现在创建者下游某任务的 step 里 | 06a 边没人走 | `E_WIRING_UNWALKED` |
| `entrypoint.e2e.cmd` 签名必须等于 `invoke` | 10 e2e 不证明入口 | `E_E2E_MISMATCH` |
| scope 的 REQ 必须属于 `docs/plan.milestones.json` 里该 milestone 的 REQ 集 | 07 跨里程碑 | `E_SCOPE_MILESTONE_MISMATCH` |

这七条能把 A 的 01/02/05/06/07/08/10/11 里“靠声明与真实属主不一致”那批堵住；代价是旧图（DRW-0001/0002）可能需要一次豁免或重签。

### 阶段 2：产物/能力模型（drawing @3 + prd @3）

- 任务级 `produces[]` / `consumes[]`；步骤可选 `produces/consumes`。
- DAG 判定：先产后用、依赖闭包、无人生产、无主生产、需求未兑现、顺序自证（warning）。
- PRD `capabilities[]`；AC 落到能力；图纸 produces 引用能力或登记 `infrastructure`。
- 这一层才真正覆盖 01/02/04 这类“产物不存在或没人生产”的语义。

阶段 1 可以先作为 M2 的独立任务落地（不动 schema），阶段 2 再升版；这样不会把所有风险堆在一次 schema 变更里。

## 4. 新需求候选（PRD rev13 用，编号以注册时为准）

| 候选 | 需求 | 治哪类 | 验收（草案） |
|---|---|---|---|
| REQ-62 | **原子子句**：每条 REQ 拆成带 id 的子句（REQ-x.y），每条子句至少一条 AC；AC 必须回指子句 | B/C | `tests.test_requirement_clauses` |
| REQ-63 | **能力与交付物追溯**：deliverable 必须声明 `req_refs` / `capability_ref`；每条 command AC 的 verify.cmd 必须出现在认领任务的 steps（或 expected）里 | A/D | `tests.test_deliverable_trace` |
| REQ-64 | **代码能力反向追溯**：每个公开错误码/开关/子命令必须被某条 REQ/AC 认领，或登记 `infrastructure`（owner+理由），否则拒 | A | `tests.test_code_capability_trace` |
| REQ-65 | **严格门**：不可达 AC 在生成期与收口检查里是 block（PRD 注册仍可 warn）；`--strict` 必须有消费者 | E | `tests.test_strict_gate` |
| REQ-66 | **里程碑覆盖闭包（L0）**：图 scope ⊆ 该图 milestone 的 REQ 集；milestone 的每条 REQ 被该里程碑内某图 scope 覆盖；双向计算，不靠声明 | F | `tests.test_milestone_l0` |
| REQ-67 | **范围变更账**：scope 删除必须写 `removed_refs[]`（ref/去向/批准人/at），否则拒；旧任务不得继续认领已移出的 REQ | F | `tests.test_scope_change_log` |
| REQ-68 | **升版影响面**：`changed_refs` 覆盖 acceptance 链接、source_refs、glossary、out_of_scope；受影响的图标记失效并进复验 | G | `tests.test_prd_revision_impact` |
| REQ-69 | **生成期强制**：PRD/里程碑/图纸骨架必须过 L0/L1/L2/L1.5 + 追溯闸才允许作为候选 | 全部 | `tests.test_scaffold_gate` |
| REQ-70 | **评估器**：对一份需求讨论跑完整链路，输出机器通过率与人工待补清单（JSON） | 验证目标 | `tests.test_evaluate` |
| REQ-71 | **图纸自证一致性**：`created_by` 必须等于 authority 属主；`task_accepted` 必须在依赖闭包且不自证；`prd_registered` 版本必须真实；step 命令必须解析到入口/已声明模块/显式 runner；wiring 边必须被下游步骤走到；`e2e.cmd` 必须等于 `invoke` | A 的 12 反例里的一半 | `tests.test_drawing_selfproof` |
| REQ-72 | **锚点内容哈希**：锚点基线除 verdict/target 外存正文摘要与行区间；正文改动即要求重判，标题不变不再等于内容不变 | C/G | `tests.test_anchor_digest` |
| REQ-73 | **术语使用侧闭环**：每个 glossary 术语至少被一条 REQ/AC 使用；术语定义变更必须升 revision；未使用术语与未定义用法都报 | 需求讨论面 | `tests.test_glossary_closure` |

**交付拆分建议**（M2 单张图放不下 18 条 REQ）：

- **DRW-0003（M2-1）**：REQ-56 收口器 + REQ-65 严格门 + REQ-66 L0 + REQ-71 图纸自证 + `docs/closure`/收据属主 + `check_manual` 接线。目标：给 M1 补 `milestone.closed`。
- **DRW-0004（M2-2）**：REQ-62/63/64/67/68 追溯与变更账（多数只需 PRD/图纸数据）。
- **DRW-0005（M2-3）**：REQ-69/70 生成器与评估器 + drawing `@3` / prd `@3` 的能力模型（REQ-63 的产物部分）。

这样每张图都能独立验收，不会把 schema 变更和收口器绑死在一起。
## 5. Schema 影响

- `drawing` 从 `@2` 升 `@3`：任务新增 `produces[]`/`consumes[]`，产物条目 `{kind, ref, note?}`；旧图 `@2` 只读兼容（不判 L1.5，登记豁免）。
- `prd` 从 `@2` 升 `@3`：新增 `capabilities[]`；旧 PRD（rev1–rev12）不回溯，rev13 起生效。

## 6. 迁移与风险

- 现有 DRW-0001/0002 是 `@2`，不强制回填；但 M2 新图必须 `@3`，否则 L1.5 没有输入。
- “产物清单”是新增事实源，会有“声明了但实际没用”的漂移风险 → 用 `W_ARTIFACT_UNUSED` 和评估器暴露，不假装精确。
- L1.5 只能证明“按声明可执行”，不能证明“实现正确”；那仍是评审的活。

## 7. 待调查回填

- 调查 A（图纸可执行性盲区）：现有判定的准确清单 + 每种失败模式的最小反例。
- 调查 B（PRD 追溯与隐形需求）：现有追溯能到哪、漏在哪、哪些判据只需 PRD 内数据。

两份调查回来后，本文 §1 的每条症状会补上复现证据，§3 的码表会与现有 `E_*` 去重，再定稿成 reqdiscuss 记录 + PRD rev13。
