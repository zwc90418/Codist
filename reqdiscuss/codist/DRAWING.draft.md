# 施工图纸契约（草稿）

> 状态：**草稿**。除 §11 外均已定。
> 依据：`AGENTS.md` 三条硬规矩、`reqdiscuss/codist/REQUIREMENTS.draft.md`、`docs/PRD.draft.md`、2026-10-19 图纸讨论。
> 读者：写图纸的 agent、校验器实现者、评审者。
> 写图 agent 的速查与检查清单：`skills/codist-drawing/SKILL.md`。

## 0. 一句话

PRD 说"要什么"，图纸说"**怎么接**"。每一条调用边、每一个入口的端到端命令、每一项能力的消费方，都写在机器块里；写不出来，就说明还没设计完。

## 1. 与 PRD 的分工

| 事实 | 权威 |
|---|---|
| 需求 / 验收 / 不做什么 | PRD 机器块（`codist/prd@2`） |
| 任务拆分 / 依赖 / 接线 / 层与模块 / 上限 | 图纸机器块（`codist/drawing@1`） |
| 任务状态 / 证据 | 账本（事件流） |

图纸**不复制**需求正文，只引用 `req_refs` / `ac_refs`。

## 2. 文件与产物

```
drawings/DRW-0001.md            源：正文 + 一个机器块
drawings/DRW-0001.rev1.json     校验器独占写；失败不产生
drawings/REGISTRY.json          校验器独占写，只追加
```

- **不写写集。** 图纸只列 `forbidden[]`（**可为空**）+ 模块边界 + 上限。理由：写集会逼模型把新职责塞进已列出的文件，正是"大文件/上帝类型"的来源；而串联施工后，写集的并发隔离用途已经消失。
- 围栏 ` ```codist-drawing `，恰好一个；UTF-8、LF、无 BOM。
- 正文自由；机器块是唯一契约。正文改不升 revision，**机器块一改必须升**。

**写图顺序**（照这个顺序不容易返工）：

1. 先定 `layers` 与 `modules`（哪几层、谁负责什么、一个模块一个变更理由）；
2. 再列 `tasks` 与 `depends_on`（拓扑里只有一张图）；
3. 再画 `entrypoints` 与 `wiring`（先入口，再边）；
4. 最后按 `touches` 补 `declarations`；
5. `check` 循环到 0，再写 json。

## 3. 图级字段

| 字段 | 类型 | 必填 | 约束 |
|---|---|---|---|
| `schema` | str | 是 | `"codist/drawing@1"` |
| `drawing_id` | str | 是 | `^DRW-\d{4}$` |
| `revision` | int | 是 | ≥1，必须 = 已有最大 + 1 |
| `title` | str | 是 | 1–80 字 |
| `milestone` | str | 是 | `^M\d{1,2}$`，对应 PRD 交付顺序 |
| `prd` | obj | 是 | `{id, rev, hash}`，hash 必须与 `prd/REGISTRY.json` 一致 |
| `scope` | obj | 是 | `{req_refs[], ac_refs[]}`，本图负责覆盖的需求/验收；见 3.3 |
| `entry` | str | 是 | 某个 `task_id`，且是**唯一**无依赖的任务 |
| `architecture` | obj | 是 | 见 3.1 |
| `tasks` | obj[] | 是 | ≥1，见 4 |
| `forbidden` | str[] | 是（可空） | 仓库相对 POSIX 路径或 glob；绝对路径、盘符、`..` 一律拒 |
| `confirmation` | obj | 正式必填 | `{by:"operator"\|"supervisor", at, drawing_hash, capability_ref?}`，见 3.2 |

### 3.1 `architecture`

| 字段 | 必填 | 形状 |
|---|---|---|
| `layers` | 是 | `[{id, may_depend_on[], must_not_depend_on[]}]` |
| `modules` | 是 | `[{id, layer, path_prefix?, responsibility, change_reason}]` |
| `forbidden_edges` | 是（可空） | `[{from, to, reason}]` |
| `ceilings` | 是 | `{file_lines, type_members, method_lines}`，正整数 |
| `entrypoints` | 是 | `[{id:"EP-01", kind:"cli\|http\|loop\|event", created_by, invoke, auth, limits{timeout_s}, e2e{cmd, expect_exit}}]` |
| `wiring` | 是（可空） | `[{id:"W-01", from, to, negative_case, e2e{...}, negative{...}}]` |
| `resident` | 否 | `{shutdown, health, heartbeat_s}`；有常驻进程时必填 |
| `adr` | 否 | `[{id:"ADR-001", decision, reversible}]` |

节点命名：入口写 `entrypoint:EP-01`；能力写 `模块id#符号`，如 `ledger.io#rotate`。

### 3.2 确认（谁签收）

| 产物 | 允许的 `by` | 说明 |
|---|---|---|
| PRD | **只能是 `operator`** | 需求只能人确认；`supervisor` 一律 `E_CONFIRMATION_BY_INVALID` |
| 图纸 | `operator` 或 `supervisor` | 督导代确认必须带 `capability_ref`，且授权范围覆盖这张图 |

- **图纸 worker 和施工 worker 是同一种派发**：都走 dispatch，所以"确认"本身就是一次可被授权、可被审计的派发（`kind:"confirm"`）。
- 督导代确认只代表"图纸与已确认 PRD 一致、字段完整、接线成立"，**不授权它改需求**；需求变了就回 PRD 再走人确认。
- `drawing_hash` 的计算**不含 `confirmation` 本身**（签名不进哈希），见 §9。

### 3.3 `scope`：图纸按里程碑切分，覆盖按图判定

一份 PRD 覆盖整体，图纸按里程碑切分（`docs/PRD.draft.md` §7）。因此"每条需求/验收都有任务覆盖"必须在**本图负责的范围**内判定，否则第一张 M1 图纸永远无法通过。

- `scope.req_refs` / `scope.ac_refs` 是本图声明负责的需求与验收，均非空、不重复；
- 任务的 `traces.req_refs` / `traces.ac_refs` 必须落在 `scope` 内，越界报 `E_TRACE_OUT_OF_SCOPE`；
- `scope` 里每一条都必须至少被一个任务覆盖，否则 `E_TRACE_REQ_UNCOVERED` / `E_TRACE_AC_UNCOVERED`；
- `scope` 之外的条目由后续里程碑的图纸负责；跨图总覆盖由 `drawings/REGISTRY.json` 汇总，不在单图校验里假装完成。
- `milestone` 只用于定位与汇总，不参与 `drawing_hash` 之外的特殊规则（它就在哈希里）。

**范围不能靠删任务缩小**：`scope` 是显式声明，评审 pass 1 会对照 PRD 的交付顺序检查它是否漏项。

## 4. 任务块

| 字段 | 必填 | 约束 |
|---|---|---|
| `task_id` | 是 | `^T\d{2}$`，全图唯一 |
| `title` | 是 | 1–80 字 |
| `kind` | 是 | `build` / `fix` / `integration` |
| `depends_on` | 是（可空） | task_id 数组；全图无环 |
| `order_reason` | 否 | 一句话解释为什么是这个顺序 |
| `prerequisite` | 是 | 谓词数组：`task_accepted(T01)` / `command_pass(cmd)` / `path_exists(p)` / `env(K=V)` / `prd_registered(PRD-0001,1)` |
| `steps` | 是 | `[{n, action, run{id, cmd, expect_exit}, expect?, intent?:"red\|green"}]`；`n` 从 1 连续 |
| `done_when` | 是 | `{evidence:[run.id], fail:[字符串，≥1]}`；`evidence` 必须包含所有 machine `expected.run` |
| `deliverables` | 是 | `[{id:"D-01", kind, name, shape, invariants?}]`，≥1；见 §4.1 |
| `expected` | 是 | `[{id:"X-01", kind:"machine\|manual", run?, assert}]`，≥1；machine 必须绑定本任务的 run |
| `must_not` | 是 | 非空字符串数组，1–5 条；本任务的**语义**禁区，不是路径写集 |
| `traces` | 是 | `{prd:{id,rev,hash}, req_refs[], ac_refs[]}` |
| `touches` | 是（可空） | 触发器数组，见 §5 |
| `declarations` | 是 | 见 §5；`authority_of` 对 build/fix 必填 |

**`done_when.fail` 是反例断言**：什么情况看着绿但不算完成（例如"C-02 退出 0 但 `index.json` 未更新"）。空数组直接拒——这一条是从上一代"不得把警告写成 PASS"学来的，但改成了字段。

### 4.1 `deliverables` / `expected` / `must_not`：任务到底交付什么

PRD 的 AC 是**产品级结果**（"verify 通过"），不是任务级接口。只引用 AC，工人仍要自己发明"这个任务结束后世界上多了哪个符号、什么形状"。三个字段就是补这一段，**不是**写集：

| 字段 | 回答的问题 | 不接受的写法 |
|---|---|---|
| `deliverables` | 任务结束后多了什么可被别人消费的东西？ | "实现轮转逻辑"（这是步骤，不是交付物） |
| `expected` | 哪条命令/哪次评审能证明它真的成立？ | "测试通过"（没绑 run，也没说测什么） |
| `must_not` | 这个任务明确不许改变什么语义？ | "不要改太多"（不可判定） |

**`deliverables[]`**：

| 字段 | 约束 |
|---|---|
| `id` | `^D-\d{2}$`，同任务内唯一 |
| `kind` | `api` / `type` / `schema` / `command` / `artifact` / `receipt` |
| `name` | 符号、命令、文件或收据名，1–120 字；如 `ledger_model.fold(events)` |
| `shape` | 签名 / 字段 / 格式 / 不变量的**边界描述**，1–300 字；不写实现步骤 |
| `invariants` | 可选，1–5 条短句；必须是可判定的性质 |

交付物是**边界**：T01 交付 `fold(events)` 的返回形状，不规定内部怎么循环；T02 交付 `HEAD.json` 的字段，不规定用什么临时文件库。

**`expected[]`**：

| 字段 | 约束 |
|---|---|
| `id` | `^X-\d{2}$`，同任务内唯一 |
| `kind` | `machine` / `manual` |
| `run` | `machine` 必填，且必须是本任务 `steps[].run.id` 之一；该 run 还必须在 `done_when.evidence` 里 |
| `assert` | 1–300 字，写"什么输入/什么输出/哪条负例"，不写"请检查" |

- `machine`：由某条命令的退出码与测试夹具证明；命令必须是真跑，不是被 mock 的壳。
- `manual`：由评审 pass 1 或 pass 3 的检查点证明；不绑 run，`assert` 要写清评审看什么。
- 一条 `expected` 只证明一件事；不要把"功能 + 性能 + 安全"塞进一条。

**`must_not[]`**：语义禁区，例如"不得改变 11 字段封套""不得新增事件类型""失败时不得写 registry"。路径禁区仍由顶层 `forbidden[]` 管；两者不能互相替代。

> 这三个字段是**任务合同**，不是 DF 的写集/收据：不列允许修改的文件，不要求 owner/lease，不新增审批步骤。规模建议每个任务 3–6 条 `deliverables`、2–8 条 `expected`；超过就说明任务该拆了。

**命令可移植**：所有 `run.cmd` / `e2e.cmd` / `invoke` 一律写 `{python} -m ...`，路径只写仓库相对 POSIX 路径；不写裸 `python`、绝对解释器路径、盘符或 `~`（`E_CMD_NOT_PORTABLE`）。规则见 `reqdiscuss/codist/REQUIREMENTS.draft.md` §3.4。

## 5. 触发器 → 声明

| `touches` | 必填 `declarations` | 说明 |
|---|---|---|
| `persistence` | `idempotency{key[], unique[], transaction}` | 写操作必须有幂等键与事务边界 |
| `concurrency` | `concurrency{invariants[], strategy, lock_scope}` | 按不变量选锁 |
| `time` | `time{clock, tz, snapshot}` | 时钟可注入 |
| `config` | `config[]{name, source, default, runtime}` | 运行时加载，不写死编译期常量 |
| `state` | `states[]{from, to, authority}` | 状态转移只在领域层 |
| `output` | `determinism{sort_keys, clock, input_hash}` | 输出可复现 |
| `typing` | `new_types[]{name, kind}` | 标识符/状态用领域类型或枚举 |
| `errors` | `error_taxonomy[]` | 闭集：`input` / `conflict` / `not_found` / `business_reject` / `system` / `retryable` |
| `retire` | `retire[]{path, deadline_event}` | 旧路径必须有退役点 |
| `contract` | `contracts[]{name, version, breaking}` | 破坏性变更升版 |

不适用时写 `{"status":"na","reason":"..."}`；理由为空直接拒。

**为什么是触发器而不是 23 个必填项**：不碰这个关注点的任务不该被迫编内容；一旦 `touches` 命中，就必须给出可判定的声明。

## 6. 接线合同（"绿灯跑不起来"的解药）

三条硬规则：

1. **每个入口**必须有 `e2e{cmd, expect_exit}`，且必须是真跑入口命令，不是单测。
2. **每条 wiring** 必须有 `e2e` 和 `negative`：负例是"畸形输入必须被拒绝"，不是"能跑通"。
3. **每项 `authority_of`** 必须至少被一条 wiring 的 `to` 引用——没人调用的能力就是死代码。

两条结构要求：

- `from` / `to` 必须解析到 `entrypoint:<id>` 或某个任务的 `authority_of`，否则悬空。
- **0 或 1 个** `kind:"integration"` 任务：0 个允许（小图）；有则恰好 1 个，必须依赖所有其他任务、`steps` 跑遍所有入口的 e2e；多于 1 个拒。单任务全绿但拼不起来，就死在集成任务这一关。

## 7. 校验与错误

### 7.1 入口与退出码

```
{python} -m codist.drawing check --json drawings/DRW-0001.md
```

`--stage list` 用于确认前自检：跑除 `confirmation` 之外的全部检查，不写 json / registry / 账本。默认 `--stage full` 才要求签名并在通过后落产物。

`0` pass / `2` reject / `3` 内部错误（**不产生 json**） / `4` 账本被占用（可重试）。

### 7.2 错误对象：agent 靠它改

```json
{
  "code": "E_ARCH_DECL_MISSING",
  "path": "/tasks/1/declarations",
  "message": "T02 的 touches 含 persistence，但缺少 idempotency",
  "fix": "在 /tasks/1/declarations 增加 idempotency，例如 {\"key\":[\"seq\"],\"unique\":[\"seq\"],\"transaction\":\"单写者锁内一次 append\"}",
  "ref": "reqdiscuss/codist/DRAWING.draft.md#5"
}
```

四条硬要求：

1. **每个码都必须有 `fix`**，且 fix 必须点名"加哪个字段 / 删哪条边 / 改成什么形状"；"请检查配置"这类空话视为缺陷。
2. `fix` 里的示例值**可以直接粘贴**。
3. `path` 是 JSON Pointer，agent 按路径定位。
4. `tests/test_codes_have_fix.py` 断言：码表里每个码都有 fix 模板，且每个码至少有一个 fixture 能触发它。

### 7.3 修复循环

```
check → 读 fix → 改机器块 → 再 check → … → exit 0 → 写 json
```

校验器**不自动改文件**：它只给路径和改法。这样"谁改了什么"仍留在 Git 里。

### 7.4 顺序与短路

结构 → 标识 → 图 → 架构 → 接线 → 一致性。只有**结构**错会短路（避免噪音）；其余一次给全。

## 8. 码表（48 个，全部 block）

### 8.1 结构（10）

| 码 | 触发 | fix |
|---|---|---|
| `E_BLOCK_MISSING` | 找不到 ` ```codist-drawing ` 围栏，或围栏内为空 | 加一个围栏，块内放 JSON |
| `E_BLOCK_DUPLICATE` | 围栏多于一个 | 只保留一个，删掉其余 |
| `E_BLOCK_NOT_JSON` | 围栏内不是合法 JSON | 用 `{python} -m json.tool` 校验后重贴 |
| `E_DOC_BOM` | 文件以 BOM 开头 | 另存为 UTF-8 无 BOM |
| `E_SCHEMA_UNKNOWN` | `schema` 不等于 `codist/drawing@1` | 改成 `"codist/drawing@1"` |
| `E_FIELD_MISSING` | 必填字段缺失 | 按 `path` 指向的位置补字段 |
| `E_FIELD_UNKNOWN` | 出现未定义字段 | 删掉，或改成正确字段名（常见：`deps`→`depends_on`） |
| `E_TYPE_MISMATCH` | 类型不符 | 按 message 改成声明的类型 |
| `E_FIELD_OUT_OF_RANGE` | 长度、条数或取值范围越界 | 按 message 改正；如标题 ≤80 字、deliverable.shape ≤300 字、must_not 1–5 条 |
| `E_SCOPE_EMPTY` | `scope` 缺失、为空，或 req/ac 有一侧为空 | 补 `scope{req_refs:[...],ac_refs:[...]}`，列出本图负责的条目 |

### 8.2 标识（4）

| 码 | 触发 | fix |
|---|---|---|
| `E_ID_FORMAT` | id 不合正则 | 改成 `DRW-0001` / `T01` / `EP-01` / `W-01` 形状 |
| `E_ID_DUPLICATE` | 同类 id 重复 | 重新编号，并同步所有引用 |
| `E_REVISION_NOT_MONOTONIC` | `revision` ≠ 已有最大 + 1 | 改成现有最大 revision + 1 |
| `E_REVISION_REWRITTEN` | 同 revision 的机器块被改 | 升 revision，不要改旧版 |

### 8.3 图（6）

| 码 | 触发 | fix |
|---|---|---|
| `E_DEPENDS_UNKNOWN` | `depends_on` 指向不存在的任务 | 改 `depends_on`，或补上被依赖的任务 |
| `E_DEPENDS_CYCLE` | 依赖成环 | 删一条边；在 `order_reason` 写明为什么这个顺序 |
| `E_ENTRY_UNREACHABLE` | 有任务从 `entry` 不可达 | 让它依赖某个已连接任务，或删掉它 |
| `E_INTEGRATION_MULTIPLE` | 集成任务多于一个 | 只保留一个；其余改成普通 `build` |
| `E_INTEGRATION_NOT_LAST` | 集成任务没有覆盖全部任务 | 在它的 `depends_on` 补齐，并在 `steps` 加对应 e2e |
| `E_PRD_HASH_MISMATCH` | `prd.hash` 与 registry 不符 | 重跑 `codist prd check`，复制新的 `prd_hash` |

### 8.4 追溯（5）

| 码 | 触发 | fix |
|---|---|---|
| `E_TRACE_EMPTY` | 任务没有 req/ac 引用 | 补 `traces`，至少 1 个 req + 1 个 ac |
| `E_TRACE_UNKNOWN` | 引用了 PRD 里不存在的 id | 改引用，或先在 PRD 里补该条 |
| `E_TRACE_OUT_OF_SCOPE` | 任务的引用不在本图 `scope` 内 | 把该条加进 `scope`，或留给对应里程碑的图纸 |
| `E_TRACE_REQ_UNCOVERED` | `scope` 内某条需求没有任何任务覆盖 | 加任务，或把它挂到已有任务的 `traces` |
| `E_TRACE_AC_UNCOVERED` | `scope` 内某条验收没有任何任务覆盖 | 同上；每条 AC 至少一个任务 |

### 8.5 架构（8）

| 码 | 触发 | fix |
|---|---|---|
| `E_ARCH_DECL_MISSING` | `touches` 命中但缺对应声明 | 补 declaration；message 里点名缺哪个 |
| `E_ARCH_DECL_NA_NO_REASON` | 声明写 `n/a` 但没理由 | 补 `reason`：为什么不适用 |
| `E_ARCH_REF_UNKNOWN` | `modules` / `layers` 引用不存在的 id | 先在 `layers` / `modules` 里声明，或改引用 |
| `E_LAYER_VIOLATION` | 调用边违反层依赖 | 改调用方向，或改 `layers` 并写 ADR 说明 |
| `E_CEILING_INVALID` | `ceilings` 缺失或非正 | 填正整数，如 `{"file_lines":400,"type_members":15,"method_lines":60}` |
| `E_ORPHAN_AUTHORITY` | authority 没有任何调用方 | 加一条 wiring，或删掉这项能力 |
| `E_AUTHORITY_DUPLICATE` | 同一 authority 被两个任务声明 | 只留一个，另一个改成消费方 |
| `E_AUTHORITY_EMPTY` | build/fix 任务没有 `authority_of` | 补：这个任务交付了什么能力 |

### 8.6 接线（4）

| 码 | 触发 | fix |
|---|---|---|
| `E_WIRING_DANGLING` | 边指向不存在的节点 | 改成已声明的 `entrypoint:EP-xx` 或 `模块#符号` |
| `E_WIRING_NO_E2E` | 边没有端到端命令 | 补 `e2e{cmd,expect_exit}`：真跑入口，不是单测 |
| `E_WIRING_NO_NEGATIVE` | 边没有负例 | 补 `negative{cmd,expect_exit}`：畸形输入必须被拒 |
| `E_ENTRYPOINT_NO_E2E` | 入口没有 e2e | 补 `e2e`，跑 `invoke` 那条命令 |

### 8.7 步骤（6）

| 码 | 触发 | fix |
|---|---|---|
| `E_STEP_NON_CONTIGUOUS` | `steps.n` 不是 1..N | 重排为 1..N |
| `E_STEP_NO_RUN` | 步骤没有可执行命令 | 补 `run{id,cmd,expect_exit}` |
| `E_DONE_WHEN_NO_FAIL` | `done_when.fail` 为空 | 写至少一条"看着绿但不算过" |
| `E_CMD_NOT_PORTABLE` | 命令含绝对路径、盘符、`~`，或用了裸 `python`/`pytest` | 改成 `{python} -m ...` + 仓库相对路径 |
| `E_RED_EXPECT_ZERO` | `intent=red` 却写了 `expect_exit: 0` | 改成 1，或去掉 `intent:red` |
| `E_RED_NO_EXPECT` | `intent=red` 却没有 `expect` 说明失败原因 | 补"失败且原因匹配"的具体原因 |

### 8.8 其他（2）

| 码 | 触发 | fix |
|---|---|---|
| `E_EVIDENCE_UNKNOWN` | `done_when.evidence` 引用了不存在的命令 id | 改成某个 step 的 `run.id` |
| `E_FORBIDDEN_INVALID` | `forbidden` 不是仓库相对路径 | 改成相对 POSIX glob，如 `".git/**"` |

### 8.9 确认与一致性（3）

| 码 | 触发 | fix |
|---|---|---|
| `E_CONFIRMATION_MISSING` | 正式校验时没有 `confirmation` | 补 `{"by":"operator","at":"<UTC>","drawing_hash":"<当前值>"}` |
| `E_CONFIRMATION_STALE` | `confirmation.drawing_hash` 与重算值不符 | 机器块改过了：把 `drawing_hash` 更新为重算值，并重新确认 |
| `E_CONFIRMATION_BY_INVALID` | PRD 署名不是 `operator`，或图纸署名 `supervisor` 但缺 `capability_ref` | 改成人确认；或补覆盖本图的 `capability_ref` |

> 这三个码由 PRD 与图纸两个校验器共用。

## 9. 生成的 json

```json
{
  "schema": "codist/drawing-json@1",
  "drawing_id": "DRW-0001",
  "revision": 1,
  "drawing_hash": "448a1ba3ea1e3917fe9e81d6e01f926eb0dbedd12a17b4978ec57b33a5ea6e5b",
  "prd": {"id": "PRD-0001", "rev": 1, "hash": "…"},
  "architecture": {"…": "原样，键序固定"},
  "tasks": ["按 task_id 排序的规范化副本"],
  "forbidden": [],
  "validator": {"name": "codist.drawing", "version": 1},
  "verdict": "pass"
}
```

- **确定性四条**：固定键序、`tasks`/`wiring` 按 id 排序、LF、无 BOM、零时间戳。
- `drawing_hash = sha256(canonical(机器块去掉 confirmation))`：**签名不进哈希**，所以确认这个动作不会改变被确认的内容。
- 同一输入重复校验，输出**字节一致**；失败不写文件。
- `drawings/REGISTRY.json` 追加 `{drawing_id, revision, drawing_hash, prd_hash, at}`。
- 账本事件：`drawing.validated{drawing_id, revision, drawing_hash, json_hash, prd{id,rev,hash}, task_ids[]}`。

## 10. 样例：`drawings/DRW-0001.md`

### 10.1 正文

```markdown
# 账本分段与归档（施工图）

## 依据

PRD-0001 rev1。需求与验收不在本图重复。

## 结构

三层：`domain`（纯函数：事件模型、链校验、fold）、`io`（段文件、快照、HEAD）、`cli`（入口）。
`domain` 不许碰 `io` 或 `cli`，靠 `layers` 的 `must_not_depend_on` 卡住。

## 接线

四条入口、七条调用边。每条边都有正例与负例，集成任务 T05 跑遍四条入口。

## 边界

禁写 `.git/**`、`docs/**`、`prd/**`。本图不改 PRD、不改事件格式。

## 不做什么

不压缩归档（见 PRD `out_of_scope`），不做跨设备同步。
```

### 10.2 机器块

```codist-drawing
{
  "schema": "codist/drawing@1",
  "drawing_id": "DRW-0001",
  "revision": 1,
  "title": "账本分段与归档",
  "prd": {
    "id": "PRD-0001",
    "rev": 1,
    "hash": "d14b56f96acf4676fb455c99b6235629ac294a9c99be09d8344a569a2867c4b5"
  },
  "entry": "T01",
  "architecture": {
    "layers": [
      {
        "id": "domain",
        "may_depend_on": [],
        "must_not_depend_on": [
          "io",
          "cli"
        ]
      },
      {
        "id": "io",
        "may_depend_on": [
          "domain"
        ],
        "must_not_depend_on": [
          "cli"
        ]
      },
      {
        "id": "cli",
        "may_depend_on": [
          "domain",
          "io"
        ],
        "must_not_depend_on": []
      }
    ],
    "modules": [
      {
        "id": "ledger.domain",
        "layer": "domain",
        "path_prefix": "src/codist/ledger",
        "responsibility": "事件模型、链校验、fold 纯函数",
        "change_reason": "事件或状态语义变化"
      },
      {
        "id": "ledger.io",
        "layer": "io",
        "path_prefix": "src/codist/ledger",
        "responsibility": "段文件、快照、HEAD 的读写",
        "change_reason": "存储布局或轮转策略变化"
      },
      {
        "id": "ledger.cli",
        "layer": "cli",
        "path_prefix": "src/codist/cli",
        "responsibility": "命令行入口与输出",
        "change_reason": "命令面变化"
      }
    ],
    "forbidden_edges": [
      {
        "from": "domain",
        "to": "io",
        "reason": "纯函数层不得触碰文件系统"
      },
      {
        "from": "domain",
        "to": "cli",
        "reason": "纯函数层不得依赖入口"
      }
    ],
    "ceilings": {
      "file_lines": 400,
      "type_members": 15,
      "method_lines": 60
    },
    "entrypoints": [
      {
        "id": "EP-01",
        "kind": "cli",
        "created_by": "T01",
        "invoke": "{python} -m codist.ledger rotate --force",
        "auth": "none",
        "limits": {
          "timeout_s": 30
        },
        "e2e": {
          "cmd": "{python} -m codist.ledger rotate --force",
          "expect_exit": 0
        }
      },
      {
        "id": "EP-02",
        "kind": "cli",
        "created_by": "T03",
        "invoke": "{python} -m codist.ledger fold --head-only",
        "auth": "none",
        "limits": {
          "timeout_s": 60
        },
        "e2e": {
          "cmd": "{python} -m codist.ledger fold --head-only --assert-equals-full",
          "expect_exit": 0
        }
      },
      {
        "id": "EP-03",
        "kind": "cli",
        "created_by": "T02",
        "invoke": "{python} -m codist.ledger verify --full",
        "auth": "none",
        "limits": {
          "timeout_s": 120
        },
        "e2e": {
          "cmd": "{python} -m codist.ledger verify --full",
          "expect_exit": 0
        }
      },
      {
        "id": "EP-04",
        "kind": "loop",
        "created_by": "T04",
        "invoke": "{python} -m codist.supervisor tick --once",
        "auth": "none",
        "limits": {
          "timeout_s": 10
        },
        "e2e": {
          "cmd": "{python} -m codist.supervisor tick --once",
          "expect_exit": 0
        }
      }
    ],
    "wiring": [
      {
        "id": "W-01",
        "from": "entrypoint:EP-01",
        "to": "ledger.io#rotate",
        "negative_case": "current 不存在时返回 2 并给出 missing_segment",
        "e2e": {
          "cmd": "{python} -m codist.ledger rotate --force",
          "expect_exit": 0
        },
        "negative": {
          "cmd": "{python} -m codist.ledger rotate --force --root tests/fixtures/readonly",
          "expect_exit": 2
        }
      },
      {
        "id": "W-02",
        "from": "ledger.io#rotate",
        "to": "ledger.domain#verify_chain",
        "negative_case": "HEAD 缺 head_hash 时 verify 拒绝",
        "e2e": {
          "cmd": "{python} -m pytest tests/test_rotate_verify.py -q",
          "expect_exit": 0
        },
        "negative": {
          "cmd": "{python} -m codist.ledger verify --full --tamper head",
          "expect_exit": 2
        }
      },
      {
        "id": "W-03",
        "from": "ledger.io#rotate",
        "to": "ledger.io#snapshot_rebuild",
        "negative_case": "快照写失败时段切换必须回滚并返回 2",
        "e2e": {
          "cmd": "{python} -m pytest tests/test_rotate_snapshot.py -q",
          "expect_exit": 0
        },
        "negative": {
          "cmd": "{python} -m codist.ledger rotate --force --fail-snapshot",
          "expect_exit": 2
        }
      },
      {
        "id": "W-04",
        "from": "entrypoint:EP-03",
        "to": "ledger.domain#verify_chain",
        "negative_case": "归档段被改一个字节后 verify 拒绝",
        "e2e": {
          "cmd": "{python} -m codist.ledger verify --full",
          "expect_exit": 0
        },
        "negative": {
          "cmd": "{python} -m codist.ledger verify --full --tamper archive",
          "expect_exit": 2
        }
      },
      {
        "id": "W-05",
        "from": "entrypoint:EP-02",
        "to": "ledger.domain#fold_head",
        "negative_case": "快照与 HEAD 不符时拒绝，而不是静默回放",
        "e2e": {
          "cmd": "{python} -m codist.ledger fold --head-only --assert-equals-full",
          "expect_exit": 0
        },
        "negative": {
          "cmd": "{python} -m codist.ledger fold --head-only --tamper-snapshot-seq",
          "expect_exit": 2
        }
      },
      {
        "id": "W-06",
        "from": "entrypoint:EP-04",
        "to": "ledger.io#poll_stat",
        "negative_case": "目录不可读时返回 3 而不是静默跳过",
        "e2e": {
          "cmd": "{python} -m codist.supervisor tick --once",
          "expect_exit": 0
        },
        "negative": {
          "cmd": "{python} -m codist.supervisor tick --once --root tests/fixtures/denied",
          "expect_exit": 3
        }
      },
      {
        "id": "W-07",
        "from": "ledger.io#snapshot_rebuild",
        "to": "ledger.domain#fold_head",
        "negative_case": "事件损坏时快照不得落盘，重建返回 2",
        "e2e": {
          "cmd": "{python} -m pytest tests/test_snapshot_fold.py -q",
          "expect_exit": 0
        },
        "negative": {
          "cmd": "{python} -m codist.ledger snapshot rebuild --tamper-events",
          "expect_exit": 2
        }
      }
    ],
    "adr": [
      {
        "id": "ADR-001",
        "decision": "快照是可删缓存，不是真值",
        "reversible": true
      }
    ]
  },
  "tasks": [
    {
      "task_id": "T01",
      "title": "段文件、轮转与 HEAD",
      "kind": "build",
      "depends_on": [],
      "prerequisite": [
        "prd_registered(PRD-0001,1)"
      ],
      "steps": [
        {
          "n": 1,
          "action": "写轮转与不可变性的对抗测试",
          "run": {
            "id": "C-01",
            "cmd": "{python} -m pytest tests/test_rotate.py -q",
            "expect_exit": 0
          },
          "intent": "red"
        },
        {
          "n": 2,
          "action": "实现 current→archive 轮转与 HEAD 写入",
          "run": {
            "id": "C-02",
            "cmd": "{python} -m codist.ledger rotate --force",
            "expect_exit": 0
          }
        },
        {
          "n": 3,
          "action": "复核跨段链连续",
          "run": {
            "id": "C-03",
            "cmd": "{python} -m codist.ledger verify --chain-only",
            "expect_exit": 0
          }
        }
      ],
      "done_when": {
        "evidence": [
          "C-01",
          "C-02",
          "C-03"
        ],
        "fail": [
          "C-02 退出 0 但 archive/index.json 未更新",
          "verify 报链断而 rotate 仍返回 0"
        ]
      },
      "traces": {
        "prd": {
          "id": "PRD-0001",
          "rev": 1,
          "hash": "d14b56f96acf4676fb455c99b6235629ac294a9c99be09d8344a569a2867c4b5"
        },
        "req_refs": [
          "REQ-01",
          "REQ-04"
        ],
        "ac_refs": [
          "AC-01",
          "AC-03",
          "AC-04"
        ]
      },
      "touches": [
        "persistence",
        "errors"
      ],
      "declarations": {
        "authority_of": [
          "ledger.io#rotate"
        ],
        "idempotency": {
          "key": [
            "seq"
          ],
          "unique": [
            "seq"
          ],
          "transaction": "单写者持锁内完成一次 append"
        },
        "error_taxonomy": [
          "input",
          "conflict",
          "system"
        ]
      }
    },
    {
      "task_id": "T02",
      "title": "快照与启动自检",
      "kind": "build",
      "depends_on": [
        "T01"
      ],
      "prerequisite": [
        "task_accepted(T01)",
        "command_pass({python} -m codist.ledger verify --chain-only)"
      ],
      "steps": [
        {
          "n": 1,
          "action": "写快照与 HEAD 不一致的对抗测试",
          "run": {
            "id": "C-04",
            "cmd": "{python} -m pytest tests/test_snapshot.py -q",
            "expect_exit": 0
          },
          "intent": "red"
        },
        {
          "n": 2,
          "action": "实现快照重建与启动自检三条",
          "run": {
            "id": "C-05",
            "cmd": "{python} -m codist.ledger snapshot rebuild",
            "expect_exit": 0
          }
        },
        {
          "n": 3,
          "action": "全量校验（含归档）",
          "run": {
            "id": "C-06",
            "cmd": "{python} -m codist.ledger verify --full",
            "expect_exit": 0
          }
        }
      ],
      "done_when": {
        "evidence": [
          "C-04",
          "C-05",
          "C-06"
        ],
        "fail": [
          "快照重建失败但 verify 仍绿",
          "C-06 通过但 snapshot.seq 未更新"
        ]
      },
      "traces": {
        "prd": {
          "id": "PRD-0001",
          "rev": 1,
          "hash": "d14b56f96acf4676fb455c99b6235629ac294a9c99be09d8344a569a2867c4b5"
        },
        "req_refs": [
          "REQ-03",
          "REQ-05"
        ],
        "ac_refs": [
          "AC-06",
          "AC-07"
        ]
      },
      "touches": [
        "persistence"
      ],
      "declarations": {
        "authority_of": [
          "ledger.io#snapshot_rebuild",
          "ledger.domain#verify_chain"
        ],
        "idempotency": {
          "key": [
            "seq"
          ],
          "unique": [
            "seq"
          ],
          "transaction": "只写缓存文件，不追加事件"
        }
      }
    },
    {
      "task_id": "T03",
      "title": "只读最新段的状态查询",
      "kind": "build",
      "depends_on": [
        "T01"
      ],
      "prerequisite": [
        "task_accepted(T01)"
      ],
      "steps": [
        {
          "n": 1,
          "action": "写 head-only 与全量 fold 的等价测试",
          "run": {
            "id": "C-07",
            "cmd": "{python} -m pytest tests/test_fold_head.py -q",
            "expect_exit": 0
          },
          "intent": "red"
        },
        {
          "n": 2,
          "action": "实现 head-only fold 与断言开关",
          "run": {
            "id": "C-08",
            "cmd": "{python} -m codist.ledger fold --head-only --assert-equals-full",
            "expect_exit": 0
          }
        }
      ],
      "done_when": {
        "evidence": [
          "C-07",
          "C-08"
        ],
        "fail": [
          "只在测试里比较，没有真实命令断言",
          "head-only 读到了归档段"
        ]
      },
      "traces": {
        "prd": {
          "id": "PRD-0001",
          "rev": 1,
          "hash": "d14b56f96acf4676fb455c99b6235629ac294a9c99be09d8344a569a2867c4b5"
        },
        "req_refs": [
          "REQ-02"
        ],
        "ac_refs": [
          "AC-02"
        ]
      },
      "touches": [
        "output"
      ],
      "declarations": {
        "authority_of": [
          "ledger.domain#fold_head"
        ],
        "determinism": {
          "sort_keys": true,
          "clock": "injected",
          "input_hash": "sha256"
        }
      }
    },
    {
      "task_id": "T04",
      "title": "轮询只看 stat",
      "kind": "build",
      "depends_on": [
        "T01"
      ],
      "prerequisite": [
        "task_accepted(T01)"
      ],
      "steps": [
        {
          "n": 1,
          "action": "写轮询不打开事件文件的测试",
          "run": {
            "id": "C-09",
            "cmd": "{python} -m pytest tests/test_poll_stat_only.py -q",
            "expect_exit": 0
          },
          "intent": "red"
        },
        {
          "n": 2,
          "action": "实现 tick 的 stat-only 轮询",
          "run": {
            "id": "C-10",
            "cmd": "{python} -m codist.supervisor tick --once",
            "expect_exit": 0
          }
        }
      ],
      "done_when": {
        "evidence": [
          "C-09",
          "C-10"
        ],
        "fail": [
          "tick 通过但测试里 mock 了 open",
          "轮询间隔靠 sleep 而不是注入时钟"
        ]
      },
      "traces": {
        "prd": {
          "id": "PRD-0001",
          "rev": 1,
          "hash": "d14b56f96acf4676fb455c99b6235629ac294a9c99be09d8344a569a2867c4b5"
        },
        "req_refs": [
          "REQ-06"
        ],
        "ac_refs": [
          "AC-05"
        ]
      },
      "touches": [
        "concurrency"
      ],
      "declarations": {
        "authority_of": [
          "ledger.io#poll_stat"
        ],
        "concurrency": {
          "invariants": [
            "stat 与读取之间不丢事件"
          ],
          "strategy": "连续两次 size/mtime 一致才认为就绪",
          "lock_scope": "无"
        }
      }
    },
    {
      "task_id": "T05",
      "title": "四条入口的集成收口",
      "kind": "integration",
      "depends_on": [
        "T01",
        "T02",
        "T03",
        "T04"
      ],
      "prerequisite": [
        "task_accepted(T01)",
        "task_accepted(T02)",
        "task_accepted(T03)",
        "task_accepted(T04)"
      ],
      "steps": [
        {
          "n": 1,
          "action": "跑 EP-01 轮转",
          "run": {
            "id": "C-11",
            "cmd": "{python} -m codist.ledger rotate --force",
            "expect_exit": 0
          }
        },
        {
          "n": 2,
          "action": "跑 EP-02 head-only",
          "run": {
            "id": "C-12",
            "cmd": "{python} -m codist.ledger fold --head-only --assert-equals-full",
            "expect_exit": 0
          }
        },
        {
          "n": 3,
          "action": "跑 EP-03 全量校验",
          "run": {
            "id": "C-13",
            "cmd": "{python} -m codist.ledger verify --full",
            "expect_exit": 0
          }
        },
        {
          "n": 4,
          "action": "跑 EP-04 轮询一次",
          "run": {
            "id": "C-14",
            "cmd": "{python} -m codist.supervisor tick --once",
            "expect_exit": 0
          }
        }
      ],
      "done_when": {
        "evidence": [
          "C-11",
          "C-12",
          "C-13",
          "C-14"
        ],
        "fail": [
          "只跑单测没跑四条入口命令",
          "四条都绿但 verify --full 失败"
        ]
      },
      "traces": {
        "prd": {
          "id": "PRD-0001",
          "rev": 1,
          "hash": "d14b56f96acf4676fb455c99b6235629ac294a9c99be09d8344a569a2867c4b5"
        },
        "req_refs": [
          "REQ-01",
          "REQ-02",
          "REQ-03",
          "REQ-04",
          "REQ-05",
          "REQ-06"
        ],
        "ac_refs": [
          "AC-01",
          "AC-02",
          "AC-03",
          "AC-04",
          "AC-05",
          "AC-06",
          "AC-07"
        ]
      },
      "touches": [],
      "declarations": {
        "authority_of": []
      }
    }
  ],
  "forbidden": [
    ".git/**",
    "docs/**",
    "prd/**"
  ],
  "confirmation": {
    "by": "operator",
    "at": "2026-10-19T14:20:00.000Z",
    "drawing_hash": "448a1ba3ea1e3917fe9e81d6e01f926eb0dbedd12a17b4978ec57b33a5ea6e5b"
  }
}
```

> 这份样例的 `drawing_hash` 是 `448a1ba3ea1e3917fe9e81d6e01f926eb0dbedd12a17b4978ec57b33a5ea6e5b`，用 §9 的 canonical 公式实算得出；可直接当作校验器的第一个测试向量。
>
> **注意**：这份样例写于 `milestone` / `scope` 之前，不能通过现行校验；它只作为哈希黄金向量保留。真实图纸见 `drawings/DRW-0001.md`，样例更新记在 `docs/TODO.md`。

## 11. 已定（2026-10-19 第二轮）

### 11.1 `ceilings` 取 400 / 15 / 60（有实测依据）

对 DF 现存的 422 个 Python 文件、6,731 个函数、361 个类做了实测：

| 指标 | p50 | p75 | p90 | p99 | max |
|---|---|---|---|---|---|
| 文件行数 | 149 | 305 | 664 | 2,538 | 29,437 |
| 函数行数 | 11 | 25 | 52 | 177 | 756 |
| 类成员数 | 4 | 10 | 18 | 40 | 59 |

取 **文件 400 / 函数 60 / 类 15**：分别落在 p75–p90 之间（400 ≈ p80，60 ≈ p92，15 ≈ p87）。含义是"**新代码**不允许进入 DF 的 p90 长尾"——那个长尾正是 26,520 行的调度器和 10,712 行的审计器。

- 上限只约束**新增或改写的代码**，不是"全仓立即拆"的强制项（DF 的 R1 自己也写了不许这样）。
- 上限是设计期声明、实现后由 ARCH 检查核对，不在图纸期逐文件数行数。

### 11.2 图纸确认：可以代签，PRD 不行

见 §3.2。要点：图纸 worker 与施工 worker 同一种派发，所以"确认图纸"是一次 `kind:"confirm"` 的 dispatch；督导代签只有在你授权后成立，且必须带 `capability_ref`。PRD 永远人工。

### 11.3 集成任务：0 或 1

见 §6。小图允许 0；多于 1 拒。

## 12. 变更记录

| 日期 | 变更 |
|---|---|
| 2026-10-19 | 初稿：图级剖面、任务块、触发器、接线合同、39 码、样例 |
| 2026-10-19 | 第二轮：ceilings 定为 400/15/60（DF 实测 p75–p90）；图纸可代确认（supervisor + capability_ref），PRD 必须 operator；集成任务允许 0 个；码表 42 个 |
| 2026-10-19 | 机器无关：命令改 `{python}`；新增 `E_CMD_NOT_PORTABLE`（43 码）；`prd.hash` 与 `drawing_hash` 重算 |
| 2026-10-20 | 第一张真实图纸暴露"整体 PRD + 按里程碑切图"与全量覆盖冲突：新增 `milestone` / `scope`（§3、§3.3），覆盖只在 `scope` 内判定；新增 `E_SCOPE_EMPTY`、`E_TRACE_OUT_OF_SCOPE`（45 码）；`check` 增加 `--stage list`（确认前只读自检） |
| 2026-10-20 | 图纸任务层只有需求引用与命令，缺交付物与断言：新增 `deliverables` / `expected` / `must_not`（§4.1），要求 machine 断言绑定本任务 run 且进入 `done_when.evidence`；不引入写集、owner/lease 或收据。补 `E_FIELD_OUT_OF_RANGE`（46 码）校验标题、交付物形状、断言与 must_not 条数的范围 |
| 2026-10-21 | PRD 升 `codist/prd@2`（需求加必填 `source_refs`，见 `docs/PRD.draft.md` §3.2）。本文档 §1 的引用已改指 `@2`；§10 样例机器块里的 `traces.prd.hash` 仍是 `@1` 时的哈希，等图纸格式下次变动时随样例一起重算（样例的 `drawing_hash` 目前由测试锁定，不单独改它） |
