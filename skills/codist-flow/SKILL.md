---
name: codist-flow
description: 用 codist 施工链把需求讨论做成一整条可执行链（init 骨架 → PRD → 注册 → 架构 → 注册 → 里程碑 → 确认 → 施工图纸），每一步都过机器门禁。当用户要求「把需求文档做成 PRD」「生成架构设计」「划分里程碑」「写施工图纸」「跑一遍 codist 流程」时使用。
---

# codist 施工链

这条链的目的：让「需求」变成**可施工、可验证、可收口**的东西。
每个阶段的产出都必须**注册**；下游只认已注册的上游。没注册的东西等于不存在。

> **一次只加载一片。** 本文件是遗留的全链教程，不是 REQ-30 的五片 slice；
> 五片的行数与「不复制契约正文」判据不套用到它（`doctor.SKILL_SLICES` 不含
> `codist-flow`）。写 PRD / 出图 / 评审的细节各自归对应 slice。

## 三条铁律

1. **账本只由工具写**：`ledger/current.jsonl` 一行都不许手改、不许手写事件。
2. **注册表只由校验器写**：`prd/REGISTRY.json`、`drawings/REGISTRY.json`、`docs/plan.milestones.json` 都是命令的产物。
3. **不跳步**：上一阶段没注册成功，不进下一阶段。想绕过门禁就停下来问用户。

## 现在到哪了：`codist next`

任何时候都可以问工具「我在哪、下一步做什么、被什么挡住」：

```bat
codist next
```

它只读账本与注册事实，输出当前阶段、唯一建议动作、该加载的 skill、以及该阶段还缺的制品（一次列全，不是撞一个报一个）。
它不写账本、不猜阶段。卡住时先跑它。

## 开工前（空目录）

```bat
codist init <项目名>
codist sources init --project <项目名>
```

- `init` 造骨架：`prd/ arch/ drawings/ docs/ reviews/ dispatch/ ledger/ reqdiscuss/<项目名>/` 与 `OWNERS.json`。幂等，重复执行不改已有文件，不写账本事件。
- `sources init` 在 `reqdiscuss/<项目名>/coverage.json` 生成锚点骨架：需求文档里每个 `##` 小节就是一个锚点。

> `codist doctor` 是**工具仓库自检**，它要求当前目录有 `src/`。在施工项目里跑会报
> `E_DOCTOR_MISSING: repository: src/` —— 这是预期的，不是你的问题，忽略即可。

## 阶段 1：PRD

**输入**：`reqdiscuss/<项目名>/*.md`（唯一输入源）
**产出**：`prd/PRD-0001.md`，正文后面跟一个 ` ```json ` 机器块，机器块 schema 是 `codist/prd@2`

步骤：

1. 逐条读需求文档，把每个锚点判定成三种之一，写进 `coverage.json`：
   - `"verdict": "prd"` —— 要落成需求
   - `"verdict": "to_prd"` —— 留待后续补成需求（必须写 `target`）
   - `"verdict": "out_of_scope"` —— 明确不做（**必须写理由**，没记录的取舍下一轮会被当成漏掉）
2. 写 PRD 机器块：`requirements[]`（每条含 `source_refs` 回指锚点）、`acceptance[]`（每条含可执行的 `verify`）、`out_of_scope[]`。
3. 过门禁：

```bat
codist sources baseline --write
codist sources check --prd prd/PRD-0001.md
codist prd check prd/PRD-0001.md
codist prd register prd/PRD-0001.md
```

**通过判据**：两条命令都 exit 0。`E_SRC_COVERAGE_OPEN` = 还有锚点没判定，回去补 `coverage.json`，**不要**改 PRD 迁就门禁。

**改了内容之后重签**：PRD 的 `confirmation` 绑的是需求与验收的内容摘要，正文一改摘要就失效。重签用：

```bat
codist prd confirm prd/PRD-0001.md
```

它只重算摘要并写 `confirmation`，**不改**被确认的内容；同一内容重复确认幂等。（已注册版本要改内容，仍然要走升版与影响面，不是只重签。）

## 阶段 2：架构设计

**输入**：已注册的 PRD
**产出**：`arch/ARCH-0001.md`，机器块 schema 是 `codist/arch@3`

架构必须回答六件事（缺一条就会被评审打回）：

| 设计点 | 写什么 |
|---|---|
| 语言与运行时 | 选什么、为什么、版本底线 |
| 复用 | 用哪些成熟框架/开源件；**不重复造轮子，能复用的绝不自行开发** |
| 前后端边界 | 谁渲染、谁持有状态、接口在哪 |
| API 框架 | 协议、路由风格、错误模型 |
| 扩展点 | 新能力接进来时改哪里、不改哪里 |
| 分层 | 每层的职责与依赖方向（不得成环） |

```bat
codist arch check arch/ARCH-0001.md
codist arch register arch/ARCH-0001.md
```

**通过判据**：exit 0。架构一旦注册，后续图纸必须钉住它的 `rev` 与 `hash`。

## 阶段 3：里程碑

**输入**：PRD + 已注册的 ARCH
**产出**：`docs/MILESTONES.draft.md` → `docs/plan.milestones.json`

1. 写草案：每个里程碑一段，写清归它负责的 REQ 集合、为什么这么切、收口时要证明什么。
2. 草案里每个 REQ 只能归属一个里程碑，且**全部 REQ 都要有归属**（数量按你手上 PRD 的实际数）。

```bat
codist milestones check --root .
codist milestones confirm --root .
codist plan --write
codist plan --check
```

**通过判据**：四条都 exit 0。

## 阶段 4：施工图纸

**输入**：已注册的 PRD + ARCH + 已确认的里程碑表
**产出**：`drawings/DRW-0001.md`，机器块 schema 是 `codist/drawing@7`

> `@7` 是**首次注册的唯一版本**（REQ-126）：未注册的 `(drawing_id, revision)` 用 `@6`
> 及以下会被 `E_CHECK_MISSING /schema` 拒。已注册的旧图仍可读、可审计、可收口，
> 不回溯判红；同一个 `(drawing_id, revision)` 也不能回头用 `@6` 重新注册。

一张图只回答：**怎么接、交付什么、怎么证明**。不写业务解释，不写"计划做"。

> 下文每条判据后括号里的 `E_*` 与「§x.y」是**工具实际会报**的码与码表小节（权威：
> `src/codist/drawing_codes.py` 的 `DRAWING_CODES` 与 `docs/DRAWING-CODES.md`）。**没有码的
> 句子是写作建议，不是门禁保证**——不要把「工具会做的事」写成「教程保证的事」。

必写字段（顺序就是写作顺序）：

1. `scope`：本图认领的 REQ / AC（不要在一张图里假装覆盖整份 PRD）；空 scope 报 `E_SCOPE_EMPTY`（§8.1），引用不存在的 REQ/AC 报 `E_TRACE_UNKNOWN`（§8.4）
2. `layers` / `modules`：哪几层、谁负责什么；`path_prefix` 只是模块→路径映射；层 / 模块不在已注册 ARCH 里报 `E_ARCH_LAYER_UNKNOWN` / `E_ARCH_MODULE_UNKNOWN`（§8.5）
3. `tasks` / `depends_on`：先画拓扑，`entry` 是唯一无依赖任务；依赖指向不存在的任务报 `E_DEPENDS_UNKNOWN`、成环报 `E_DEPENDS_CYCLE`、`entry` 不唯一报 `E_ENTRY_UNREACHABLE`（§8.3）
4. 每个任务三件套：`deliverables`（交付物）、`expected`（可判定断言）、`must_not`（语义禁区）。
   每件交付物**至少写一个**：`produces` 或 `infrastructure{owner,reason}`（两个都写时分别校验）：前者指向本图真实
   的模块 / `authority_of` 符号 / 入口 / 命令 / `tests/` 路径；后者写清装配它的属主与理由；缺索引报 `E_DELIVERABLE_INDEX`（§8.21）
5. `steps`：每步写 `do`（这一步做什么）+ `intent`（`red` | `green`）+ `expect`（做完能观察到
   什么），再配一条 `run{id, cmd, expect_exit}`；先写能红的测试（`intent=red`、`expect_exit`
   非 0），再写实现（`intent=green`、`expect_exit=0`）；三件套缺失 / red 绿了 / green 空话报 `E_STEP_INTENT`（§8.21），red 单独的形状错还会报 `E_RED_EXPECT_ZERO` / `E_RED_NO_EXPECT`（§8.7）
6. `done_when.evidence`：收集步骤；`fail` 写"看着绿但不算过"的反例；缺 `fail` 报 `E_DONE_WHEN_NO_FAIL`（§8.7），`evidence` 引用不存在的 `run.id` 报 `E_EVIDENCE_UNKNOWN`（§8.8）
7. `entrypoints` / `wiring`：每条接线要有 e2e + 反例；缺 e2e / negative 报 `E_ENTRYPOINT_NO_E2E` / `E_WIRING_NO_E2E` / `E_WIRING_NO_NEGATIVE`（§8.6）
   入口的 `e2e` 默认与 `invoke` 同签名；真实 CLI 入口允许用测试证据 + `covers` 声明覆盖面：
   `"e2e": {"target": "tests.test_ledger_rotate", "cmd": "{python} -m unittest tests.test_ledger_rotate", "expect_exit": 0, "covers": "codist.ledger"}`
   `covers` 必须等于 `invoke` 的模块名或以它加 `.` 开头；`e2e.target` 必须是 `tests.x[.Case[.method]]`（只允许字母数字下划线点），`e2e.cmd` 必须逐字节等于 `{python} -m unittest <target>`；不做命令解析，pytest/选项/引号/方括号一律因不相等报 `E_E2E_MISMATCH`，满足时给 `W_E2E_COVERS_DECLARED`。
   创建形式的入口若调用链会穿过别的任务拥有的符号，写 `resolution_by`（见下节）。
8. `architecture.arch` 的 ARCH pin：写 `{"arch_id": "ARCH-0001", "revision": <已注册 rev>, "hash": "<已注册 hash>"}`（位置是 `architecture.arch`，键是 `arch_id`）；pin 指向未注册版本报 `E_ARCH_PIN_UNKNOWN`、三方 hash 不符报 `E_ARCH_PIN_HASH`（§8.5）。`E_ARCH_STALE` **不是单纯版本号驱动**：pin 与最新已注册版本的**语义内容相同**（回滚回同一内容）不报；内容不同时，还要本图在生效点之后注册/升版、且影响面要求本图调整（`none` 不触发、`minor` 只对受影响集合、`major` 未完工图）两条也成立才报（`drawing_arch_pin.py:199-234`，§8.5）

### 八问 checklist 与步骤命令解析（`@7` 起）

- **任务的八问**写成 `declarations.checklist`：固定 8 项的 `{"q","ref"}` 对象数组，顺序即位置
  （`src/codist/checklist.py` 的 `QUESTIONS`）：`属主` / `错误码` / `顺序` / `幂等` / `锁` /
  `配置` / `确定性` / `证据`。`q` 逐字相等、不能换位；`ref` 的每个 token 必须是本图 scope 里的
  `REQ-nn` / `AC-nn` 或本图 `decisions[].id` 的 `DEC-nn`。缺项/空答案/顺序错报
  `E_CHECKLIST_MISSING`，指不到报 `E_CHECKLIST_DANGLING`，第九项报 `E_FIELD_OUT_OF_RANGE`。
  可照抄形状见 `skills/codist-drawing/SKILL.md` 的「八问」一节。
- **步骤命令必须落在解析范围内**（`drawing_selfproof.py` 的 `_resolves`）：本图入口的
  `invoke` 同签名（`e2e.cmd` 默认同签名，解析键以 `invoke` 为准）、本图
  `architecture.modules[].path_prefix` 映射出的模块名、或运行器白名单（目前只有
  `unittest`），否则报 `E_STEP_CMD_UNRESOLVED`。
  `{python} -m compileall tests` 被拒是**合同正确**：`compileall` 不是入口、不是声明模块、
  也不在白名单；脚手架验收改成合法的 unittest 探针（与入口 `EP-01` 同一条命令）：

```json
{"n": 1, "do": "先写脚手架测试 tests.test_scaffold.Case.test_import", "intent": "red",
 "expect": "EP-01 的 test_import 报 ModuleNotFoundError: codist.newmod",
 "run": {"id": "C-01", "cmd": "{python} -m unittest tests.test_scaffold.Case.test_import", "expect_exit": 1}}
```

### 入口解析归属：`resolution_by`（`@5` 起）

入口的调用链从 `entrypoint:<id>` 沿 `wiring[].from → to` 走到头；链上每个 `模块#符号` 的属主由
`declarations.authority_of` 决定，必须等于入口的 `created_by`，否则报 `E_ENTRY_CROSS_AUTHORITY`
（`entry_authority.py:118-150`，§8.16）。确需多属主时，在入口上写 `resolution_by`：

- **形状**：多跳必须写**有序字符串数组**（如 `["T03","T05"]`）；**单跳仍接受字符串**（`@4` 兼容），`@1–@4` 不接受数组（`drawing_schema.py:462-478`）。新图统一用数组。
- **顺序**：第 i 项 = 从入口出发**首次触达**的第 i 个**外部属主**；按触达顺序写，不是按任务号、不是
  按集合。**去重**，并**排除 `created_by`**（创建者不写进数组）。
- **覆盖优先于排序**：数组漏掉链上真实属主时，工具先报 `E_ENTRY_CROSS_AUTHORITY`（覆盖检查在排序前跑，
  `entry_authority.py:190-192`）；数组覆盖全、但**多了凑数项或顺序不对**才报 `E_RESOLUTION_ORDER`
  （`entry_authority.py:233-257`，§8.16）。
- **上限与无环**：外部属主最多**八跳**（`MAX_RESOLUTION_HOPS = 8`），入口可达链**无环**；超限、重复、
  未知 task_id、写了 `created_by`、成环都报 `E_RESOLUTION_CHAIN`（`entry_authority.py:194-232`，§8.16）。
- **引用形式的入口**（`ref`）：纯消费引用可以省略 `resolution_by`；**填了就照判**（类型、未知任务、
  重复、凑数都查，`drawing_selfproof.py:1549-1560`），且只能写真实认领本入口 `wiring.to` 的本图任务，
  否则报 `E_ENTRY_REF_RESOLUTION` / `E_ENTRY_REF_CONFLICT`（§8.16）。

```json
"created_by": "T01",
"resolution_by": ["T03", "T05"]
```

（两行含义：链上第 1 个外部属主是 T03、第 2 个是 T05；`created_by` 的 T01 自己不写进数组。）

### 写证据：red / wiring 负例 / case 点名（`@7` 起）

三条机器判据会把「刚好过门的最小图」堵住：red 与 wiring 码、case 点名写错会被拒，复用只给 warning。
下面每条判据后的码都是工具实际会报的（§8.7 / §8.16 / §8.21 / §8.22）。

**先排步骤三件套，再写产物顺序**（RUN7 首轮 39 条结构码都出在这里）：

- 每步先写 `do` / `intent`（`red`|`green`）/ `expect`；任务级 `done_when` 写 `evidence`（收集 `run.id`）与 `fail`（看着绿但不算过的反例），缺 `fail` 报 `E_DONE_WHEN_NO_FAIL`（§8.7）。
- **`consumes` / `produces` 都是可选键：没有产物就整键省略，不要写空数组**——空数组报 `E_FIELD_OUT_OF_RANGE`（`drawing_artifact.py:117-124`，§8.1）。
- 先后关系由工具的产物闭包判（`drawing_artifact.py:390-459`）。**每个消费事实只需要一个可用生产者**：
  闭包内其他任务的生产者 → 通过；否则本任务有合规 `produces[].step` 证据 → 通过；两者都没有才报错：
  - **同一任务内**按 `steps[].n`：步骤消费要求 `produces[].step`（填 `run.id`）**严格早于**消费步骤，同一步既生产又消费不算证据；交付物级 `consumes` 没有步骤号，要求本任务有**任意** `produces[].step` 证据。只有本任务生产者、又没有合规 step 证据时报 `E_STEP_CONSUMES_BEFORE_PRODUCE`（§8.16）——它专指「同任务内先消费后生产 / 缺 step 证据」。
  - **跨任务**只看 `depends_on` 的**传递闭包**（`drawing_artifact.py:181-191`）：闭包内没有可用生产者、但闭包外有生产者时报 `E_CONSUME_OUTSIDE_DEPENDENCY`（§8.16）——把生产者任务加进 `depends_on`（传递闭包内即可）。**步骤编号的先后不修复跨任务判定**：把消费步骤写在生产者步骤之后但没加依赖边，仍报这个码。`prerequisite: ["task_accepted(Txx)"]` 不扩展这个闭包：它自己必须落在同一个 `depends_on` 闭包里，否则报 `E_PREREQUISITE_UNKNOWN`（`drawing_selfproof.py:1788-1805`，§8.13）。
  - 显式 `consumes` 指向的产物在图里**完全没有生产者**报 `E_ARTIFACT_UNPRODUCED`（§8.16）；从 `run.cmd` 派生的消费找不到生产者时**不报**（`drawing_artifact.py:417`）。
  - 显式 `produces` 的产物没有任何消费者报 `E_ARTIFACT_UNUSED`；确实没有消费者时，在该交付物上写 `not_consumed{owner,reason}` 豁免，工具降为 warning `W_ARTIFACT_UNUSED_EXEMPT`（`drawing_artifact.py:462-502`，§8.16）。**豁免只覆盖「这件交付物的产物无人消费」这一件事**：它不豁免 `E_ARTIFACT_UNPRODUCED`，不豁免 `E_CONSUME_OUTSIDE_DEPENDENCY` / `E_STEP_CONSUMES_BEFORE_PRODUCE`，也不替代交付物的 REQ 回指（`E_DELIVERABLE_NO_REQ`，§8.16）。
- red 步必须是**真测试**（`-m unittest` 或 `tests/` 探针）且 `expect` 断言“预期失败的那条”，green 步用同一条命令证明它转绿；**先写 `do` / `done_when` / `expect`，再排 `consumes` 与 `produces[].step`，不要边写边凑**。

正例（red + green 各一步，`expect` 点名真实入口与 case 编号，两步是同一条命令）：

```json
{"n": 1, "do": "先写红灯测试 tests.test_x.Case.test_c2", "intent": "red",
 "expect": "AssertionError: entrypoint:EP-01 的 AC-149/c2 坏输入被接受",
 "run": {"id": "C-01", "cmd": "{python} -m unittest tests.test_x.Case.test_c2", "expect_exit": 1}}
{"n": 2, "do": "实现后同一 case 转绿", "intent": "green",
 "expect": "entrypoint:EP-01 的 AC-149/c2 通过，退出 0",
 "run": {"id": "C-02", "cmd": "{python} -m unittest tests.test_x.Case.test_c2", "expect_exit": 0}}
```

说明：`EP-01` 必须真实写在本图 `architecture.entrypoints` 里，且它的 `invoke`（或 `e2e.cmd`）与本步
`run.cmd` 是**同一条边**（`drawing_checks.py:404-442`）——测试命令与入口不能各写各的。**red 的** `expect`
点名不到任何入口 / wiring 节点报 `E_STEP_INTENT`（`drawing_checks.py:510-520`，§8.21）；red 的
`expect_exit` 为 0、或 green 的 `expect` 只写「ok / 通过」这类空话，同样报 `E_STEP_INTENT`
（`drawing_checks.py:484-500`，green 不要求点名入口，但必须落到可观察 token）。

- **red 必须是真测试**：先写会失败的测试或探针，`run.cmd` 含 `-m unittest`（或 `tests/` 探针），
  `expect_exit` 非 0，`expect` 点名一条断言（`AssertionError` / `assert` / `self.assert` /
  `test_*` 方法名）。拿 CLI 的「坏输入退出 2」当 red 会被 `E_STEP_RED_NOT_TEST` 拒（§8.22）：它只证明
  CLI 拒绝了坏参数，不证明任何被测行为；`expect` 只写退出码也不算点名断言。
- **wiring 负例要绑错误码**：每条 `negative` 写 `error_code`，值必须是全仓错误码闭集里的码
  （drawing / prd / ledger / closure，如 `E_CMD_NOT_PORTABLE`、`E_SEGMENT_TAMPERED`；
  `E_WIRING_NO_NEGATIVE_CODE` / `E_WIRING_NEGATIVE_CODE_UNKNOWN`，§8.22）；要用**能区分这条边**的输入，
  两条 `to` 不同的边复用同一条 `negative.cmd` 会报 `W_WIRING_NEGATIVE_REUSED`（只是 warning，不阻断；
  确实只能共用时，在 `negative_case` 里写「同一条命令」或 `shared-by-design` 说明理由）。
- **每个 case 至少被本任务一步 `expect` 点名**：任务 `traces.ac_refs` 认领的每条
  `verify.kind == "cases"` 的 AC，它的每个 `cases[].id` 都要被本任务某一步 `expect` 以
  `AC-149/c2`（或 `AC-149 c2`，大小写不敏感）点名，否则报 `E_AC_CASE_UNPROVEN`；
  点名的 case 必须属于本任务认领的 AC，否则 `E_STEP_CASE_UNKNOWN`（§8.22）。`manual` 型 AC（没有 cases）
  整条跳过，不判、不报。

反例（RUN6 那种最小图里的「red」）：

```json
{"n": 1, "do": "跑一次 CLI", "intent": "red", "expect": "退出 2",
 "run": {"id": "C-01", "cmd": "{python} -m json.tool bad.json", "expect_exit": 2}}
```

→ `E_STEP_RED_NOT_TEST`（§8.22）：CLI 负例不是测试（不是 `unittest`/`tests/` 探针），`expect` 只写退出码
也没点名断言；这条「red」不能证明 `AC-149/c2` 的任何行为（若没有其他步骤覆盖该 case，还会同时
报 `E_AC_CASE_UNPROVEN`），所以那张图里 26 个 case 一个都没被证明。

```bat
codist drawing check drawings/DRW-0001.md --stage list
codist drawing check drawings/DRW-0001.md
```

**通过判据**：全部 exit 0。`--stage list` 只做结构校验（不写盘、不要求签名）；`full` 校验结构、签名、六项检查器与注册门通过后落产物，但**不执行证据命令**——证据命令的执行与逐 case 留痕属于收口。

## 退出码的含义

| 码 | 意思 | 你该做的 |
|---|---|---|
| 0 | 通过 | 进下一步 |
| 2 | 判据拒绝 / 输入不合法 | 读 **stderr 首行**的 `E_*` 码，按码改产物，重跑 |
| 3 | 用法错误 | 命令写错了，看 `--help` |

## 卡住怎么办

- 同一个错误码连撞 **3 次**：停下，写 `docs/blocked.md`（命令、原始报错、已试过的三条改法），然后报告用户。
- 门禁要求某种字段但需求文档里没说：**不要编**。记进 `docs/blocked.md` 的「需求缺口」一节，报告用户。
- 任何时候都不许：改账本、手写 REGISTRY、`--force` 绕过、把门禁命令从证据里删掉。

## 每阶段结束时汇报三行

```
阶段：<PRD/ARCH/里程碑/图纸>  状态：<注册成功/卡住>
命令：<最后一条命令>  退出码：<0/2/3>
下一步：<继续/等用户决定的事>
```

## 验收要写成「正反两例」（2026-11 起）

一条验收只允许三种形态：`command`（只读命令 + 期望退出码）、`file`（路径 + 包含串）、
`manual`（真判不了时才用，且要写清谁判、何时判）。一条 `kind=cases` 的验收写成 `setup` + `cases[]`：

```json
{"setup": ["{python} -m json.tool tests/fixtures/setup.json"],
 "cases": [
   {"id": "c1", "cmd": "{python} -m unittest tests.<正例>", "expect_exit": 0},
   {"id": "c2", "cmd": "{python} -m unittest tests.<反例>", "expect_exit": 0}
 ]}
```

硬规则：
- `setup` 写在**验收级**（不写在 case 里），只跑一次，**必须先于全部 case**；setup 退出码非 0 就不跑任何 case。
- 每个 case 有唯一编号（`c1`、`c2`…），`criterion` 必须**逐字点名全部编号**，少一个即被拒。
- 一条验收不得用「单条写命令的退出码」冒充两个判据。
- **一条验收只能被一个任务整条认领**；认领它的任务，其步骤必须覆盖该验收的**每一个 case**，少一个即「缺覆盖」。

## 评审入口 `codist.review`

评审只有一个入口，七个子命令：`run` / `check` / `status` / `request` / `tick` /
`argue` / `waive`。命令面、能力表与参数形状的权威是
`src/codist/review_schema.py` 与 `codist.review.build_parser()`，本片不复制参数表。

类型闭集是五类：`prd` / `arch` / `milestones` / `drawing` / `code`；`custom` 只留
字段位，运行时明确不支持。`code` 与四类制品走**同一份** `codist/review@2` 报告契约：
它的 artifact 是代码评审对象（仓库相对路径 + 字节哈希），不引入新的注册表，也没有
`.rev<n>` 版本轴。评审者只读：不写制品、不写账本，报告只落 `reviews/` 下。
`waive` 只对四类有注册版本的制品生效；`code` 没有注册版本轴，不参与豁免。

```bat
{python} -m codist.review run --type code --artifact src/codist/review_schema.py --root .
{python} -m codist.review check --type code
{python} -m codist.review status
{python} -m codist.review request --type code --artifact src/codist/review_schema.py
{python} -m codist.review tick
{python} -m codist.review argue --fid F-01 --reason 反证
{python} -m codist.review waive --type drawing --artifact-id DRW-0001 --revision 1 --expires-at 2026-12-31T00:00:00+08:00 --authorization operator@2026-11-16#p2a:夹具 --reason 夹具
```

## 注册前的评审记录

四个注册门（PRD / ARCH / 里程碑 / 图纸）在注册前都要求 `reviews/<ID>.rev<n>.placeholder.json`
或 `reviews/<ID>.rev<n>.review.json`：

- **占位**（placeholder）是债务：允许你先把版本登记进账本，但它不是「评审过」。
- **评审记录**必须含四事实：`conclusion`（`pass` / `pass-with-notes` / `fail`）、`reviewer`（身份 + 独立性声明）、
  `at`（带时区）、`scope`（被评对象的 REQ/AC 范围摘要）。缺一项或结论不是 pass 系 → 不得放行。
- 图纸的**终审**目前还没进派工门（待派工里程碑重做），本轮实验不要假装它已经存在。

## 签名与升版

- `codist prd confirm <file>` 默认签署者是 `agent`；写 `operator` 必须带显式授权来源
  （`--authorized-by`），否则拒。
- 内容改过要换签名：用 `prd confirm --resign`（重算摘要、保留旧签名历史、同内容幂等），
  **不要**手改机器块里的 `confirmation`。
- 账本里 `confirmed_by`（签署者）与 `validator`（执行写入的工具模块）是两个字段，缺一即拒。

## 图纸声明要说真话

- 每个任务写 `declarations`（schema 的任务闭集里**没有**任务级 `scope`；`scope` 只在图顶层写 REQ/AC）：`declarations.created[{path,reason}]` 登记本任务新建的文件或目录，`touches` 写触发器（触发器是闭集，写模块名报 `E_TRIGGER_UNKNOWN`，§8.21）。
- **步骤里引用的 `src/`、`tests/` 路径必须被「不晚于该任务」的 `created` 覆盖，或属于本图声明且工作树里已存在的既有文件**（`drawing_checks.py:1120-1202`，`E_CREATED_COVERAGE`，§8.21）。三条例外：
  1. **创建不得晚于引用**：由更晚的任务创建就拒；安装、脚手架、依赖落地这类任务必须排在引用它们的任务之前。同一任务内不判步骤先后（`drawing_checks.py:1148-1155`）。
  2. **既有文件例外**：文件已存在、且属于本图声明（模块 `path_prefix` 覆盖它，或某个交付物的 `name` 写了该路径）时，**不需要 `created`**（`drawing_checks.py:1073-1087`、`:1156-1162`）。这类不由本图创建的既有文件用 `infrastructure{owner,reason}` 登记交付物归宿，不要伪造成 `produces` / `created`。
  3. **已声明未创建的文件，方法级 AST 暂缓**：引用 `tests/x.py::Case.method` 时，只有**文件已存在**才按 AST 核该方法真实存在；本图 `created` 覆盖、尚未创建的文件只判路径归属与创建顺序，方法级证据留到实现阶段（`drawing_checks.py:1163-1173`）。文件存在但不是普通文件、或存在性无法确认，仍拒。
- **每件交付物至少写一个**：`produces` 或 `infrastructure{owner,reason}`（两个都写时分别校验；缺两者报 `E_DELIVERABLE_INDEX`，§8.21）：`produces` 的 `kind+ref` 要能在本图落地；纯装配/运维类交付物写 `infrastructure{owner,reason}`。
- `authority_of` 只算行为归属，**不算创建**（§8.21 的 `E_CREATED_COVERAGE` fix）；别再拿它顶 `created`。
- 证据命令用 `{python} -m ...`（点号模块形态），不许出现盘符、绝对路径、裸 `python`（`E_CMD_NOT_PORTABLE`，§8.7）。
- `steps[].run` 与 `done_when.evidence[]` 要能真的判住 AC，不是「跑绿了就行」（`E_AC_NOT_EXECUTED`，§8.16）。

