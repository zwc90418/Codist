---
name: codist-drawing
description: 写或修改 codist 施工图纸时使用。从已注册 PRD 拆任务，写清交付物、可判定断言、语义禁区与接线合同，并用 codist.drawing check 迭代到 0。
---

# 写 codist 施工图纸

> **一次只加载一片 skill。** 本片只讲“图纸怎么写、怎么过 check”；评审与派工不在本片。

> 状态：**草稿**。等开发进度上来、需要真实 agent 测试时，必须补齐 frontmatter、触发条件、输入输出、完整示例与端到端演练，再当正式 skill 发布；见 `docs/TODO.md`。

## 何时使用

- 已有一份**已注册**的 PRD（`prd/REGISTRY.json` 有 rev/hash），要为某个里程碑写图纸；
- 已有图纸要升 revision（机器块一改就必须升）；
- 评审要求补任务级交付物或断言。

不用于：写 PRD、改账本事件、改代码。图纸只回答“怎么接、交付什么、怎么证明”。

## 开始前先读

1. `reqdiscuss/codist/DRAWING.draft.md`：**字段与码表的唯一契约**（本片不复制它）；
2. `docs/DRAWING-CODES.md`：每个码的字面语义与 `fix`；
3. `prd/<id>.md` 的机器块：需求、验收、`out_of_scope`；
4. `prd/REGISTRY.json`：本图要引用的 `prd.id/rev/hash`；
5. 现有代码与模块边界：不要凭空发明新层；
6. `docs/TODO.md`：已知偏差，别把偏差写成新需求。

字段名、字段类型、`kind` 闭集、断言形状都以契约文档与校验器的 `fix` 行为准；
本片只讲**写图的顺序与取舍**，所以下面出现的键名是指路，不是字段表。

## 写图顺序

1. **scope**：本图负责哪些 REQ / AC。图纸按里程碑切分，不要在一张图里假装覆盖整份 PRD。
2. **layers / modules**：哪几层、谁负责什么、一个模块一个变更理由。`path_prefix` 只是模块→路径映射，**不是写集**。
3. **tasks / depends_on**：先画拓扑；`entry` 是唯一无依赖任务。
4. **每个任务的三件套**：交付物、可判定断言、语义禁区（写什么/不写什么见下三节）。
5. **steps**：先写能红的测试，再写实现，再跑验证；每步一条命令 + 期望退出码。
6. **done_when**：收口证据收集步骤，`fail` 写“看着绿但不算过”的反例。
7. **entrypoints / wiring**：每条边都要 e2e + negative；authority 必须被 `to` 引用。
   - **声明了 wiring 边就得有人走**：每个入口都要在它的 `created_by`（或经 wiring 可达的下游）
     任务里有一条步骤真的执行该入口的 `invoke`，否则 `E_WIRING_UNWALKED`——先画边、再补步，
     或者干脆删掉没人走的边。
   - red 步的 `run.cmd` 要真的走到 `expect` 点名的那条边（`E_STEP_INTENT`）；怎么算走到、反例与可照抄样板见 `docs/DRAWING-CODES.md` 的「怎么让 run.cmd 走到点名的边」。
   - `modules[].id` 用文件级模块；包初始化不要单列 `id=__init__`，原因与替代写法见同文档的「包初始化不是模块」。
8. **check 循环**：`--stage list` 到 0，再交给操作员确认；full 通过后由校验器落产物。

### 八问：`declarations.checklist` 必须固定顺序

任务写 `declarations.checklist` 时，它是**固定 8 项**的 `{"q","ref"}` 对象数组，顺序就是
位置（`src/codist/checklist.py` 的 `QUESTIONS`）：
`属主` / `错误码` / `顺序` / `幂等` / `锁` / `配置` / `确定性` / `证据`。

- `q` 必须逐字等于这八个名字；顺序参与判定，不能换位、不能只写其中几项。
- `ref` 至少一个，且每个 token 必须是本图 `scope` 里的 `REQ-nn` / `AC-nn`，或本图某任务
  `declarations.decisions[].id` 的 `DEC-nn`；指不到报 `E_CHECKLIST_DANGLING`。
- 缺项 / 空答案 / 顺序错报 `E_CHECKLIST_MISSING`；第九项没有位置，报
  `E_FIELD_OUT_OF_RANGE`。

可直接照抄的形状（`ref` 换成你图 scope 与 decisions 里真实存在的编号）：

```json
"declarations": {
  "checklist": [
    {"q": "属主", "ref": "REQ-61"},
    {"q": "错误码", "ref": "REQ-25"},
    {"q": "顺序", "ref": "REQ-21"},
    {"q": "幂等", "ref": "REQ-61"},
    {"q": "锁", "ref": "REQ-101"},
    {"q": "配置", "ref": "REQ-77"},
    {"q": "确定性", "ref": "REQ-80"},
    {"q": "证据", "ref": "AC-80"}
  ]
}
```

### 步骤命令的解析范围（`@7` 起）

`steps[].run.cmd` 不只要“可移植”，还要能解析到下面三类之一，否则报
`E_STEP_CMD_UNRESOLVED`（`drawing_selfproof.py` 的 `_resolves` / `RUNNER_WHITELIST`）：

1. 本图某个入口的 `invoke` 同签名命令（`e2e.cmd` 默认与 `invoke` 同签名；解析键以
   `invoke` 为准）；
2. 本图 `architecture.modules[].path_prefix` 映射出的模块名（`codist.demo` 或它的子模块）；
3. 运行器白名单：目前只有 `unittest`（`{python} -m unittest ...`）。

`{python} -m compileall tests` 被拒是**合同正确，不是误判**：`compileall` 既不是入口、
也不是本图声明模块、也不在运行器白名单。脚手架验收要写成合法的 unittest 探针；下面
两步与入口 `EP-01` 的 `invoke` 逐字同一条命令（`EP-01` 必须真实写在本图里）：

```json
{"n": 1, "do": "先写脚手架测试 tests.test_scaffold.Case.test_import", "intent": "red",
 "expect": "EP-01 的 test_import 报 ModuleNotFoundError: codist.newmod",
 "run": {"id": "C-01", "cmd": "{python} -m unittest tests.test_scaffold.Case.test_import", "expect_exit": 1}}
{"n": 2, "do": "实现包骨架后同一探针转绿", "intent": "green",
 "expect": "EP-01 的 test_import 退出 0",
 "run": {"id": "C-02", "cmd": "{python} -m unittest tests.test_scaffold.Case.test_import", "expect_exit": 0}}
```

red 的 `expect` 必须点名一条断言（示例里的 `test_import`）；只写“退出 1”会被
`E_STEP_RED_NOT_TEST` 拒。green 的 `expect` 也要落到可观察 token（测试目标 / 入口 / 退出码）。

### 当前 `@7` 必读判据

- 图纸必须写成 UTF-8（无 BOM）；PowerShell 5.1 不要用默认 `>` / `Out-File` 写中文，默认编码不符合要求，中文在写入链路中可能变成 `?`。
  PowerShell 7 用 `Set-Content -Encoding utf8`；5.1 的同名选项会加 BOM，改用 Python `write_text(..., encoding="utf-8")`。
  八问的 `q` 按固定位置逐字比较；RUN10B 首轮因编码损坏报了 64 条 `E_CHECKLIST_MISSING`，遇到同类错误先查编码再改内容。
- 红灯用真测试（`unittest` 或 `tests/` 探针），`expect` 点名断言：命令不是真测试或未点名断言报 `E_STEP_RED_NOT_TEST`；`expect_exit=0` 报 `E_STEP_INTENT`（另报 `E_RED_EXPECT_ZERO`）；实现后再用同一条命令转绿。
- 每条接线负例填 `negative.error_code`（缺码报 `E_WIRING_NO_NEGATIVE_CODE`，不在全仓错误码并集报 `E_WIRING_NEGATIVE_CODE_UNKNOWN`），并核对实际拒绝：码在闭集里不等于这条边真会返回它。
- 在本任务步骤的 `expect` 里逐个用 `AC-xx/cN` 点名认领的每个 case（漏掉报 `E_AC_CASE_UNPROVEN`），收口再核对实际执行。
- 每项消费找一个合规生产者：跨任务的生产者须在 `depends_on` 传递闭包内（`E_CONSUME_OUTSIDE_DEPENDENCY`）；同任务步骤消费时，`produces[].step` 填生产步的 `run.id`，且该步 `n` 严格早于消费步；同任务交付物级 `consumes` 没有步号，仍须有任一有效 `produces[].step`（同任务生产步证据不合规则报 `E_STEP_CONSUMES_BEFORE_PRODUCE`）。
- `e2e.cmd` 优先与 `invoke` 同签名；真实 CLI 若走 covers 出口，核对 `e2e.target` 是单个 `tests.x[.Case[.method]]` 点分名（只用 ASCII 字母、数字、下划线和点），
  `e2e.cmd` 去首尾空白后逐字等于 `{python} -m unittest <target>`（不加选项），`e2e.covers` 去首尾空白后等于 `invoke` 模块或以该模块名加点开头（否则 `E_E2E_MISMATCH`），且 `covers` 只是声明，要查实际执行和覆盖。

完整语义与反例见 `docs/DRAWING-CODES.md` §8.16/§8.21/§8.22 与 `skills/codist-flow/SKILL.md` 的「写证据」节。
**一次只加载一片**：本片配合码表足够写完并过 `--stage list`，要照抄样板才另查 flow。

### M7B 对齐流、冲击锥与老图继承

- **冲击锥（`codist.impact_cone`）**：凡 `(prd_rev, arch_rev)` 新对修改或删除既有 REQ/AC，必须先落 `codist/impact@2`（`{python} -m codist.impact_cone record --help` 生成、`{python} -m codist.impact_cone check` 校验；`codist/impact@1` 只读兼容，禁止新建）。`cone.inputs[]` 按 `(kind, id, rev, hash)` 字典序钉死上下对 PRD/ARCH 及记录时刻全部已注册图纸最新版本，`check` 与四点位只按清单重算，后续改源码或注册无关新图不改变 `cone.sha256`（不符报 `E_IMPACT_CONE_MISMATCH`，`three_defenses.contract_break` 漏答 `second_order` 或证据缺失报 `E_IMPACT_CONE_UNANSWERED`）。
- **对齐流与局部隔离**：缺失/失效记录或 `cone.status != "complete"` 时常规 `build`/`fix` 全冻结（`E_ALIGNMENT_REQUIRED`）；`complete` 时仅冻结与待对齐集合相交的目标；收敛动作（`impact_cone record`、`arch register`、`milestones confirm`、`{python} -m codist.drawing amend --help` 带 `--reason align`、`align` 任务派工与评审）永久放行。记录后新建的独立 `drawing_id` 可认领被改 REQ，但跨图 `ref`/`depends_on` 指向待对齐集合仍拒；锥内图新版本或改动锥覆盖条款的既有图新版本必须走 `--reason align`。
- **`align` 任务与 `declarations.retires`**：`TASK_KINDS` 含 `align`；`@7` 下 `align` 任务必填非空 `declarations.retires` 对象数组，仅允许四种谓词：`absent_symbol`（`path`+`symbol`，收口 AST 验删）、`absent_literal`（`path`+长度 ≥3 的 `literal`）、`absent_file`（`path`）、`additive_only`（纯增量，改/删既有条款报 `E_ALIGN_RETIRE_REQUIRED`）。注册期豁免 `align` 目标 AC 可达检查，收口必验目标 AC 实跑通过且所列 `retires` 全成立。
- **老图 `amend` 的 `legacy_schema`**：老图升顶层 `@7`（`revision >= 2`）时，未改动历史任务可标 `legacy_schema`（须低于顶层且等于父快照版本），去键后与父快照同名任务逐字节一致才按父版规则验；篡改、新增任务或 `rev1` 使用报 `E_LEGACY_TASK_MODIFIED` / `E_FIELD_UNKNOWN`。施工期仅 `{python} -m codist.arch check arch/ARCH-0001.md` 对已登记 `planned` 落盘模块报 `W_ARCH_PLANNED_MATERIALIZED`（warning，exit 0），注册与收口仍严格。
- **双锚例外**：三张原绑 `arch_rev` 的 ARCH 例外表（`arch/layers-allowlist.json`、`arch/clock-allowlist.json`、`arch/ratchet.json` 行内 `due`）统一用 `M<N>[A-Z]?@YYYY-MM-DD`，里程碑已收口或日期已过即逾期，新增整数报 `E_DEBT_DUE_BINDS_REV`；四张日期表（`REVIEW-DEBT`/`P2-DEBT`/`RUN-DEBT`/`PORTABILITY-EXEMPTIONS`）保持 `YYYY-MM-DD`。

## 交付物是边界，不是步骤

一件交付物描述“任务结束后多出来的那个边界”：符号、命令、产物、收据——能被下一个任务
**消费**的东西。写清它的形状（签名、格式或不变量），不写“内部用哈希表”。
没人消费的交付物是死代码；`shape` 写成“实现账本轮转”这类步骤话术，验收时无法判定。

## 断言要有证据，且一条只证明一件事

- `machine` 断言必须绑本任务真实存在的步骤，并且该步骤在 `done_when.evidence` 里；
- `manual` 断言不绑步骤，要写清评审看哪份产物/哪个字段；
- 负例单独写一条；命令绿不等于语义对，断言里要写输入/输出/负例，不能只写“退出 0”。

## 语义禁区（must_not）

写“本任务不许改变的语义”，例如：不得改变账本封套与哈希输入、不得新增事件类型、
失败时不得写 registry/产物、不得把签名纳入内容哈希。路径禁区写顶层 `forbidden`，
不要把文件清单塞进 `must_not`。

## 自检与修复循环

```text
{python} -m codist.drawing check --stage list drawings/DRW-0001.md
```

- `0`：通过；`2`：有 findings；`3`：内部/调用错误；`4`：账本被占用，稍后重试。
- 每个 finding 有 `code`、`path`、`message`；人类可读输出还带 `fix`。按 `path` 改机器块，不要改校验器求绿。
- list 阶段不要求签名、不写盘，但已核对 PRD 正文/registry/账本/产物；PRD 没注册就先注册。
- full 阶段要求 `confirmation.by = operator`（或带 `capability_ref` 的 supervisor），通过后才写产物。
- **不要自己签 operator**；签名是人的动作。

## 常见现象（码表在 `docs/DRAWING-CODES.md`，这里只列现象）

- 任务只有 `traces` 和命令：没写交付物/断言 → 补交付物与断言。
- 交付物缺字段或写成空数组 → 校验器报缺字段类码；至少写 1 条交付物。
- 断言指向不存在的步骤，或该步骤不在 `evidence` 里 → 改用真实步骤并加进收口证据。
- manual 断言绑了步骤 → 删掉绑定，写清评审检查点。
- 同任务内 id 重复 → 重新编号。
- 标题/形状/断言太长，或语义禁区超过条数上限 → 按 message 缩短，该拆任务就拆。
- 任务引用 scope 外条目 → 加进 scope，或留给对应里程碑。
- 能力没人调用 → 加 wiring，或删能力。
- 集成任务没覆盖全部入口 → 补依赖与 e2e 命令。

## 不该做的事

- 不写**写集**：不列“允许修改的文件”，不按文件分配任务；`path_prefix` 不是权限。
- 不复刻 DF 的 owner/lease/收据/逐文件清单；那些会锁死工人。
- 不把 PRD 正文搬进图纸；只引用 id。
- 不用 prose 代替机器字段；prose 只解释。
- 不为了让 check 变绿而删掉负例、缩小 scope 或把断言改成“退出 0”。
- 已登记内容不许原地改写；机器块一改就升 revision，并重新确认。
- 不一次加载两片：本片到 `drawing check` 退出 0 为止。
