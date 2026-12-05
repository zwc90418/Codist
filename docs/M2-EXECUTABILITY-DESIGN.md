# M2 设计（v2）：让"PRD → 里程碑 → 图纸"生成出来的任务真的可执行

> 状态：**v2 定稿待认**。v1 经 Claude（opus 5-5 / xhigh）评审，采纳 C-1…C-9（见 `docs/M2-DESIGN-REVIEW.md`），D-1…D-4 按我的判断保留或折中；operator 2026-11-01 追加"制品评审"（§3.7）。
> 依据：operator 指出的症状——"图纸可能无法执行某个任务：依赖前序缺失、PRD 层漏掉的中间层隐形需求、任务顺序、REQ/AC 选取不匹配，最终造成图纸阻塞"。
> 这不是 PRD，也不是图纸；定稿后落成 reqdiscuss 记录 + PRD rev13 的 REQ/AC。

## 1. 问题（operator 的原话拆成可判现象）

| # | 现象 | 现在靠什么兜 | 兜不住会怎样 |
|---|---|---|---|
| S1 | 任务 A 的步骤要用任务 B 的产物，但 `depends_on` 没写 B | 只有 L1 判 entrypoint 的创建者 | 图纸 pass，施工时才发现缺前置 |
| S2 | 同一任务内步骤顺序错（先用后产） | 无 | 施工中途返工 |
| S3 | 步骤要调用某模块/符号，而它由后置任务创建或接线 | 无 | import 失败/功能缺失 |
| S4 | 任务"认领"了某 REQ/AC，但没有任何步骤真的生产它要的能力 | traces 只证明引用存在 | 需求被账面覆盖、实际没做 |
| S5 | 实现某 REQ 必须引入的中间能力（缓存层、事务边界、入口）没有任何 REQ/AC 认领 | 无 | 图纸只能临时发明，或漏掉 |
| S6 | 任务顺序由人手写 `depends_on` 自证，拓扑不对也不报 | 无 | 顺序错误被"声明"掩盖 |
| S7 | AC 的 verify 指向不存在的模块/测试，只报 warning | `E_AC_UNREACHABLE`（warn） | 验收面悬空 |

## 1.1 调查 A 的实证（2026-11-01）

调查 A 在 `%TEMP%` 构造了 12 组（13 个最小目录）反例，全部在 `--stage full --require-checks` 下 **pass / exit 0**（仓库未写）：

| # | 反例 | 盲区 | 位置 |
|---|---|---|---|
| 1 | `01-missing-producer`：entry 任务 T01 跑 T02 才交付的测试 | 交付物只判形状，不判"谁生产、谁消费" | `drawing_task.py:51-97` |
| 2 | `02-later-symbol`：步骤调用后置任务的 authority 符号 | `E_STEP_USES_LATER_ENTRYPOINT` 只匹配 `entrypoint.invoke` 签名 | `drawing_relations.py:97-143` |
| 3 | `11-creator-relabeled`：把 EP-02 的 `created_by` 改成 T01 | 只判"创建者在闭包"，不判"符号真实属主" | `test_drawing_relations.py:106-110` 还明确断言改 created_by 就通过 |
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

现有规则确实能判的：原始 `step-uses-later-entrypoint` 夹具、`depends_on` 成环、五个 relations 夹具（baseline/重复入口/未就绪里程碑/模块不可达）。所以问题不是"没有规则"，而是**规则只到入口/声明层，没到产物层**。

## 1.2 调查 B 的实证（2026-11-01）

现有追溯只闭合"引用"，不闭合"交付"：

| 类 | 现象 | 证据 |
|---|---|---|
| A | 图纸交付了没人要求的能力 | T01 的 `--require-checks` / `CHECK_MODULES` / `E_CHECK_MISSING` / `E_REGISTRY_MISMATCH` 在 PRD 全文 0 次出现；没有任何字段让交付物声明"我新增了什么开关/码" |
| B | REQ 的子决定无人交付 | REQ-27 有 4 个子决定（400/15/60、越线例外、代签 `capability_ref`、集成≤1），代码只落 2 个；`E_SCOPE_FROZEN` / `E_AMEND_OUT_OF_SCOPE` / `E_REVISION_DROPS_ACCEPTED` 在 `src/` 0 匹配；`codist.drawing amend` 不存在 |
| C | 锚点粒度太粗 | 32/61 条 REQ 由 ≥2 个锚点拼成；最长 41 行正文→1 条 REQ；子决定没有 id，图纸/评审引用不到 |
| D | traces 只证引用 | 改 step 为无关测试、traces 仍写 AC-59 → pass；把 REQ-44 加进 scope 与 traces（不加任何步骤/交付）→ pass；按"AC verify.cmd 是否出现在认领任务 steps"比对，**10 条 AC 从未被认领任务跑过** |
| E | 不可达 AC 只是 warning | 16 条全部 warning，注册不拦、收口无代码；`--strict` 无消费者；AC-72 自己的 `tests/test_milestone_close.py` 不存在 |
| F | 里程碑覆盖无判定 | `requirement_milestone` 只给进度表用；DRW-0001 的 scope 含 REQ-06（plan 属 M3）仍 pass；scope 减少无记录 |
| G | PRD 升版检不出语义变 | `changed_refs` 只比 statement/criterion/verify；acceptance 链接、source_refs、glossary、out_of_scope 改了全返回空；图不失效 |

**结论**：全绿只能排除"漏写引用"，不能排除"任务没实现 AC / 图纸自行发明能力 / 能力无人交付"。

## 2. 根因

现有检查是**语法/引用层**的：字段齐、id 存在、引用能解析、入口创建者在依赖闭包内、干跑记录有处置。
它们都不回答一个语义问题：**"这张图的步骤，按图自己的声明，能不能被顺序执行出来？"**

要回答它，图纸必须给出"**步骤吃什么、产什么**"的机器可读事实；现在没有这个事实，所以只能靠 `depends_on` 自证、靠 `traces` 声称。

## 3. 设计：能力图（capability graph）

### 3.1 三个新概念

1. **产物（artifact）**：文件、符号（`module#attr`）、入口（EP）、事件类型、配置项——任何"被生产出来、后面能被消费"的东西。
2. **任务契约**：每个任务声明 `produces[]` 与 `consumes[]`（任务级；步骤级**不**新增字段，见 §3.4）。**§3.8.1 已修订为交付物级**，以交付物为粒度判“哪个产物无人消费”。
3. **能力（capability）**：`produces` 的每一项必须回指 REQ/AC（"这条需求需要这个产物"）；无法回指的中间产物必须显式登记为 `infrastructure`，并写理由与所有者。

### 3.2 判定（新增一层，暂称 L1.5）

对整张图建 DAG：

- **顺序**：消费必须发生在生产之后——同任务内按步骤序号，跨任务按依赖闭包；违反 → `E_STEP_CONSUMES_BEFORE_PRODUCE`。
- **闭包**：某任务消费的产物，生产者必须在它的依赖闭包里（`depends_on` + `task_accepted` 传递）；否则 → `E_CONSUME_OUTSIDE_DEPENDENCY`。
- **无人生产**：消费的产物没有任何任务 `produces` → `E_ARTIFACT_UNPRODUCED`。
- **无主生产**：`produces` 里既没有 REQ/AC 回指、也没登记 `infrastructure` → `E_ARTIFACT_UNTRACED`（**不单独实现**；由 `E_DELIVERABLE_NO_REQ` 承担，见 §3.8.3）。
- **需求未兑现**：某 REQ/AC 被 traces 认领，但其对应产物没有出现在任何 `produces` → `E_TRACE_WITHOUT_ARTIFACT`。
- **顺序自证**：`depends_on` 与产物依赖不一致（声明了依赖但没有消费关系，或有消费但没声明依赖）→ warning `W_ORDER_DECLARED_ONLY`（先报不拒；**只判消费关系缺失的方向**，见 §3.8.5）。
- **产物无人消费**：`produces` 的产物没有任何消费者、也不是最终验收产物 → warning `W_ARTIFACT_UNUSED`（**§3.8.3 修订为 block `E_ARTIFACT_UNUSED`**，03 反例必须被拒）。

### 3.3 PRD 侧：不新增 `capabilities[]`

D-2 折中（Claude 主张删、我主张留一半）：

- rev13 **不升 prd `@3`**，PRD 不新增 `capabilities[]`。
- "实现这条 REQ 需要哪些中间产物"写进**交付物声明**（REQ-62）与**图纸的 `infrastructure` 登记**（REQ-63），两者都必须回指 REQ/AC。
- 机器判不了"这条需求该不该拆成两条"（Claude 与 operator 都指出的语义判断），交给 §3.7 的制品评审。
- 等反例夹具跑完一轮，再决定是否值得为 `capabilities[]` 升 prd `@3`。**这条不写"以后一定要做"。**

### 3.4 生成器与注册门（D-3 修订）

- `codist.scaffold`（原 D 包）仍是 M2 交付物：输入已注册 PRD + 里程碑表，输出图纸骨架（任务/依赖/交付物/traces 草稿）。
- **门的位置在注册口，不在生成期**：骨架落盘前必须过 `drawing check --stage full --require-checks`（含 L1/L2/L1.5）；生成器自己**不**判 L1/L2 绿——它只负责把缺口清单打给操作员。
- 骨架不落盘为"候选"就不算交付；生成器不生成 PRD 正文，只生成图纸。

### 3.5 落地顺序（三张图，一张只收口）

调查 A 证明：12 组反例里有一半**不需要新 schema** 就能堵住，其余才需要产物清单。

| 阶段 | 图 | 版本 | 内容 |
|---|---|---|---|
| 收口 | **DRW-0003** | `@2`（钉 rev12） | 纯收口器：REQ-56 + `task.accepted` 最小事实 + `docs/closure`/收据属主 + `check_manual` 接线 + 落盘 plan 校验 |
| 严判 | **DRW-0004** | `@3` | 自证与严判（阶段 1 的七条 + REQ-58/63/65/66/71/72 + 12 组夹具） |
| 治理 | **DRW-0005** | `@3` | 变更治理与追溯（REQ-34/35/36/38/39/68 + 生成器 + 评估器） |

阶段 1 的七条判定（`@3` 才生效，`@2` 只读兼容，见 C-1）：

| 判定 | 抓到的反例 | 规则 |
|---|---|---|
| `created_by` 必须是本图任务，且 `wiring.to` 的 authority 属主 == `created_by`（或显式 `resolution_by`，见 C-6） | 08 未知创建者、11 改标签 | 新码 `E_ENTRY_CREATOR_UNKNOWN` / `E_ENTRY_CREATOR_NOT_AUTHORITY` |
| `task_accepted(X)` 的 X 必须在 `depends_on` 闭包里、且不能是自己；把 prerequisite 边纳入无环/入口判定 | 05a 隐藏环、05b 自证 | 扩 `E_PREREQUISITE_UNKNOWN` / `E_DEPENDS_CYCLE` |
| `prd_registered(PRD, N)` 的 N 必须等于 `block.prd.rev` 或 registry 里存在 | 05c 假版本 | 扩 `E_PREREQUISITE_UNKNOWN` |
| 每条 step 的 `run.cmd` 必须解析到 `entrypoint.invoke` / 已声明模块 `path_prefix` / 显式 runner 白名单 | 06b、DRW-0002 的 plan/milestones | `E_STEP_CMD_UNRESOLVED` |
| 每条 wiring 的 `from` 入口 invoke 必须出现在创建者下游某任务的 step 里 | 06a 边没人走 | `E_WIRING_UNWALKED` |
| `entrypoint.e2e.cmd` 签名必须等于 `invoke` | 10 e2e 不证明入口 | `E_E2E_MISMATCH` |
| scope 的 REQ 必须属于 `docs/plan.milestones.json` 里该 milestone 的 REQ 集 | 07 跨里程碑 | `E_SCOPE_MILESTONE_MISMATCH` |

阶段 2（产物/能力模型，`@3`）：**交付物级** `produces[]` / `consumes[]`（§3.8.1 修订；D-4 折中：默认从 `declarations`/`authority_of`/`run.cmd` 派生，派生不出的才允许显式登记）；DAG 判定同 §3.2；这一层才真正覆盖 01/02/04 这类"产物不存在或没人生产"的语义。

### 3.6 根治模型：双向追溯图

一条决定要能被机器从两头夹住：

```
PRD 子句/REQ  →  AC  →  交付物  →  code symbol / test  →  证据命令
      ↑                                                      |
      └────────── 反向：每个码/开关/子命令/交付物必须回指某条 REQ ─────┘
```

- **向下**：每条 AC 至少一个交付物；每个交付物至少一个 code symbol 或测试。
- **向上**：每个公开码/开关/子命令/交付物必须回指某条 REQ；无主者必须显式登记 `infrastructure`（带 owner/理由），棘轮只判新增（C-5）。
- **里程碑层**：`requirement_milestone` 与图 `scope` 双向覆盖；L0 由计算得出，不靠声明。
- **变化层**：REQ/AC/scope 的任何变化进入 `changed_refs`，受影响图纸标记失效并复验。

## 3.7 制品评审（operator 2026-11-01 追加）

现在的"评审"只针对**代码施工**（`reviews/<id>/review.jsonl`，REQ-12…19）。operator 要求：**PRD、里程碑、图纸的注册也必须过评审**，且评审排在机器校验之后。

### 3.7.1 要加的、不加的

operator 2026-11-01 澄清：收据就是**会话里的授权**，不需要机器强制校验。所以：

- **要加的只有一道工序**：PRD/里程碑/图纸在机器校验之后过一次 agent review，评审者看得到机器校验结果。
- **不加的**：不新建"收据"对象、不加 `--receipt` 参数、不把授权绑到内容哈希、不做任何机器校验。"收据"= 机器校验结果 + 评审结论 + 授权来源三样放在一处（评审记录里），**靠人读与会话授权**，不是门禁对象。
- **授权方式与现状完全一致，REQ-72 不改它**：
  - **PRD**：每一版都要 operator 明确确认（`confirmation` 块），不能一次性授权督导代签、不能由督导随意调整；
  - **里程碑与图纸**：operator 可以一次性委派督导，由督导按情况签收确认并注册（图纸 `confirmation.by = supervisor` 需带 `capability_ref`，REQ-27/REQ-38 已定）。

### 3.7.2 顺序：评审看得到机器结果

机器校验必须先跑完并把结果交给评审者；评审者**不是**在盲评。典型判据（operator 举的例子）：

- PRD 机器校验全绿，但评审者判断"有 2 条 REQ 应合并为一条"、"有 2 条 REQ 互相矛盾需要澄清"、"按当前架构这条需求需要调整"。
- 里程碑机器校验全绿，但评审者判断"这个里程碑切得太碎/跨了不该跨的依赖"。
- 图纸机器校验全绿，但评审者判断"任务顺序对但边界划错"。

这些是**机器判不了的语义判断**，正是评审要接住的。

### 3.7.3 分制品侧重（先记方向，细化留到实现时）

| 制品 | 机器管 | 评审侧重 |
|---|---|---|
| PRD | 结构、闭集、锚点、AC 可达、追溯 | 需求原子性（该合/该拆）、矛盾、与已确认架构是否冲突、验收面是否真能证明需求 |
| 里程碑 | 依赖/起点终点/REQ 映射格式 | 切分粒度、覆盖是否漏、顺序是否可行 |
| 图纸 | L0/L1/L2/L1.5、关系、自证 | 任务边界划分、顺序合理性、交付物是否真能产出、风险与回滚 |

### 3.7.4 现在怎么执行（没有工具，靠纪律）

评审工具不属于 M2。**立即生效**的做法（PRD rev13、DRW-0002 rev16、DRW-0003/0004/0005 适用）：

- 督导（我）充当 reviewer：跑机器校验 → 把结果与结论写进评审记录 → 逐条给意见（该合/该拆、矛盾、架构冲突、边界划错）→ 结论（通过 / 附条件通过 / 驳回）。
- 记录位置：`reviews/<ARTIFACT>-rev<n>.md`（如 `reviews/PRD-0001.rev13.md`、`reviews/DRW-0003.rev1.md`）；这是约定，不设校验器。
- **PRD**：我把 rev13 的差异清单发 operator，拿到确认后才注册；确认原话记进评审记录。
- **里程碑/图纸**：按现有委派，督导签收并注册，评审记录随注册一起入库。
- 不引入"收据文件模板"或哈希绑定；记录写清三样即可：机器校验跑了什么、评审意见是什么、授权来自哪句会话。

### 3.7.5 与评估器的关系

评估器（REQ-68）的流程因此变成三段，而不是两段：

`机器校验 → 出报告（含"待评审清单"） → agent review → 人工授权`

报告里必须留出 `review.pending[]`：机器判不了、必须人/agent 判的条目（REQ 合并、矛盾、架构冲突）。评估器的"差距度量"就是这一段的量化：机器能自动判多少、必须留给评审多少。

### 3.7.6 归属：REQ-72，挂 M4，不在 M2 实现

- 新需求 REQ-72（制品评审）进 PRD rev13，`requirement_milestone` 记 M4。M4 的 `to_state` 拟扩成"……且 PRD/里程碑/图纸注册前过一次制品评审（机器校验在前，评审看得到结果）"。
- M2 只做两件事：（a）在 `docs/M2-INPUT-GAPS.md` 与本节留下细化清单；（b）从本轮起按 §3.7.4 实践，给 M4 留样板。
- 实现 REQ-72 时必须定稿：评审者通道与模型、按制品分组的检查清单、评审结论的归宿（复用 REQ-57 的"关闭或立欠账"）、与 `confirmation` 块的关系、驳回后的处置（改产物 / operator.override）。**现在不展开。**

## 3.8 产物闭包的落地口径（2026-11-03 修订）

REQ-71 的实现落在 `src/codist/drawing_artifact.py`，夹具见
`tests/fixtures/executability/01-missing-producer.json` 与
`03-unused-deliverable.json`，收据见 `tests/test_artifact_closure.py`。本节记录与
§3.1 / §3.2 / §6 的差异，以及为了不误报而划的边界。

### 3.8.1 产物声明放在交付物上，不放任务级

§3.1 设想的是任务级 `produces[]` / `consumes[]`；落地改成**交付物级**：

- `deliverables[].produces[]`：`{kind, ref, step?}`，`kind` 闭集为
  `symbol | module | entrypoint | command | error_code | test`，`ref` 非空，
  `step` 可选，必须是本任务某个 `step.run.id`。
- `deliverables[].consumes[]`：`{kind, ref}`。
- `deliverables[].not_consumed{owner, reason}`：只用于显式豁免“该交付物的产物没有
  消费者”，owner / reason 都必须非空。
- `architecture.entrypoints[].consumes[]`：`{kind, ref}`。

理由：产物无人消费（03）必须精确到“某个交付物生产的某个产物”，任务级声明只能
证明任务整体有产出，判不了是哪一个交付物没人用；而交付物本来就是 REQ-62 的追溯
单位，产物回指与需求回指落在同一对象上，避免再发明一套 task 级契约。这个修订也
意味着 §6 里“任务新增 `produces[]`/`consumes[]`”应读作“任务下的交付物新增”；
`@3` 的产物字段**不进** `DECLARATION_KEYS`（`declarations.py` 的 21 键闭集不动）。

### 3.8.2 生产者与消费者索引

生产者：

- 显式 `deliverables[].produces`（唯一参与“产物无人消费”判定的来源）；
- 隐式：每个入口生产 `{kind:"entrypoint", ref:EP-xx}`，生产者是 `created_by`；
- 隐式：每个任务的 `declarations.authority_of` 符号生产
  `{kind:"symbol", ref:模块#符号}` 与 `{kind:"module", ref:模块id}`，生产者是该任务；
- 隐式生产者只回答“这个消费找不找得到生产者”，**不参与** unused 判定——否则每个
  入口、每个 authority 符号都会被报成无人消费。

消费者：

- 显式 `deliverables[].consumes` / `entrypoints[].consumes` **永远参与**，所以能报
  “无人生产”（`E_ARTIFACT_UNPRODUCED`）；
- 步骤派生：`unittest` 的每个非选项测试目标 → `{kind:"test", ref:目标}`；
  `-m 模块 ...` → `{kind:"module", ref:模块}`；两者都额外派生
  `{kind:"command", ref:归一化命令}`（复用 `drawing_selfproof.command_key`，去掉
  `{python} -m` 与可选段 `[...]`）；
- **关键边界**：派生消费只在图里已存在同名生产者时才参与依赖/顺序判定。否则
  现有 12 组夹具里“步骤跑了一个普通测试”会被全部误报成“消费了无人生产的产物”；
  显式 `consumes` 不受此限制。

### 3.8.3 六条判定与两条 warning

| 码 | severity | 判据 |
|---|---|---|
| `E_ARTIFACT_UNPRODUCED` | block | 显式消费的产物没有任何生产者 |
| `E_CONSUME_OUTSIDE_DEPENDENCY` | block | 生产者不在消费者的 `depends_on` 闭包（含自己）里；01 命中 |
| `E_STEP_CONSUMES_BEFORE_PRODUCE` | block | 同一任务自证缺少 `produces[].step` 的先后证据 |
| `E_ARTIFACT_UNUSED` | block | 显式 `produces` 的产物没有任何显式/派生/入口消费者，且没有有效豁免 |
| `E_TRACE_WITHOUT_ARTIFACT` | block | 声明了显式 `produces` 的任务，`traces.req_refs` 的每条 REQ 都要被某个“带 produces 且 req_refs 回指它”的交付物认领 |
| `W_ARTIFACT_UNUSED_EXEMPT` | warn | 有效 `not_consumed` 豁免生效时发一条，message 带 owner 与 reason |
| `W_ORDER_DECLARED_ONLY` | warn | 声明了产物字段的任务，`depends_on` 的边没有对应产物消费关系 |

两处与 §3.2 原文不同，都是本轮任务书要求的设计修订：

1. **`E_ARTIFACT_UNUSED` 从 warning 升级为 block**。§3.2 原写
   `W_ARTIFACT_UNUSED`（“先报不拒”），但 03 反例必须被拒，否则“交付物无人消费”
   仍然只是账面提示。warning 只剩“显式豁免”与“顺序只靠声明”两类。
2. **`E_ARTIFACT_UNTRACED` 不单独实现**。§3.2 的“产物无主”由现有
   `E_DELIVERABLE_NO_REQ` 承担：交付物必须有 `req_refs` 或
   `infrastructure{owner,reason}`，而 `produces` 属于该交付物；同一事实不报两次。
   映射写在这里，避免下轮误以为漏了一条码。

### 3.8.4 同一任务自证不许默认合法

“同一任务先写测试后实现”不能靠沉默放行，必须有可判据：

- 派生步骤消费本任务产物：只有存在 `produces[].step`，且其 `steps[].n`
  **严格小于**消费步骤的 n，才算“先产后用”。同一步既生产又消费不算证据。
- 显式 `deliverables[].consumes` 指向本任务自己的产物：交付物级消费发生在全部步骤
  之后，但仍要求该产物有 `produces[].step` 证据；没有就报
  `E_STEP_CONSUMES_BEFORE_PRODUCE`，message 点明“同一任务自证”。
- 只有隐式生产者（authority / 入口 / 模块）而没有 step 证据时，同样不算。
- 多生产者时逐个候选判定，**必须存在一个可用的生产者**：闭包内的其他任务生产者，
  或本任务带合规 step 证据的生产者。所有候选都不合格才报，且每个消费事实只报一条：
  若有闭包外的其他任务生产者 → `E_CONSUME_OUTSIDE_DEPENDENCY`；否则（只有本任务但
  没有合规 step 证据）→ `E_STEP_CONSUMES_BEFORE_PRODUCE`。不许因为“本任务也生产”
  就跳过外部依赖，也不许因为“外部也生产”就跳过同任务自证。

### 3.8.5 不误报的边界与已知欠账

- `E_TRACE_WITHOUT_ARTIFACT` 只判“声明了显式 `produces`”的任务；存量 `@3` 夹具
  没有这个字段，不因缺产物被追责（否则会给旧图制造噪音）。
- `W_ORDER_DECLARED_ONLY` 只判声明了 `produces` / `consumes` 的任务，且只判
  “有 `depends_on` 边、没有消费背书”这个方向；“有消费、没依赖”由
  `E_CONSUME_OUTSIDE_DEPENDENCY` 负责，不重复报。
- 隐式 `module` 生产者的 ref 是**模块 id**（authority 符号的 `模块id#符号` 左半），
  不是 `-m codist.xxx` 的命令模块名；两者目前不做 path_prefix 映射，派生模块消费
  常常匹配不到隐式模块生产者。这是已知欠账（`docs/TODO.md`）。
- 同一产物有多个显式生产者时，只要求“有一个生产者在闭包里 / 有一个更早的 step”，
  不判重复生产；重复生产的歧义留给评审。
- **派生消费只在图里已有同名生产者时判**：把 01 反例的 `produces` 声明删掉，
  T01 步骤里的 `tests.test_late` 就不再被当作“已声明产物”的消费，检查会静默。
  这不是本层能区分的“外部已有产物”与“本图应生产产物”——输入里没有声明，机器
  不得凭空认定某个测试必须由本图生产。作为**声明完整性欠账**登记在
  `docs/TODO.md`；回归用例 `test_deleting_producer_declaration_silences_derived_consumption`
  锁定该边界，下一张 `@3` 图或 REQ-71 后续评估是否要求“每个被步骤消费的测试/模块
  都必须有本图生产者声明”。

### 3.8.6 版本与出口

- 产物字段只在 `codist/drawing@3` 登记：`@2` 及更早出现 `produces` / `consumes` /
  `not_consumed` / `entrypoints[].consumes` 仍报 `E_FIELD_UNKNOWN`，产物层不运行
  （`@1/@2` 只读兼容，语义不扩）。
- 拒绝只看 `severity == "block"`：`drawing.check_file` 只有 block findings 才提前
  返回；只有 warning 时继续注册/落盘并把 warning 原样交回。`drawing.main` 用
  `drawing_codes.is_blocking` 决定 exit 0/2。这样 `W_ARTIFACT_UNUSED_EXEMPT` 才是
  真豁免，而不是“换个码继续拒”。
- REQ-64 的严格门不变：`E_AC_UNREACHABLE` 在出图侧仍是 **block**（`drawing.py`
  `_unreachable_ac_findings`），不得被 warning 口径放过。

## 4. 新需求候选（PRD rev13 用；编号已定，连续 62–72）

| 候选 | 需求 | 里程碑 | 归属图 | 验收（草案） |
|---|---|---|---|---|
| REQ-34 | 已受理任务永久冻结（已有，M2 实现） | M2 | DRW-0005 | `tests.test_task_freeze` |
| REQ-35 | scope 可增可减 + **范围变更账**（`removed_refs[]`：ref/去向/批准人/at；旧任务不得认领已移出的 REQ） | M2 | DRW-0005 | `tests.test_scope_change_log` |
| REQ-36 | 同一里程碑多图 + 跨图任务依赖 | M2 | DRW-0005 | `tests.test_multi_drawing` |
| REQ-38 | repair 机器入口（`drawing amend --reason repair`） | M2 | DRW-0005 | `tests.test_drawing_amend` |
| REQ-39 | 预算表（任务数/repair 轮数/变更次数） | M2 | DRW-0005 | `tests.test_budget` |
| REQ-56 | 里程碑收口唯一权威（已有，DRW-0003 的 entry） | M2 | DRW-0003 | `tests.test_milestone_close` |
| REQ-58 | 入口调用链不穿别人 authority（已有） | M2 | DRW-0004 | `tests.test_entrypoint_owner` |
| REQ-59 | 对接外部宿主必须有只读自检（已有） | M2 | DRW-0004 | `tests.test_host_selfcheck` |
| REQ-62 | **交付物与 AC 追溯**：deliverable 回指；每条 command AC 的 `verify.cmd` 必须被认领任务的 steps 真跑（按归一化测试集合匹配） | M2 | DRW-0004 | `tests.test_deliverable_trace` |
| REQ-63 | **代码能力反向追溯（棘轮）**：每个公开错误码/开关/子命令必须被某条 REQ 认领，或登记 `infrastructure`（owner+理由），否则拒 | M2 | DRW-0005 | `tests.test_code_capability_trace` |
| REQ-64 | **严格门**：不可达 AC 在出图与收口是 block；`--strict` 必须有消费者 | M2 | DRW-0004 | `tests.test_strict_gate` |
| REQ-65 | **里程碑覆盖闭包（L0）**：三向闭包由计算得出，不靠声明 | M2 | DRW-0004 | `tests.test_milestone_l0` |
| REQ-66 | **升版影响面**：`changed_refs` 覆盖 acceptance 链接、source_refs、glossary、out_of_scope；受影响图标记失效 | M2 | DRW-0005 | `tests.test_prd_revision_impact` |
| REQ-67 | **骨架生成器**：从已注册 PRD + 里程碑表出图纸骨架；产物必须过注册门（`--require-checks`） | M2 | DRW-0005 | `tests.test_scaffold_gate` |
| REQ-68 | **评估器**：对一份需求讨论跑完整链路，出机器通过率 + 待评审清单（JSON），不生成内容、不写库 | M2 | DRW-0005 | `tests.test_evaluate` |
| REQ-69 | **图纸自证一致性**：六条独立判——`created_by` 属主或显式 `resolution_by`；`task_accepted` 在闭包且不自证；`prd_registered` 版本真实；step 命令可解析；wiring 边被走到；`e2e.cmd` == `invoke` | M2 | DRW-0004 | `tests.test_drawing_selfproof` |
| REQ-70 | **锚点内容哈希**：基线除 verdict/target 外存正文摘要与行区间；正文改动即要求重判 | M2 | DRW-0004 | `tests.test_anchor_digest` |
| REQ-71 | **产物闭包（L1.5）**：`produces[]`/`consumes[]` + 六条 DAG 判定；`@2` 只读兼容 | M2 | DRW-0004 | `tests.test_artifact_closure` |
| REQ-72 | **制品评审**：PRD/里程碑/图纸在机器校验之后过一次 agent review，评审者看得到机器结果；结论随注册入库；授权沿用现行（PRD 逐版 operator 确认，里程碑/图纸可一次性委派督导签收），**不新增机器强制校验** | M4 | 未定 | `tests.test_artifact_review` |

**rev13 不注册的（都写进 reqdiscuss 的「不做与暂缓」锚点）**：

- 子句 id（`REQ-x.y`，"一条 REQ 一个决定"）：需要 prd `@3` 与子句 schema，随 `capabilities[]` 同批评估；语义判断部分由 REQ-72 的 PRD 评审侧重接住。
- 范围变更账：**并入 REQ-35**（C-3），不单立。
- 术语使用侧闭环：暂缓（D-5），rev13 只保留已有的"未定义用法"检查。

## 5. 交付拆分（M2 三张图）

- **DRW-0003（M2-0，`@2`，钉 rev12）**：纯收口器。REQ-56（AC-72 全量）、`task.accepted` 最小事实（C-7）、`docs/closure/**` 与 `dispatch/**/receipt.md` 属主（G-5）、`check_manual` 接线、落盘 plan 校验（P-4）。末任务：把已知缺口写进 `deferred[]`，给 M1 补 `milestone.closed`（seq 65）。
- **DRW-0004（M2-1，`@3`）**：自证与严判。REQ-58、REQ-59、REQ-62、REQ-64（注册侧）、REQ-65（出图侧）、REQ-69（六条）、REQ-70、REQ-71、跨图引用面、12 组反例夹具（C-8）。
- **DRW-0005（M2-2，`@3`）**：变更治理与追溯。REQ-34/35/36/38/39、REQ-63（棘轮）、REQ-66、REQ-67 生成器、REQ-68 评估器。
- **暂缓**：子句 id（随 prd `@3`）、术语闭环、`capabilities[]`/prd `@3`、步骤级 `produces/consumes`、符号/配置类产物。

每张图都能独立验收，不会把 schema 变更和收口器绑死在一起。

## 6. Schema 影响

- `drawing` 从 `@2` 升 `@3`：**交付物**新增 `produces[]` / `consumes[]` /
  `not_consumed`，入口新增 `consumes[]`（§3.8 的落地口径；§3.1 的任务级设想已被
  §3.8.1 取代）。产物条目 `{kind, ref, step?}`；`@2` 只读兼容（不判 L1.5，不加严判，
  也不接受这些字段——出现即 `E_FIELD_UNKNOWN`），新规则只对 `@3` 生效（C-1）。
- `prd` **不升版**：rev13 仍是 `@2`，只新增 REQ/AC/`glossary` 条目。
- `plan.milestones.json` 随 PRD rev13 重新 confirm（`object.rev = 3`），`requirement_milestone` 增加新 REQ 的归属。

## 7. 迁移与风险

- 现有 DRW-0001/0002 是 `@2`，不强制回填；M2 新图必须 `@3`，否则 L1.5 没有输入。DRW-0002 在 M2 只做 `ledger_core` 显式移交（rev16，`@2` 不变）。
- "产物清单"是新增事实源，会有"声明了但实际没用"的漂移风险 → 用 block 码 `E_ARTIFACT_UNUSED` 直接拒（显式豁免降为 `W_ARTIFACT_UNUSED_EXEMPT`）与评估器暴露，不假装精确（§3.8.3 的修订）。
- L1.5 只能证明"按声明可执行"，不能证明"实现正确"；那仍是评审的活——这正是 §3.7 的理由：机器越严，越需要把"机器判不了的"显式交给评审，而不是假装机器全绿就等于对。
- 制品评审在过渡态是**手工规则**，没有校验器兜底；风险是评审变成盖章。缓解：评审记录必须写具体意见（至少一条）或明确写"无意见及理由"；PRD 的授权必须是 operator 当版确认，不能引用旧授权。

## 8. 待办（按执行顺序）

1. 反例夹具入库：`tests/fixtures/executability/` 的 12 组，每组带 `expected_codes`；先作为 DRW-0004 的 AC 输入。**已完成（2026-11-03）：12 组 + `prd.json`，收据 `tests/test_drawing_selfproof.py`。2026-11-03 第 5 轮 R1 补齐 01/03，共 14 组（01/03 属 REQ-71 产物层）。**
2. PRD rev13：登记 REQ-62…REQ-71（M2）与 REQ-72（M4）+ `glossary` 补 `dispatch`/`receipt`/`verdict`/`finding`/`pass`（D-1）；不注册子句 id 与术语使用侧闭环。变更清单见 `docs/PRD-0001.rev13-delta.md`。
3. `plan.milestones.json` 重新 confirm（rev3：新 REQ 归属 + M2/M4 起止状态 + prd rev13 哈希）。**已完成：seq 66。**
4. DRW-0002 rev16：`ledger_core` 显式移交（`@2` 不变）。**历史已推进到 rev21；rev16 只记这一步的移交。**
5. DRW-0003 → DRW-0004 → DRW-0005 依序施工；每次注册前按 §3.7.4 出评审记录（PRD 另需 operator 当版确认）。**REQ-71 的 L1.5 产物闭包已落地（2026-11-03）：`drawing_artifact.py` + 8.16 新增 5 个 block 码 / 2 个 warning 码，按 §3.8 的口径；`W_ORDER_DECLARED_ONLY` 已实现为 warning（范围见 §3.8.5）。** **DRW-0005 rev4 已注册（`drawing.validated` seq 114，`operator.override` seq 113，`drawing_hash=682704d1…`）：rev3 的 codex P1 已按“删除 EP-05 + REQ-62 归 T02 的 `drawing_selfproof.check_deliverable_trace` + W-05 接 EP-04”处置，W-04/05/06 换成三份合法参数夹具；记录见 `reviews/DRW-0005.rev4.md`。rev3 的 seq 111/112 是历史事实，未改写。** **DRW-0005 rev5 已注册（`drawing.validated` seq 116，`operator.override` seq 115，`drawing_hash=d05a0f83…`）：round6 P1 的 EP-04 `created_by` 语义由 `codist/drawing@4` 的入口 `ref{drawing_id,revision,entrypoint}` + `resolution_by` 关闭，EP-02/EP-03/EP-04 引用 DRW-0002 rev21 的既有入口；记录见 `reviews/DRW-0005.rev5.md`（含 round7/7b/7c）。**
6. M2 收口时用评估器跑 operator 的需求讨论，出"机器通过率 vs 人工待补"的差距报告（外加一段 agent review 记录）。
7. M4 动工前细化 REQ-72（评审通道与模型、分制品检查清单、结论归宿、驳回处置）。**M4 首轮前置（设计件）：未完成**——细化本身仍在 M4 首轮；本轮只把已知边界与三条前置决定记进 `dispatch/PRE-M4/design-notes.md`，不改 REQ-72 正文。
8. L1.5 的已知欠账（§3.8.5，逐条见 `docs/TODO.md` 的四条）：隐式 `module` 生产者按模块 id 而不是命令模块名匹配；重复生产歧义不判；`W_ORDER_DECLARED_ONLY` 不覆盖未声明产物字段的任务；删除 `produces` 声明会让派生消费静默（声明完整性边界，回归用例已锁）。随下一张 `@3` 新图评估是否收紧。
9. `@4` 的引用既有入口（2026-11-03 第 7 轮落地）：入口新增 `ref{drawing_id, revision, entrypoint}` 与 `resolution_by` 数组；9 条 `E_ENTRY_REF_*` 码进 8.16 闭集；加载以已登记产物字节对账本 `json_hash`、handover 只认“自身已注册”的被引用 md、间接目标逐跳核 REGISTRY；`@1–@3` 只读兼容、首次注册必须 `@4`。仍开着的欠账：① `DRW-0002` handover 的 `capability_ref` 仍是 REQ-62（owner=DRW-0002 下次升版，到期=下一个里程碑开工前）；② 引用链 cap（32 view / 16 跳，超限按 unknown/CYCLE 拒）与“依赖边取最新已注册 md”的语义边界（owner=supervisor，到期=下一张链式引用或引用既有入口的图注册前）。
10. **第 8 轮（2026-11-03/04）：M2 在 `@4` 下彻底收口**——落地两件工具：① `discover` 证据口径（整仓 `unittest discover` 覆盖 `-s/-t/-p` 范围内能发现的用例；目标必须恰好一个、不带会改变收集范围的选项，来源文件由读取层从工作树解出、中间目录必须是包；判据在 `docs/DRAWING-CODES.md` §8.16，`tests/test_deliverable_trace.py::DiscoverCoverageTest`）；② `codist.drawing audit`（按 `@4` 给已注册老图出只读体检单，`as_if_schema` 标注规则版本，只排除注册态检查；`docs/DRAWING-CODES.md` §8.17，`tests/test_drawing_audit.py`）。`DRW-0009` rev2（seq 117/118）与 `DRW-0004` rev3（seq 119/120）升 `@4` 并注册，audit 分别 4 → 0、22 → 0。**没有收口，停在两个 operator 决定上**：① `E_ENTRY_CROSS_AUTHORITY` 只能表达“双属主”（`created_by` + 单个字符串 `resolution_by`），`DRW-0007/0008/0010` 的入口忠实串起 3–7 个任务的模块（外部属主 5 / 4 / 2 个），没有不缩声明的合规路；`DRW-0003` 有一条改图语义的 `ref` 路（4 类符号由 DRW-0002 的 `codist.drawing check` / `codist.prd_revision scan` 行使），要 operator 点头。② `DRW-0002` rev22 被三道门连拒（scope 门 → `E_TRACE_EMPTY`/`E_TRACE_AC_UNCOVERED` → 首次注册新 revision 必须 `@4`）。详见 `dispatch/M2/round-2026-11-04a-blocked.md`。**codex round8 明确：把 `resolution_by` 扩成数组是放宽 REQ-58/AC-74 的“属主数量上限”，需要需求授权 + 契约版本化，不能算纯类型补齐**；若将来做，必须同时改 `entry_authority`/`check_selfproof` 的消费者并按整条可达链核属主，不能只改 schema 与数组形状。
11. **第 12 轮（2026-11-04）：彻底收口 M2**——`DRW-0004` rev4 补 `EP-05`（`milestones check`，`created_by:"T04"`、无 wiring）并升 `@5`、重钉 PRD rev17、集成任务 T05 加只读 C-11；`DRW-0002` rev24 把 EP-11 改成 `ref{DRW-0004,4,EP-05}` + `ref.reason`；`milestone.closed` seq 143（`26f17654…`）。codex round10 的 P1-1 四个入口全关；`E_ENTRY_RELABELED` 的“同 CLI 家族”边界仍留欠账（owner=operator）。详见 §12。
12. **第 13 轮（2026-11-04，`fix-round-2026-11-05a`）：M1 也照 M2 的方式在 `@5` 下收口**——`DRW-0001` rev26（seq 144/145）把 101 条 `audit` 清零（46 个交付物补真实 `req_refs`、10 条 AC 补逐字步骤、9 条入口用本图内有序 `resolution_by`、6 条 e2e 与 invoke 归一、6 条 wiring 由真跑步骤走到），rev27（seq 146/147）再补 4 条“最小根上也要逐字执行”的 AC 步骤（`E_AC_NOT_EXECUTED` 不靠整仓 `discover` 兜底）；M1 重收口为 `milestone.closed` seq 148（`c0b1c0c4…`），`closure check` → `ok:true`、`gaps:[]`、`event_digest_matches:true`，旧 seq 75 保留为历史。范围纠偏：REQ-06（`plan.milestones.json` 属 M3）移出本图 `scope`，M1 的 32 条 REQ 未减（`dispatch/DRW-0001/rev26/scope-change.md`）。同时补了一条工具事实源：`drawings/archive/<id>.rev<rev>.md` 历史正文快照，供 `@5` 引用旧 revision 时证明原图契约（必须过 `drawing_hash` 与账本事件；`tests/test_entrypoint_reference.py` 两条用例锁住“不猜”）。仍开：claims 条款级（REQ-76）、`E_ENTRY_RELABELED` 的 CLI 家族边界（owner=operator），见 `docs/TODO.md`。

13. **pre-M4 清账轮（2026-11-05，只读/文档轮）**：夹具隔离、`arch check` G-2、`arch_register` G-1 三条 M4 前置决定见 `dispatch/PRE-M4/design-notes.md`——① 夹具隔离优先选 (a) 图纸步骤“先复制到临时根再跑”（`DRW-0004` / `DRW-0012` 升版，预计 +4 事件；图纸自证、不改工具语义），(b) 扩 `closure.py::_needs_isolation` 为备选（需 codex 判证据语义是否变化）；验收：连续两次 `closure check --milestone M3` 不脏树、不改 `tests/fixtures/**`。② `arch check` 的 G-2（drivers/layers/ADR/棘轮）**不接**：属 ARCH 语义层，接机器门要新的 ARCH 契约与 REQ 授权；现有 schema/映射/证据三项已覆盖 M3/M4 的 pin 需求。到期点改为“M4 首图注册前评估一次；仍不做则转 M5”。③ `arch_register` 无内容快照的 G-1 **留 M4+**：加 `arch.content` 或 sidecar 是 `arch@3` 契约变更；当前 pin 门按“读当前 ARCH 正文 + 对事件 hash”已可复核，M4 设计轮再评估。本轮未改 `src/**`、未写账本。

## 9. 多跳解析链（`codist/drawing@5`，PRD rev17，第 9 轮）

### 9.1 决定与定位

operator 在 2026-11-04T14:22+08:00 选定 **A：升需求 + 契约，全量 @4 图升 @5**（授权记号
`operator@2026-11-04T14:22+08:00:authorize-prd17-multihop`）。含三件事：PRD 升 rev17 新增一条
“多跳解析链”需求与 AC；`codist/drawing` 升 `@5`，`resolution_by` 变成**有序数组**；M2 的五张图
按 `@5` 升版、重新收口。

**这不是放宽 REQ-58，而是新增一条需求。** REQ-58/AC-74 的原文口径是“调用链不穿别人
authority；确需双属主时用 `resolution_by` 记录解析归属”，它对 `@1–@4` 一字不改。新需求说的是
另一件事：**链可以穿过两个以上任务的 authority，但必须显式声明一条有序解析链，且每一跳的属主
都被逐项校验**。旧契约表达不了“多跳”，新契约不放松“每一跳都要有主”的判定——差别只是从
“至多一个外部属主”变成“外部属主按声明顺序逐个可核”。

### 9.2 语义

- **字段**：创建形式入口的 `resolution_by` 是**有序字符串数组**；第 i 个元素是入口可达链上第 i 个
  **外部属主**（≠ `created_by`）。一个元素 = 原 REQ-58 的双属主；≥2 个元素才是“多跳”。
  `resolution_by` 缺失或空数组表示链上没有外部属主。
- **顺序**：入口可达符号按 wiring 声明序做 BFS，取**首次触达顺序**；把这些符号映射到属主，
  去重保序，去掉 `created_by`，得到“期望的有序外部属主序列”。`resolution_by` 必须与它**逐项
  相等**（既不能漏、不能多、也不能换序）。解析顺序即数组顺序。
- **每一跳**：必须是本图真实 `task_id`；必须在链上拥有至少一个符号；不得重复；不得写
  `created_by`（自跳）；不按集合放行。
- **上限**：外部属主跳数 ≤ `MAX_RESOLUTION_HOPS = 8`；入口可达符号本身不设新上限（沿用现有
  wiring 遍历），但**成环即拒**。引用链维持 32 view / 16 跳（§8 第 9 条）。
- **引用跳**：引用入口（`ref`）解析到最终创建形式入口后，若最终块是 `@5`，按同一规则核它的
  有序链（含中间跳）；`@4` 及更早的最终块只做现状核验（`created_by` 真实、legacy 字符串
  `resolution_by` 是真实任务），不追溯重判（与 REQ-37 的历史口径一致）。引用形式自己的
  `resolution_by` 仍只写**本图**认领解析的任务，数组顺序即解析顺序。
- **失败方向**：任何一项不成立都 block、拒绝注册；不自动补跳、不按集合放行、不把顺序错降级为
  warning。诊断必须给出“期望的顺序”，让作者能直接改。

### 9.3 判据与收据

| 判据 | 码 | 落点 |
|---|---|---|
| 链上出现未被声明的外部属主（漏跳） | `E_ENTRY_CROSS_AUTHORITY`（block） | `entry_authority.check_ordered`（先覆盖再排序） |
| 顺序不符 / 多写链上没有的属主（凑数） | `E_RESOLUTION_ORDER`（block） | 同上 |
| 重复跳 / 写 `created_by` / 未知 task_id / 超 8 跳 / 成环 | `E_RESOLUTION_CHAIN`（block） | 同上 + `drawing_selfproof` 引用链 |
| 引用链最终入口的整链不合规 | `E_ENTRY_REF_RESOLUTION`（block） | `drawing_selfproof.check_references`（最终入口包装） |
| `@5` 的数组形状 | `E_TYPE_MISMATCH` | `drawing_schema`（版本门：`@5` 数组，`@1–@4` 字符串） |
| 首次注册必须 `@5` | `E_CHECK_MISSING` | `declarations.register_check`（`LATEST_SCHEMA=5`） |

消费者一起改：`declarations`、`drawing_schema`、`drawing_checks`、`drawing_selfproof`、
`drawing_audit`（`as_if_schema=@5`）。收据：PRD `AC-109` 的
`{python} -m unittest tests.test_resolution_chain`；`docs/DRAWING-CODES.md` §8.16 增两码 + fix。

### 9.4 覆盖与明确不做

| 待办/缺口（来源） | 本设计 | 说明 |
|---|---|---|
| B-1 多属主表达（`round-2026-11-04a-blocked.md`；TODO 107） | **覆盖** | `@5` 有序链；`DRW-0007/0008/0010` 与 `DRW-0003` 走声明而非缩范围 |
| B-1 的“双属主上限”（TODO 110） | **覆盖并取代** | 该条目要求的“需求授权 + 契约版本化 + 按整条链核属主”就是本设计 |
| B-2 `DRW-0002` 首道门“首次注册必须 `@4`”（TODO 96） | **覆盖** | `@5` 成为新注册版本 |
| B-2 `DRW-0002` 的 scope 门与 T11 失去 traces（同条） | **部分覆盖** | `@5` 不解决 M1 图的 scope ⊆ M1；需把 REQ-73/AC-92 移出 scope 与 T11（B-2 选项①“完整升版”已点名，仍按“缩范围需 operator 同意”单列） |
| 引用链 cap 与失败方向（TODO 99） | **覆盖** | 15 跳沿用，新增外部属主 8 跳上限与“只失败不放行”的失败方向 |
| `DRW-0010` 的 `E_E2E_MISMATCH` / `E_STEP_CMD_UNRESOLVED` / `E_WIRING_UNWALKED` | **不做** | 图内事实修复，不是契约缺口 |
| `DRW-0001`（M1）重签、claims 条款级细判 | **不做** | 保留欠账（owner + 到期），本轮不动 M1 图与 claims 旧判定 |
| 链式引用的 32 view / 16 跳是否需要放宽 | **不做** | 当前没有真实链式引用图；首次出现再评估 |
| `PRD-0001` 的其它条目、其它里程碑 | **不做** | rev17 只加 REQ-90/AC-109 一条需求一条验收 |
| `DRW-0004`/`DRW-0009` 已注册 `@4` | **不做** | 只读兼容；不强制已注册图升 `@5` |

## 10. 第 10 轮收口（2026-11-04，`fix-round-2026-11-04c`）

**结论**：M2 重收口完成。`closure check --milestone M2` → `gaps:[]`、`ok:true`、
`event_digest_matches:true`（新 `milestone.closed` seq 134，`20bd7597…`；旧 seq 108
`568d71b3…` 原样保留为历史）。7 张 M2 图 audit 全 0；9 张图 `--stage list` 全 `[]`；
账本 127 → 134（上限内：3 条 override + 3 条 validated + 1 条重收口）。

| 对象 | 处置 |
|---|---|
| `DRW-0008` rev4 | 给 `arch/ARCH-0001.md` 补 `codist-arch` 机器块（rev2 正文的 42 模块快照，不声称完整），EP-01/wiring/`T03/C-02` 改到真实路径 `arch/ARCH-0001.md`；closure L1 的 `T03/C-02` 退出 1 消失 |
| `DRW-0003` rev14 | `@2`→`@5`；交付物补 `req_refs`、AC-72 真跑、有序 `resolution_by`、e2e 同签名、新增 EP-03 让 `ledger verify --full` 步骤解析；scope/wiring from-to/负例不动 |
| `DRW-0002` rev22 | `@2`→`@5`；钉 PRD rev17；按 operator B-1① 把 REQ-73 从 scope、REQ-73/AC-92 从 scope 与 T11 traces 移出；T11 改为 REQ-61/AC-78（handover 数据模型 / 属主派生规则①的数据来源），REQ-73/AC-92 的职责落 `DRW-0004` rev3 的 T01/T03/T05；handover `prd_checks` 的 `capability_ref` 从 `#REQ-62` 改 `#REQ-70` |
| 工具 | codex round9 三条 P1 修完；round9b 的负数取值/缺值签名碰撞、round10 的“`@5` 引用最终契约不可证”两条 P1 也已修；`E_STEP_CMD_UNRESOLVED` 的单文件 `path_prefix` 解析缺陷修正；`milestone.closed` 改为 append-only 重收口（同证据幂等、证据变了追加、check 取最新） |

**明确欠账**（owner + 到期见 `docs/TODO.md`）：codex round10 的 P1-1（无 wiring 入口重复声明既有 CLI 的
`created_by`，4 个入口）需要 operator 定口径/预算，见 `dispatch/M2/round-2026-11-04c-blocked.md`；
ARCH-0001 机器块未覆盖 rev2 之后新增模块；`check_registration` 在“候选稿未注册”时的 `handover` 时序误判；
M1 的 `event_digest_matches` 仍为 `false`（DRW-0002 升版的授权后果，重收口 M1 需新事件、不在本轮预算）；
DRW-0001 重签与 claims 条款级细判；REQ-74 三条实现缺口；`--help` 弱证据。

## 11. 第 11 轮：引用更早里程碑入口 + `E_ENTRY_RELABELED`（2026-11-04，`fix-round-2026-11-04d`）

operator 2026-11-04T19:18 选 **A：扩引用 + 两图各升一版**（授权记号
`operator@2026-11-04T19:18+08:00:authorize-round11-ref-earlier-milestone`）。目标只有一个：
关闭 codex round10 的 **P1-1**（无 wiring 入口重复声明既有 CLI 的 `created_by`）。

### 11.1 契约改动（`codist/drawing@5`）

| 项 | 口径 |
|---|---|
| `ref.reason` | `@5` 起 `ref` 新增**可选**字段 `reason`（非空字符串）；`@4` 出现仍按 `E_FIELD_UNKNOWN` 拒 |
| 依赖边 | 有 `ref.reason` 时**不要求**本图与被引用图之间存在 handover/依赖边，但必须能证明被引用入口（直接目标 + 最终入口）属于**更早或同里程碑**（`docs/plan.milestones.json` 的 `after` 闭包，划分须为全序；不可证就拒）；缺 reason 仍 `E_ENTRY_REF_NO_DEPENDENCY` |
| 解析归属 | 引用入口**有 wiring**（本图有承载符号）时，`resolution_by` 按老口径判（覆盖、去重、顺序）；**没有 wiring** 的纯消费入口可省略 `resolution_by`（由 `ref.reason` 说明），但**填了仍按老口径判**（填了不免检） |
| 其余校验 | 目标图/版本已注册、入口存在、创建者从原图读、整链逐跳复核、环/链长上限——全部保持 |

### 11.2 新码 `E_ENTRY_RELABELED`（8.16 闭集）

入口是创建形式，`invoke` 与**另一张已注册图**里的入口**逐字同签名**（同模块 + 同参数，剥 `[...]`），
而本图既没声明/接收该 CLI 模块、这条入口也没有本图 wiring → 必须写成 `ref`（`created_by` 从原图读）。
对照表由 `drawing.load_registered_entrypoints` 提供：每张图取 registry 里最大 revision，只收**已注册且
可信**的机器块；读不到/核不过的图不进表（不猜）。`run_checks` 与 `codist.drawing audit` 都跑这条。

**边界**：判据是“逐字同签名”，不是“同 CLI 家族”。同一 CLI 的不同子命令/旗标（`--write` vs `--check`、
`milestones check` vs `milestones confirm`）不在本码闭集内——否则会把“同一 CLI 的不同调用形态”一刀切成
违规。这条残余的代价见 11.4。

### 11.3 收据

| 对象 | 处置 |
|---|---|
| `DRW-0002` rev23 | EP-09/EP-10 → `ref{DRW-0001,25,EP-04}` + `ref.reason`；`plan --write` 两条步骤改 `unittest tests.test_plan`（覆盖 `--write` 生成 / `--check` 过期与缺失三条，且没有任何 AC 依赖 `--write`）；override 135 / validated 137，`7da7d75e…`；audit 1 → 0 |
| `DRW-0003` rev15 | EP-03 → `ref{DRW-0001,25,EP-02}` + `ref.reason`；override 136 / validated 138，`a54df381…`；audit 1 → 0 |
| 工具 | `drawing_schema`（`ref.reason` 版本门）、`drawing_selfproof`（reason + **更早/同里程碑**判据 + 纯消费可省略但填了不免检 + `check_entrypoint_relabels`）、`drawing`（`load_registered_entrypoints`、严格 `load_milestone_ranks` + 两个调用面）、`drawing_audit`、`drawing_codes`（8.16 新码）、`docs/DRAWING-CODES.md` §8.16；`tests/test_entry_relabel.py` **22 条** |
| 收口 | `closure check --milestone M2`：`ok:true`、`gaps:[]`、`event_digest_matches:true`；`confirm` 为 `idempotent:true`（rev15 没改任何 M2 step 命令，证据摘要与 seq 134 逐字相同，不追加重复事件） |
| codex | round11（P0=0 / P1=2 / P2=1）→ 修 P1-② 与 P2 后 round11b（P0=0 / P1=1 / P2=1：划分表未拒重复 id）→ 严格化读取器后 **round11c：P0=0 / P1=1（只剩 EP-11）/ P2=0**（另 1 条 P3 空 id 也已修） |

### 11.4 覆盖与明确不做

| 待办/缺口（来源） | 本设计 | 说明 |
|---|---|---|
| round10 P1-1 的 EP-09/EP-10（`DRW-0002`） | **覆盖** | `@5` `ref` + `ref.reason`；`--write` 步骤换成真收据 |
| round10 P1-1 的 EP-03（`DRW-0003`） | **覆盖** | 同签名 → `ref`；跨里程碑无依赖边由 `ref.reason` 成立 |
| round10 P1-1 的 EP-11（`codist.milestones check`） | **不做（阻塞）** | 84 个已登记 revision 里没有逐字同签名的孪生入口；引用 `EP-09` 会把最终 invoke 变成写账本的 `confirm`（集成自检要原样跑它），并打断 AC-30/AC-62。唯一干净出路是 `DRW-0004` 升一版补入口 = 第 3 条 override → `dispatch/M2/round-2026-11-04d-blocked.md` |
| “同 CLI 不同子命令”也纳入换属主判据 | **不做** | 需要先解决 EP-11 的引用目标；扩到 CLI 家族级会让 `--help`/`--stdout` 这类合法入口也要引用 |
| 第 3 次 `milestone.closed` | **不做（不需要）** | 证据摘要未变，append-only 语义拒绝重复事件；旧 seq 108/134 保留为历史 |
| `DRW-0001`（M1）重签、PRD 改动、其它已注册图机器块 | **不做** | 红线与授权边界 |

## 12. 第 12 轮：彻底收口 M2（关 EP-11，2026-11-04，`fix-round-2026-11-04e`）

operator 2026-11-04T20:35 原话“派吧，彻底收口M2”，选 **A**（授权记号
`operator@2026-11-04T20:35+08:00:authorize-round12-ep11`）。目标只有一个：关闭 codex
round11c 的 **P1-1 最后一条**（`DRW-0002` EP-11 `{python} -m codist.milestones check` 被记成
本图 T05 创建），并让 M2 的收口状态仍是 `event_digest_matches:true`。

### 12.1 两件改动

| 对象 | 处置 | 收据 |
|---|---|---|
| `DRW-0004` rev4 | 补 `EP-05 = {python} -m codist.milestones check`（`created_by:"T04"`、`kind:"cli"`、`e2e` 同串、**无 wiring**）；注册门禁另外逼出两件机械改动：`@4`→`@5`（首次注册只能 `@5`）、PRD rev16→rev17（新 revision 必须钉最新 PRD）；集成任务 T05 追加只读步骤 C-11 跑 EP-05 的 e2e（`E_INTEGRATION_NOT_LAST`），进 `evidence`/`expected` | override **139** / validated **140**，`3c63285b…`；audit 0、`--stage full --require-checks` `[]` 幂等 |
| `DRW-0002` rev24 | EP-11 → `ref{DRW-0004,4,EP-05}` + 非空 `ref.reason`，删 `created_by`/`invoke` | override **141** / validated **142**，`641481f1…`；audit rev23 **1 → 0** |

EP-11 的 `e2e`、`T05/C-08`、`T10/C-19` 与 `AC-30`/`AC-62` 的 `verify.cmd` 全部与引用链最终
`invoke` **逐字相同**（`_covers` 与 `E_STEP_CMD_UNRESOLVED` 都按最终 invoke 认）；`milestones check`
只读（实测账本 142 → 142，集成自检不产生 `milestone.closed` 副作用）。

### 12.2 为什么这次不是“放宽”

- 引用目标 `EP-05` 是 `DRW-0004`（`milestones` 现属主）**创建**的入口，`invoke` 与 EP-11
  逐字同签名；所以既满足 `E_ENTRY_RELABELED` 的“必须 `ref`”，也没有把写账本的 `confirm`
  塞进引用链。
- `DRW-0002`（M1）引用 `DRW-0004`（M2）不是靠 `ref.reason` 的“更早/同里程碑”放宽：本图
  `handover[]` 本来就有 `{module:"prd", to_drawing:"DRW-0004", to_task:"T04"}`，走的是
  **有依赖边**分支；`_milestone_order_problem` 不参与。
- `EP-05` 与 `DRW-0002` EP-11 同签名但**不是**换属主：它是本图声明模块 `milestones` 下的
  创建形式入口，按 §8.16 的豁免条成立（`audit` 实测 0）。

### 12.3 收口

`DRW-0004` 的 T05 新增 C-11 使 M2 的任务证据 77 → 78，`evidence_digest` 由 `20bd7597…` 变成
`26f17654…`：`closure check` 首次返回 `event_digest_matches:false`，`closure confirm --milestone M2`
追加 **`milestone.closed` seq 143**，复跑 `ok:true`、`gaps:[]`、`event_digest_matches:true`。
旧 seq 108（`568d71b3…`）与 seq 134（`20bd7597…`）保留为历史。账本 138 → **143**
（2 override + 2 validated + 1 `milestone.closed`）。

### 12.4 覆盖与明确不做

| 待办/缺口（来源） | 本设计 | 说明 |
|---|---|---|
| round10 P1-1 的 EP-11（`DRW-0002`，本轮唯一目标） | **覆盖** | `DRW-0004` rev4 补创建形式入口 + `DRW-0002` rev24 引用；四入口（EP-09/EP-10/EP-03/EP-11）全关 |
| §11.4 的“第 3 次 `milestone.closed`” | **覆盖（上轮判断被本轮事实推翻）** | 上轮“证据未变”只对 `DRW-0003` 成立；本轮新增一条 M2 step，摘要确实变了，按 append-only 语义**必须**追加，正好用满授权的那 1 条 |
| “同 CLI 不同子命令”也纳入换属主判据 | **不做（仍留欠账）** | 这是**契约范围**问题（是否从“逐字签名”扩到“CLI 家族”），不是本轮授权能定的；EP-11 的引用目标已不再是前置条件。owner=operator，到期=下一张要登记此类入口的 `@5` 图注册前（见 `docs/TODO.md` 第 12 轮段） |
| `DRW-0001`（M1）、PRD、其它已注册图机器块 | **不做** | 红线与授权边界；`DRW-0001` 的 101 条一字未变 |
| REQ-74 三条实现缺口、`--help` 弱证据 | **不做** | 存量欠账，到期日由“M2 收口复核前”如实顺延到 M3 开工前（owner=`DRW-0004` 下一次升版） |
