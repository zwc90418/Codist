# PRD 契约（草稿）

> 状态：**草稿**。流程与字段已定，末尾留 3 处待确认。
> 依据：`reqdiscuss/codist/REQUIREMENTS.draft.md`（存储/流程/账本）+ 2026-10-19 PRD 流程讨论。
> 读者：写 PRD 的 agent（SKILL.md 引用本文）、校验器实现者、操作员。

## 0. 一句话

一份 PRD = **一段自由正文 + 一个机器块**；机器块是唯一契约，正文只解释。确认的是机器块里「需求 + 验收」这段投影，不是整篇文字。

---

## 1. 流程（四步，两个确认点）

### 1.1 时序

```
用户提示词
  │
  ├─(1) 澄清        每轮 ≤3 个问题，闭式或带默认值
  │
  ├─(2) 需求列表     写进 PRD 机器块的 requirements + acceptance
  │        └──【操作员确认】──► confirmation.digest
  │
  ├─(3) PRD 全稿     补 out_of_scope / constraints / open_questions，写正文
  │        └──【操作员读】
  │
  └─(4) validate ──► PRD-0001.rev1.json + prd.registered 事件
```

### 1.2 四步

| 步 | 产物 | 校验入口 | 谁确认 | 卡住时 |
|---|---|---|---|---|
| 1 澄清 | 问题清单（闭式或带默认值） | 无 | 操作员作答 | 问完再进 2；≤3 问/轮，不一次倒完 |
| 2 需求列表 | `PRD-0001.md` 的 `requirements[]` + `acceptance[]` | `prd check --stage list` | **操作员** | 改完重算摘要，重新确认 |
| 3 PRD 全稿 | 同一文件补齐其余字段 + 正文 | `prd check`（只报错不落盘） | 操作员读 | 修到 0 error |
| 4 正式 | `PRD-0001.rev1.json` + `prd/REGISTRY.json` + `prd.registered` | `prd register`（先跑同一套全量校验） | — | 退出码 2，不产生任何文件 |

### 1.3 三个要点

1. **一个文件两个阶段，不是两份文档。** 需求列表就是机器块的前半段；确认之后在同一个文件里补全。这样"确认的内容"和"最终校验的内容"是同一批字节，不会漂。
2. **"草稿"不是字段。** 文件里没有 `status`。草稿 = 还没有 json；这个事实从账本与目录推导，不落成可写字段（守住 AGENTS 硬规矩 1）。
3. **每轮 ≤3 问。** 依据是操作员的实际反馈：一次问太多会被搁置。问题必须闭式，或给默认值。

### 1.4 三个入口

| 命令 | 检查范围 | 副作用 |
|---|---|---|
| `{python} -m codist.prd check --stage list <file>` | 机器块可解析 + 7 个基础字段 + 双向引用 + verify 形状 + origin/rationale | **无** |
| `{python} -m codist.prd check <file>` | 全 12 字段 + confirmation 摘要 + registry 版本规则 | **无**（只读） |
| `{python} -m codist.prd register <file>` | 与全量 `check` 同一套检查 | 通过则按序写事件 → 产物 json → registry |

`--stage list` 是 agent 在请你确认**之前**的自检；`check` 永远只读，注册必须显式 `register`——避免"跑一次校验就意外注册"。注册失败不产生任何文件；重复注册幂等。

### 1.5 SKILL.md 放什么、不放什么

| 放 | 不放 |
|---|---|
| 四步流程与每步产物 | 12 字段表逐字 |
| ≤3 问/轮；`inferred` 必须交代 | 27 个 reason code |
| 确认前不许跑全量 `check` | JSON schema 细节 |
| 术语表（req / ac / digest） | 命令行参数 |

**提示词管纪律，校验器管字段。** 提示词里的字段表一定会漂，校验器不会。

---

## 2. 文件格式

- 路径：`prd/PRD-\d{4}.md`；UTF-8、LF、**无 BOM**。
- 结构：Markdown 正文 + **恰好一个** ` ```codist-prd ` 围栏，围栏内是 JSON。
- 正文建议小节（**不校验**）：背景 / 目标 / 需求 / 不做什么 / 约束 / 未决。正文解释"为什么"，条目放机器块，避免两处复述同一件事。
- **正文可自由改，不触发 revision；机器块一改必须升 revision。**
- 同一 revision 的机器块内容被改 → `E_REVISION_REWRITTEN`（靠 `prd/REGISTRY.json` 判定）。

---

## 3. 字段

### 3.1 顶层（14 个）

| 字段 | 类型 | 必填 | 约束 |
|---|---|---|---|
| `schema` | str | 是 | 固定 `"codist/prd@2"` |
| `prd_id` | str | 是 | `^PRD-\d{4}$`，永久不变 |
| `revision` | int | 是 | ≥1，必须等于已有最大 revision + 1 |
| `title` | str | 是 | 1–80 字 |
| `goal` | str | 是 | ≤200 字，一句话 |
| `requirements[]` | obj[] | 是 | ≥1，见 3.2 |
| `acceptance[]` | obj[] | 是 | ≥1，见 3.2 |
| `out_of_scope[]` | obj[] | 是 | **≥1**；`{item, reason}`，强制写"不做什么" |
| `undecided[]` | obj[] | 正式必填 | `{id:"U-\d{2}", item, owner, blocks[]}`；**空数组也必须显式写** |
| `constraints[]` | str[] | 否 | 环境 / 性能 / 兼容 / 法务 |
| `open_questions[]` | obj[] | 否 | `{q_id, question, blocking}` |
| `sources[]` | obj[] | 否 | `{kind: prompt\|conversation\|issue, ref, sha256?}` |
| `glossary[]` | obj[] | 否 | 术语表：`{term, definition, writer, when, fields, empty_state, source_refs[]}`，见 3.2 |
| `confirmation` | obj | 正式必填 | `{by, at, digest, projection?}`；projection 见 3.2 |

### 3.2 子结构

| 对象 | 字段 |
|---|---|
| requirement | `req_id`（`^REQ-\d{2}$`）、`statement`（≤300 字）、`origin`（`user` / `inferred`）、`rationale`（`inferred` 时必填）、`source_refs`（源锚点 id 数组，≥1）、`acceptance`（AC id 数组，≥1） |
| acceptance | `ac_id`（`^AC-\d{2}$`）、`criterion`、`verify` |
| verify · command | `{kind:"command", cmd, expect_exit}` |
| verify · file | `{kind:"file", path, contains}` |
| verify · manual | `{kind:"manual", steps[]}`，`steps` ≥1 |
| out_of_scope | `{item, reason}` |
| undecided | `{id:"U-\d{2}", item, owner, blocks[]}`：`blocks` 列出依赖它的 REQ id，空数组表示不阻塞任何图纸任务 |
| open_question | `{q_id:"Q-\d{2}", question, blocking}` |
| glossary | `{term, definition, writer, when, fields, empty_state, source_refs[]}`：七段均非空字符串，`source_refs` 是非空锚点数组，`term` 不得重复 |
| confirmation | `{by:"operator", at, digest, projection?}` |
| projection | `{requirements[], acceptance[]}`：确认时的 req/ac 原样快照，用于算差异；可选（旧确认没有） |

**双向引用**：每条 req 至少指向 1 个 AC；每个 AC 至少被 1 条 req 引用。既防"有需求没验收"，也防"有验收不知道测什么"。

**需求也有来路**：每条 req 的 `source_refs` 指向 `reqdiscuss/` 里的章节锚点（形如 `codist/REQUIREMENTS.draft#07`，由脚本切出，agent 不能自造）。锚点侧在 `coverage.json` 里判定为 `prd` 并写上 `target`，两侧必须互相指认：

| 方向 | 谁查 | 不成立时 |
|---|---|---|
| 锚点 → REQ | `codist.sources check` | `E_SRC_NO_DISPOSITION` / `E_SRC_TARGET_UNKNOWN` |
| REQ → 锚点（有没有写） | `codist.prd check` | `E_REQ_NO_SOURCE` |
| REQ → 锚点（写得对不对） | `codist.sources check --prd` | `E_SRC_SOURCE_UNKNOWN` |
| 两侧互相指认 | `codist.sources check --prd` | `E_SRC_BACKREF_MISSING` / `E_SRC_REQ_UNMAPPED` |

项目只要有 `reqdiscuss/<project>/`，`prd register` 就要求账本全绿，否则报 `E_SRC_COVERAGE_OPEN`。**没采用 reqdiscuss 的项目不受影响**——那是"未采用"，不是"通过"。

**未决必须如实标注**：`undecided[]` 与 `reqdiscuss` 账本里判定为 `undecided` 的锚点（它们各自带 `u_ids`）**集合必须严格相等**——少一条 `E_SRC_UNDECIDED_DROPPED`，多一条 `E_SRC_UNDECIDED_UNKNOWN`。未决不阻塞 PRD 注册，但 `blocks` 里列出的 REQ 被排进图纸时，任务必须显式声明它依赖哪个 `U-xx`。

### 3.3 规范化与摘要

```
canonical(x) = json.dumps(x, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
             .encode("utf-8")

digest   = sha256(canonical({"requirements": ..., "acceptance": ...}))
prd_hash = sha256(canonical(机器块去掉 confirmation))
```

- `digest` 只覆盖「需求 + 验收」：正文和 `out_of_scope` 改了不需要重新确认。
- `prd_hash` 覆盖机器块但**排除 `confirmation`**：签名不进哈希，重新签同内容不会变成新版本。
- `projection` 属于 `confirmation`，同样不进 `prd_hash`；但 `digest` 必须同时等于「当前 req/ac 的摘要」和「projection 的摘要」，否则视为确认被改。
- **升 revision 的流程**：改 req/ac → 重新确认 → 用新的 req/ac 覆盖 `projection` → `digest` 与 `prd_hash` 随之变化。不覆盖 `projection` 会被 `E_CONFIRMATION_STALE` 拦住。
- 两者都用同一套 canonical，实现只有一行，测试可复现。
- **机器无关**：`prd_hash` 的输入里不得出现绝对路径、盘符、主机名、时间戳。详见 `reqdiscuss/codist/REQUIREMENTS.draft.md` §3.4。
- 命令一律写 `{python} -m ...`，不写裸 `python` 或绝对解释器路径（`E_CMD_NOT_PORTABLE`）。

---

## 4. 样例：`prd/PRD-0001.md`（账本分段与归档）

### 4.1 正文

```markdown
# 账本分段与归档

## 背景

账本长期追加会变成单个大文件：读取变慢、Git 历史变重、崩溃时的半行截断影响面变大。
分段要让「运行期只读最新段」成立，同时保留完整可回放性。

## 目标

见机器块 `goal`。

## 需求

条目与验收见机器块。这里只解释取舍：

- 为什么用快照而不是「永远全量回放」：全量回放是 O(全部历史)，随项目线性变慢；
  快照是可删缓存，丢了还能回放，不构成第二真值。
- 为什么归档不压缩：Git 已经压缩；引入 zstd 会打破「只用标准库」这条约束。
- 为什么禁止自动删除归档：归档是唯一的历史证据，删了就无法 `verify --full`。

## 不做什么

见机器块 `out_of_scope`。

## 未决

Q-01 不阻塞：无论是否允许在 dispatch 中间切段，切段逻辑本身都要保证链连续。
```

### 4.2 机器块

```codist-prd
{
  "schema": "codist/prd@2",
  "prd_id": "PRD-0001",
  "revision": 1,
  "title": "账本分段与归档",
  "goal": "账本单段达到阈值时自动切段，运行期只读最新段即可得到当前状态，旧段归档且可完整回放。",
  "requirements": [
    {
      "req_id": "REQ-01",
      "statement": "单段达到 8 MiB 或 20000 条（任一先到）时切新段，旧段移入 ledger/archive/。",
      "origin": "user",
      "source_refs": [
        "demo/REQUIREMENTS.draft#03"
      ],
      "acceptance": [
        "AC-01"
      ]
    },
    {
      "req_id": "REQ-02",
      "statement": "运行期只读最新段（不读归档）就能得到与全量回放一致的状态。",
      "origin": "user",
      "source_refs": [
        "demo/REQUIREMENTS.draft#04"
      ],
      "acceptance": [
        "AC-02"
      ]
    },
    {
      "req_id": "REQ-03",
      "statement": "切段时必须生成快照，否则只读最新段无法得到状态。",
      "origin": "inferred",
      "rationale": "状态是 fold(events) 的产物，新段第一条事件依赖旧段历史；没有快照就只能回放归档。",
      "source_refs": [
        "demo/REQUIREMENTS.draft#04"
      ],
      "acceptance": [
        "AC-02",
        "AC-07"
      ]
    },
    {
      "req_id": "REQ-04",
      "statement": "归档段永不自动删除，只能人工清理；归档只用于考古和全量校验。",
      "origin": "user",
      "source_refs": [
        "demo/REQUIREMENTS.draft#05"
      ],
      "acceptance": [
        "AC-04",
        "AC-06"
      ]
    },
    {
      "req_id": "REQ-05",
      "statement": "启动时自检快照、HEAD、current 三者一致；不一致则全量重放并追加 system.recovered。",
      "origin": "inferred",
      "rationale": "切段是多步操作，崩溃点可能落在中间，必须有可恢复的判定。",
      "source_refs": [
        "demo/REQUIREMENTS.draft#04"
      ],
      "acceptance": [
        "AC-03",
        "AC-07"
      ]
    },
    {
      "req_id": "REQ-06",
      "statement": "轮询只按 mtime/size 判断变化，不整文件解析。",
      "origin": "user",
      "source_refs": [
        "demo/REQUIREMENTS.draft#06"
      ],
      "acceptance": [
        "AC-05"
      ]
    }
  ],
  "acceptance": [
    {
      "ac_id": "AC-01",
      "criterion": "强制切段后存在归档段，且 current 为空。",
      "verify": {
        "kind": "command",
        "cmd": "{python} -m codist.ledger rotate --force",
        "expect_exit": 0
      }
    },
    {
      "ac_id": "AC-02",
      "criterion": "只读最新段算出的状态 hash 与全量回放一致。",
      "verify": {
        "kind": "command",
        "cmd": "{python} -m codist.ledger fold --head-only --assert-equals-full",
        "expect_exit": 0
      }
    },
    {
      "ac_id": "AC-03",
      "criterion": "HEAD.json 记录 seg / first_seq / last_seq / head_hash 四个字段。",
      "verify": {
        "kind": "file",
        "path": "ledger/HEAD.json",
        "contains": "head_hash"
      }
    },
    {
      "ac_id": "AC-04",
      "criterion": "连续两次切段后，第一段的 sha256 不变。",
      "verify": {
        "kind": "command",
        "cmd": "{python} -m codist.ledger archive --verify-immutable",
        "expect_exit": 0
      }
    },
    {
      "ac_id": "AC-05",
      "criterion": "轮询路径只调用 stat，不打开事件文件。",
      "verify": {
        "kind": "command",
        "cmd": "{python} -m pytest tests/test_poll_stat_only.py -q",
        "expect_exit": 0
      }
    },
    {
      "ac_id": "AC-06",
      "criterion": "全量校验（含归档）通过。",
      "verify": {
        "kind": "command",
        "cmd": "{python} -m codist.ledger verify --full",
        "expect_exit": 0
      }
    },
    {
      "ac_id": "AC-07",
      "criterion": "删掉快照后启动等价于全量重放，并追加 system.recovered。",
      "verify": {
        "kind": "manual",
        "steps": [
          "删除 ledger/snapshot.json",
          "启动 supervisor",
          "确认 events.jsonl 末尾出现 system.recovered"
        ]
      }
    }
  ],
  "out_of_scope": [
    {
      "item": "归档压缩（zstd / gzip）",
      "reason": "git 已压缩，且不引入额外依赖"
    },
    {
      "item": "跨设备自动同步",
      "reason": "双机交接用拷文件，不属本 PRD"
    }
  ],
  "undecided": [],
  "constraints": [
    "Python ≥ 3.12，只用标准库",
    "归档段不参与运行期读取"
  ],
  "open_questions": [
    {
      "q_id": "Q-01",
      "question": "是否允许在 dispatch 中间切段？",
      "blocking": false
    }
  ],
  "sources": [
    {
      "kind": "conversation",
      "ref": "session-da9d0e29-a88c-4e00-97e0-9bbbdb130e58"
    },
    {
      "kind": "conversation",
      "ref": "session-27c13263-71e1-4999-b2f6-0ddce49b6831"
    }
  ],
  "confirmation": {
    "by": "operator",
    "at": "2026-10-19T13:52:00.000Z",
    "digest": "defa5886f9f9989dccf7fa0e189607eb1173da21e7d38ee465b6e00ef0ee6d19"
  }
}
```

> 这份样例的 `digest` / `prd_hash` 是用 3.3 的公式实算出来的（`prd_hash = 2d6c17991b62cc8888d824d3437425b046222b0f1fa02247016dd72c14bbfa06`），可以直接拿来测校验器。`@2` 加 `source_refs` 时两个摘要都重算；再加 `undecided[]` 时只重算了 `prd_hash`（`digest` 只覆盖需求与验收）。

### 4.3 写样例时暴露的三个空洞（样例的用处就在这）

| # | 空洞 | 怎么补的 |
|---|---|---|
| 1 | "8 MiB **或** 20000 条" 没说谁先到，两种读法会导致不同的切段时机 | REQ-01 里补"任一先到" |
| 2 | 需求只说"只读最新段"，没说状态从哪来 —— 没有快照就根本做不到 | 补成 `inferred` 的 REQ-03，写清 rationale |
| 3 | "归档永不删除"没法用肉眼长期验证 | AC-04 改成可执行命令 `archive --verify-immutable`，不用"看一眼" |

**先列表格的写法发现不了这三条，先写样例才会。**

---

## 5. 机器校验

### 5.1 输出与退出码

```
[{code, severity:"block", path:"/requirements/2/statement", message:"中文"}]
```

| 退出码 | 含义 |
|---|---|
| 0 | pass |
| 2 | reject（有 block） |
| 3 | 内部错误（**不产生 json**） |
| 4 | 暂时不可用（账本被另一个写者持有）：**可重试** |

### 5.2 码表（30 个，全部 block）

| 组 | 码 | 触发 |
|---|---|---|
| 结构 | `E_BLOCK_MISSING` | 找不到 ` ```codist-prd ` 围栏，或围栏内为空 |
| 结构 | `E_BLOCK_DUPLICATE` | 围栏多于一个 |
| 结构 | `E_BLOCK_NOT_JSON` | 围栏内容不是合法 JSON（含注释、尾逗号） |
| 结构 | `E_DOC_BOM` | 文件以 BOM 开头 |
| 结构 | `E_SCHEMA_UNKNOWN` | `schema` 不是 `codist/prd@2` |
| 结构 | `E_FIELD_MISSING` | 必填字段缺失 |
| 结构 | `E_FIELD_UNKNOWN` | 出现未定义字段（拼写错误在这里被抓住） |
| 结构 | `E_TYPE_MISMATCH` | 类型不符 |
| 标识 | `E_ID_FORMAT` | `prd_id` / `req_id` / `ac_id` / `q_id` 不符合正则 |
| 标识 | `E_ID_DUPLICATE` | 同类 id 重复 |
| 标识 | `E_REVISION_NOT_MONOTONIC` | revision ≠ 已有最大 revision + 1 |
| 标识 | `E_REVISION_REWRITTEN` | 同 `(prd_id, revision)` 的 `prd_hash` 与 registry 不同 |
| 语义 | `E_REQ_EMPTY` | `requirements` 为空 |
| 语义 | `E_REQ_INFERRED_NO_RATIONALE` | `origin:"inferred"` 但 `rationale` 为空 |
| 语义 | `E_REQ_NO_AC` | 某条 req 的 `acceptance` 为空 |
| 语义 | `E_AC_ORPHAN` | 某条 AC 没有被任何 req 引用 |
| 语义 | `E_AC_UNVERIFIABLE` | `verify` 形状不合法（kind 未知 / command 缺 `cmd` 或 `expect_exit` / file 缺 `path` / manual 缺 `steps` / cases 缺 `cases` 或某条 case 缺 `id`/`cmd`/`expect_exit` / `id` 不是 `cN` 或重复 / `setup` 不是可移植命令数组） |
| 语义 | `E_AC_CASE_UNBOUND` | `verify.kind:"cases"` 的验收：`criterion` 没有逐字点名某个 case 的编号（整词匹配，`c1` 不会误匹配 `c10`） |
| 语义 | `E_CMD_NOT_PORTABLE` | 命令含绝对路径、盘符、`~`，或用了裸 `python`/`pytest` 而不是 `{python}` |
| 语义 | `E_OUT_OF_SCOPE_EMPTY` | `out_of_scope` 为空 |
| 语义 | `E_OPEN_QUESTION_BLOCKING` | 存在 `blocking:true` 的问题 |
| 语义 | `E_FIELD_OUT_OF_RANGE` | 长度 / 范围 / 枚举越界（title 80、goal 200、statement 300、revision ≥1、`origin`、`source.kind`、`confirmation.by`、acceptance 至少 1 条） |
| 语义 | `E_AC_UNKNOWN_REF` | 某条 req 引用了不存在的 AC id |
| 语义 | `E_REQ_NO_SOURCE` | 某条 req 的 `source_refs` 为空：需求没有来路 |
| 语义 | `E_TERM_UNDEFINED` | 需求/验收文本出现术语表外的术语，或术语表缺列 / 术语为空 / 重复；fix：在 PRD 术语表定义该术语，或改掉这个词 |
| 语义 | `E_TERM_NO_SOURCE` | 术语行缺来源，或来源不是 `<项目>/<文件>#<两位数字>`；fix：给术语定义补 source_refs 回指 reqdiscuss 锚点 |
| 一致性 | `E_CONFIRMATION_MISSING` | 全量校验时缺 `confirmation` |
| 一致性 | `E_CONFIRMATION_STALE` | 重算 digest 与 `confirmation.digest` 不符 |
| 一致性 | `E_REGISTRY_MISMATCH` | registry、账本事件、注册产物三者不一致，或产物缺失 |
| 一致性 | `E_SRC_COVERAGE_OPEN` | 需求讨论的覆盖账本没走通（仍有 pending / target 不存在 / REQ 无来路）；明细见 `codist.sources check --prd` |

#### 派工预检码（`codist.next preflight`）

以下三个阻断码属于派工预检，不计入上面的 PRD 校验小计。

| 码 | 触发与修复 |
|---|---|
| `E_PREFLIGHT_HEADER_MISSING` | 派工提示词缺预检机器头；按报错模板在前 10 行补齐机器头再重跑预检。 |
| `E_PREFLIGHT_TEST_MISSING` | 提示词引用的 `tests.test_*` 模块未找到；拼写有误则更正，图纸指定文件缺失则恢复原文件，再运行该测试。 |
| `E_PREFLIGHT_WRITE_UNAUTHORIZED` | 声明的写集超出可核验的已注册图纸或修补单授权；移除多余路径，必要路径无法核验则请督导修复授权依据后重跑。 |

### 5.3 校验顺序

1. 结构（解析、schema、字段、类型）—— 有错即**短路**，避免噪音；
2. 标识（格式、重复、revision 与 registry）；
3. 语义（双向引用、verify 形状、blocking 问题）；
4. 一致性（digest 与 prd_hash）。

第 2–4 步**一次给全**，不逐条打断。

### 5.4 摘要不符时只给增量

`E_CONFIRMATION_STALE` 必须附带**投影差异**（哪些 req/ac 新增、删除、修改），这样操作员只需要看一眼差异再确认，不必重读整篇。

差异来自 `confirmation.projection`：确认时把 `requirements` / `acceptance` 原样存一份；校验器先验 `digest == sha256(projection)`，再把 projection 与当前块按 `req_id` / `ac_id` 逐字段比对。没有 projection 的旧确认只能报"不符"（兼容），新确认必须带。

---

## 6. 与账本、图纸的接口

### 6.1 事件

`prd.registered` 的 payload：

```
{prd_id, revision, prd_hash, digest, title, req_count, ac_count,
 confirmed_by, confirmed_at}
```

不存正文、不存需求条目 —— 账本存引用，正文在 `prd/`。

### 6.2 `prd/REGISTRY.json`

```
{"schema":"codist/prd-registry@1",
 "entries":[{"prd_id":"PRD-0001","revision":1,
             "prd_hash":"2d6c1799…bbfa06",
             "digest":"defa5886…ee6d19",
             "at":"2026-10-19T13:52:04.120Z"}]}
```

- **校验器独占写**，只追加，进 git。
- 它是 `E_REVISION_*` 的唯一判据；没有它，"revision" 只是个自说自话的数字。

### 6.3 图纸侧追溯（下一份文档细化，规则先定死）

图纸 `tasks[]` 增加：

```
"traces": {"prd": {"id":"PRD-0001","rev":1,"hash":"2d6c1799…"},
           "req_refs": ["REQ-01"],
           "ac_refs":  ["AC-01"]}
```

图纸校验器的五个新码：

| 码 | 触发 |
|---|---|
| `E_TRACE_EMPTY` | task 没有 req_ref 或 ac_ref |
| `E_TRACE_UNKNOWN` | req_ref / ac_ref 不在该 PRD |
| `E_TRACE_OUT_OF_SCOPE` | 引用不在本图 `scope` 内（图纸按里程碑切分） |
| `E_TRACE_REQ_UNCOVERED` | `scope` 内某条 req 没有任何 task 覆盖 |
| `E_TRACE_AC_UNCOVERED` | `scope` 内某条 AC 没有任何 task 覆盖 |
| `E_REQ_REF_UNKNOWN` | 需求文本引用的闭集成员不存在，或规模与代码常量不一致（warning） | 改成闭集里已有的名字，或先在闭集里登记；数字改准 |
| `E_AC_UNREACHABLE` | AC 的验收命令解析不到模块或测试文件（warning） | 指向已存在的模块/测试，或先把它交付 |

PRD 里**没有 `intents`**：任务拆分是图纸的事，PRD 只说"要什么 + 怎么算做到"。

---

## 7. 已定（2026-10-20）

| # | 问题 | 决定 |
|---|---|---|
| 1 | 一份 PRD 的粒度 | 允许一份 PRD 覆盖整体；图纸按里程碑切分，任务拆分仍归图纸 |
| 2 | `sources[]` | 保留但可选；不参与任何哈希 |
| 3 | `E_OPEN_QUESTION_BLOCKING` | 保持严格：`blocking:true` 不许注册；只有人能把它降为 `false` |
| 4 | 投影差异 | 确认时存 `confirmation.projection`；`E_CONFIRMATION_STALE` 据此给增删改 |

## 8. 变更记录

| 日期 | 变更 |
|---|---|
| 2026-10-19 | 初稿：四步流程、12 字段、21 码、REGISTRY、图纸追溯、账本归档样例 |
| 2026-10-19 | 机器无关：`prd_hash` 排除 `confirmation`；命令改 `{python}`；新增 `E_CMD_NOT_PORTABLE`（22 码）；样例哈希重算 |
| 2026-10-19 | 实现校验器时补两个空洞：`E_FIELD_OUT_OF_RANGE`、`E_AC_UNKNOWN_REF`（24 码）；登记"摘要不符给不出差异"的 M1 限制（§5.4、§7.4） |
| 2026-10-20 | 确认存 `projection` 快照，`E_CONFIRMATION_STALE` 可给增删改（§3.2/§3.3/§5.4）；粒度、sources、blocking 三条落定（§7） |
| 2026-10-20 | 注册改为显式 `prd register`（`check` 保持只读）；写入顺序事件 → 产物 → registry，失败不留文件，重复注册幂等 |
| 2026-10-20 | 新增 `E_REGISTRY_MISMATCH`（25 码）：registry、账本、产物三方交叉核对；首版必须 revision 1；exit 4 表示账本忙、可重试 |
| 2026-10-21 | 升 `codist/prd@2`：requirement 加必填 `source_refs`；新增 `E_REQ_NO_SOURCE` 与 `E_SRC_COVERAGE_OPEN`（27 码）；`prd register` 前置需求覆盖门禁。样例 `digest` / `prd_hash` 重算 |
| 2026-10-21 | `@2` 再加 `undecided[]`（正式校验必填，空数组也要写）：`{id, item, owner, blocks[]}`；与 `reqdiscuss` 账本的未决集合严格相等（`E_SRC_UNDECIDED_DROPPED` / `E_SRC_UNDECIDED_UNKNOWN`）。`digest` 只覆盖 req/ac，故不变；`prd_hash` 重算 |
| 2026-11-01 | 新增 E_TERM_UNDEFINED / E_TERM_NO_SOURCE（PRD 侧 29 个，总码 31） |
| 2026-11-01 | 机器块新增可选 `glossary[]`（顶层 14 个字段）：术语、定义、写者、何时写、字段、空态、source_refs，进 `prd_hash` 但不改 `digest` 的 req/ac 投影 |
