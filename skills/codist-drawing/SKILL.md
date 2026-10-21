---
name: codist-drawing
description: 写或修改 codist 施工图纸（codist/drawing@1）时使用。从已注册 PRD 拆任务，写清交付物、可判定断言、语义禁区与接线合同，并用 codist.drawing check 迭代到 0。
---

# 写 codist 施工图纸

> 状态：**草稿**。等开发进度上来、需要真实 agent 测试时，必须补齐 frontmatter、触发条件、输入输出、完整示例与端到端演练，再当正式 skill 发布；见 `docs/TODO.md`。

## 何时使用

- 已有一份**已注册**的 PRD（`prd/REGISTRY.json` 有 rev/hash），要为某个里程碑写图纸；
- 已有图纸要升 revision（机器块一改就必须升）；
- 评审要求补任务级交付物或断言。

不用于：写 PRD、改账本事件、改代码。图纸只回答"怎么接、交付什么、怎么证明"。

## 开始前先读

1. `reqdiscuss/codist/DRAWING.draft.md`：字段与码表的唯一契约；
2. `prd/<id>.md` 的机器块：需求、验收、`out_of_scope`；
3. `prd/REGISTRY.json`：本图要引用的 `prd.id/rev/hash`；
4. 现有代码与模块边界：不要凭空发明新层；
5. `docs/TODO.md`：已知偏差，别把偏差写成新需求。

## 写图顺序

1. **scope**：本图负责哪些 REQ / AC。图纸按里程碑切分，不要在一张图里假装覆盖整份 PRD。
2. **layers / modules**：哪几层、谁负责什么、一个模块一个变更理由。`path_prefix` 只是模块→路径映射，**不是写集**。
3. **tasks / depends_on**：先画拓扑；`entry` 是唯一无依赖任务。
4. **每个任务的三个合同字段**：`deliverables`、`expected`、`must_not`（下一节）。
5. **steps**：先写能红的测试，再写实现，再跑验证；每步一个 `run{id,cmd,expect_exit}`。
6. **done_when**：`evidence` 收集步骤 run；`fail` 写"看着绿但不算过"的反例。
7. **entrypoints / wiring**：每条边都要 e2e + negative；authority 必须被 `to` 引用。
8. **check 循环**：`--stage list` 到 0，再交给操作员确认；full 通过后由校验器落产物。

## 每个任务必须写什么

| 字段 | 写什么 | 不写什么 |
|---|---|---|
| `traces` | 本任务覆盖的 REQ / AC；必须在 `scope` 内 | 复制需求原文 |
| `deliverables` | 任务结束后多出来的**边界**：符号、命令、schema、产物、收据 | "实现 X"、"改几个文件" |
| `expected` | 哪条 run / 哪次评审证明哪条性质 | "测试通过"、"请检查" |
| `must_not` | 本任务不许改变的**语义** | 路径禁区（那属于 `forbidden[]`） |
| `steps` | 红→绿的可执行命令；每步一条 | 伪代码、长篇设计 |
| `done_when` | 收口证据 + 反例断言 | 把警告写成 PASS |
| `touches` / `declarations` | 持久化/并发/时钟等声明 | 不命中的关注点硬编 |

## `deliverables`：交付物是边界，不是步骤

每条 3–6 个，格式：

```json
{"id":"D-01","kind":"api","name":"fold(events)","shape":"list[Event] -> {tasks,current_task,progress}；按 task_id 排序","invariants":["不读文件","同输入 canonical 相等"]}
```

- `kind`：`api` / `type` / `schema` / `command` / `artifact` / `receipt`；
- `shape` 写签名、字段、格式或不变量；不写"内部用哈希表"；
- 交付物必须能被下一个任务**消费**；没人消费的交付物是死代码。

反例：`"shape": "实现账本轮转"`——这是步骤，验收时无法判定。

## `expected`：每条断言都要有证据

每条 2–8 个：

```json
{"id":"X-01","kind":"machine","run":"C-07","assert":"rotate 失败注入时 current/HEAD 回滚，archive 无半成品"}
{"id":"X-02","kind":"manual","assert":"评审确认 8 MiB/20000 任一先到即轮转，归档永不自动删除"}
```

硬规则：

- `machine` 的 `run` 必须是本任务真实存在的 `steps[].run.id`；
- 该 run 还必须在 `done_when.evidence` 里——否则不算收口证据；
- `manual` 不绑 `run`，`assert` 要写清评审看哪份产物/哪个字段；
- 一条断言只证明一件事；负例要单独写；
- 命令绿不等于语义对：断言里要写输入/输出/负例，不能只写"exit 0"。

## `must_not`：语义禁区

2–4 条，例如：

- 不得改变 11 字段封套、哈希输入或 `prev_hash` 规则；
- 不得新增事件类型；
- 失败时不得写 registry/产物；
- 不得把 `confirmation` 纳入内容哈希。

路径禁区写顶层 `forbidden[]`，不要把文件清单塞进 `must_not`。

## 自检与修复循环

```text
{python} -m codist.drawing check --stage list drawings/DRW-0001.md
```

- `0`：通过；`2`：有 findings；`3`：内部/调用错误；`4`：账本被占用，稍后重试。
- 每个 finding 有 `code`、`path`、`message`；人类可读输出还带 `fix`。按 `path` 改机器块，不要改校验器求绿。
- list 阶段不要求签名、不写盘，但已核对 PRD 正文/registry/账本/产物；PRD 没注册就先注册。
- full 阶段要求 `confirmation.by = operator`（或带 `capability_ref` 的 supervisor），通过后才写 `rev<n>.json`、`REGISTRY.json` 和 `drawing.validated`。
- **不要自己签 operator**；签名是人的动作。

## 常见错误

| 现象 | 原因 | 改法 |
|---|---|---|
| 任务只有 `traces` 和命令 | 没写交付物/断言 | 补 `deliverables` + `expected` |
| `E_FIELD_MISSING /tasks/0/deliverables` | 缺字段或空数组 | 至少 1 条交付物 |
| `E_EVIDENCE_UNKNOWN /expected/0/run` | run 不存在或不在 evidence | 改用真实 run，并把它加进 `done_when.evidence` |
| `E_TYPE_MISMATCH /expected/0/run` | manual 断言绑了 run | 删 `run`，写清评审检查点 |
| `E_ID_DUPLICATE` | D-/X- id 重复 | 同任务内重新编号 |
| `E_FIELD_OUT_OF_RANGE` | 标题/形状/断言太长，或 must_not 超过 5 条 | 按 message 缩短；任务该拆就拆 |
| `E_TRACE_OUT_OF_SCOPE` | 任务引用了 scope 外条目 | 加进 scope，或留给对应里程碑 |
| `E_ORPHAN_AUTHORITY` | 能力没人调用 | 加 wiring，或删能力 |
| `E_INTEGRATION_NOT_LAST` | 集成任务没覆盖全部入口 | 补依赖与 e2e 命令 |

## 不该做的事

- 不写**写集**：不列"允许修改的文件"，不按文件分配任务；`path_prefix` 不是权限。
- 不复刻 DF 的 owner/lease/收据/逐文件清单；那些会锁死工人。
- 不把 PRD 正文搬进图纸；只引用 id。
- 不用 prose 代替机器字段；prose 只解释。
- 不为了让 check 变绿而删掉负例、缩小 scope 或把断言改成"退出 0"。
- 已登记内容不许原地改写；机器块一改就升 revision，并重新确认。
