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
