# reqdiscuss：需求讨论原始记录

> 这里的文件是 **agent 与用户讨论需求时的原始记录**，也是 PRD 的唯一输入源。  
> 它们不是权威 —— 权威是 `prd/` 与 `drawings/` 里已注册的机器块。这里记录的是"当初说了什么"。

## 结构

```text
reqdiscuss/
  <project>/              一个项目一个子目录，与主项目同名
    2026-10-21-<topic>.md 一次讨论一个文件
    *.draft.md            2026-10-21 之前的历史记录，保留原名
```

`<project>` 就是这份记录服务的主项目名（例如 `codist`）。工具本身与主项目各有自己的子目录。

## 文件格式

每个文件至少四段，**保持可机械切分**：

1. `## 背景` —— 为什么讨论这件事；
2. `## 原始诉求` —— 用户原话，尽量逐字；
3. `## 讨论结论` —— 两个子节：`### 已确认` 与 `### 待确认`；
4. `## 影响` —— 涉及哪些文件、需求编号或里程碑。

写成规则：

- **一条规范陈述 = 一个 bullet 或一个表格行**。跨多段的散文会被当成一个锚点，容易漏。
- **`### 待确认` 必须存在**，没有就写"无"。不允许省略这一节 —— 省略等于隐瞒未决。
- 结论用 `已确认` / `待确认` 两个词开头，不要用"大概""应该"这类无法判定的措辞。
- 每条尽量一个事实；一条里塞三件事，后面就拆不开。

## 覆盖账本

每个项目目录下有一份 `coverage.json`，给该项目的**每个章节**一条判定。锚点由脚本从文件里机械切出来，不是人工列的 —— 这是"不允许沉默"的实现方式：少填一条就是错。

```text
{python} -m codist.sources index   # 列出所有锚点
{python} -m codist.sources init    # 生成/补齐 coverage.json，新锚点填 pending
{python} -m codist.sources check   # 有 pending 或不合规项则 exit 2
{python} -m codist.sources check --prd prd/PRD-0001.md   # 额外做双向核对
```

锚点 id 带项目前缀（`codist/REQUIREMENTS.draft#07`）：不同项目可能有同名文件，不带前缀会让 PRD 的 `source_refs` 指向别人。

判定取值只有六个：

| 判定 | 含义 | 必填字段 |
|---|---|---|
| `prd` | 进了 PRD 的某条需求/验收 | `target`（如 `REQ-07`） |
| `to_prd` | 已确认要进 PRD，REQ 编号还没定 | `group`（分组名，如 `G07`） |
| `merged` | 并入另一个锚点，不单列 | `target`（锚点 id，链条要走得到头） |
| `out_of_scope` | 明确不做 | `reason` |
| `undecided` | 还没定 | `owner` + `u_ids`（如 `["U-01"]`） |
| `pending` | 还没判定，**等于没做** | — |

`to_prd` 是写 PRD 期间的状态：一旦跑 `check --prd`，它还停在 `to_prd` 就是错（`E_SRC_UNRESOLVED`），必须换成具体的 `prd` + `target`。这样「看过并归了组」和「还没人看过」才分得开。

改标题会让旧判定失效（`E_SRC_TITLE_DRIFT`），必须重判；删掉章节会留下孤儿条目（`E_SRC_UNKNOWN_ANCHOR`）。这两条保证账本不会和文档悄悄脱节。

### 两个方向都要通

只查"每个锚点有判定"是不够的：锚点可以写"归到 REQ-03"，而 REQ-03 根本没提它。真正挡住漏需求的是双向互指。

| 方向 | 谁查 | 不成立时 |
|---|---|---|
| 锚点 → REQ | `sources check` | `E_SRC_TARGET_UNKNOWN` |
| REQ → 锚点（有没有写） | `prd check` | `E_REQ_NO_SOURCE` |
| REQ → 锚点（写得对不对） | `sources check --prd` | `E_SRC_SOURCE_UNKNOWN` |
| 两侧互相指认 | `sources check --prd` | `E_SRC_BACKREF_MISSING` |
| PRD 里的需求没有来路 | `sources check --prd` | `E_SRC_REQ_UNMAPPED` |
| 账本有未决、PRD 没标注 | `sources check --prd` | `E_SRC_UNDECIDED_DROPPED` |

`prd register` 会把同一套检查当前置门禁：项目只要有了 `reqdiscuss/<project>/`，账本没走通就报 `E_SRC_COVERAGE_OPEN` 并拒绝注册。没采用 `reqdiscuss/` 的项目不受影响 —— 那是"未采用"，不是"通过"。

## 纪律

- **不改历史记录。** 新讨论写新文件；要推翻旧结论，在新文件里写明"取代 `2026-10-19-contracts.md` 的第 N 条"。
- 路径一律仓库相对 POSIX，命令一律 `{python} -m ...`（与 `AGENTS.md` 一致）。
- 这里不放凭据、机器路径、主机名。

## 与 `docs/` 的分界

| 目录                 | 角色                    |
| ------------------ | --------------------- |
| `reqdiscuss/`      | 讨论记录，**输入**，可以被后续讨论推翻 |
| `docs/`            | 设计说明、交接、审计与生成物        |
| `prd/` `drawings/` | 已注册的机器块，**权威**        |

## 待办

L0 已实现（`codist.sources`），并已接进 `prd register` 作为注册门禁。`reqdiscuss/codist/` 的 139 个锚点已全部判定：74 条 `to_prd`（归入 30 组）、30 条 `merged`、32 条 `out_of_scope`、3 条 `undecided`（U-01…U-09），`check` 返回 exit 0。

那 74 条已归成 30 组，见 `docs/TRIAGE.md`。下一步是确认分组，再把 `prd` 判定与 `source_refs` 写上（`codist/prd@2` 起必填）。L1（条款级，约 500 条）暂不做；L2（双盲抽取）已定要进第一个里程碑。

`docs/AUDIT_PRD_COVERAGE.md` 记录了上一版 PRD 为什么丢了 20 条条款，写 PRD 时按它当检查清单。
