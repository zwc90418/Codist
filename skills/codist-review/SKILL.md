---
name: codist-review
description: codist 施工链的「评审」片：只读评审的 P0–P3 口径、评审债务清单与核销、收口前的债务清零。只在拿到了评审结论或要处理债务时加载。
---

# 评审（只读，不跑测试套件）

> **一次只加载一片 skill。** 本片只讲“怎么读结论、怎么记债、怎么核销”；
> 出图与派工不在本片。
>
> 角色口径的正本在 `docs/roles/REVIEWER.md`；本片与它冲突时以角色篇为准。

## 什么时候是这一片

- 手上有 `codex-r*.md` / 评审报告，要把它落成结论与债务；
- 收口前要确认 p1/p2 债清零、p3 债都转了 owner 与到期。

评审者**只读**：不跑测试套件、不写账本、不改产物。评审的结论归下一个 tick，
不进同步判据。

## M6 评审：能做什么 / 不能做什么

- `{python} -m codist.review check --type drawing` **只扫描已有文件**（`<root>/reviews/`），
  不生成报告、不判语义结论：
  - `*.placeholder.json` 走占位专用校验（`review_placeholder.validate_placeholder`）；
  - 带 `codist/review@2` 机器面的 `*.report.md` / `*.review.json` 按同一份
    `validate_report` 做字段形状校验；
  - 其它 `*.review.json`（历史记录，且要 `artifact.kind` 匹配 `--type`）只查 `artifact`
    对象存在与 `artifact.id` 非空——**部分 artifact 检查**，不是完整报告校验；
  - **不要求存在一条记录**：`reviews/` 为空、或没有匹配 `--type` 的文件，也回
    `records=ok`、退出 0；
  - 它**不核**完整 `@2` 放行依据（`check_release_basis`）、不把 `sha256` 与真实制品字节
    绑定、不判 `coverage` 是否覆盖 scope、不判四问，也不判 `conclusion` 能否放行。
  所以 `records=ok` 只说明“扫到的文件形状没坏”，**不是评审发生，也不是放行**。
- 要**生成** `codist/review@2` 报告得走 `review run`；它需要 reviewer 通道，离线沙箱
  没有通道，必然走不通。在线 `run` 成功写出的也只是运行记录（空 coverage、未声明
  独立性），不能放行：语义结论始终由**评审者本人**完成。离线时报告更只能由评审者写
  （`reviews/` 下的评审产物），工具只负责校验与门禁；写不出结论就说“评审没发生”，
  不是“过了”。
- 报告必须带 `input`（制品字节哈希 + 上游 pin + rubric 版本）、`coverage`（锚点/REQ/AC/task
  四个面）、`findings[]`、`conclusion`、`brief`；图纸评审还要在 `rubric` 段写 `ac_verdicts`，
  覆盖 scope 里的**全部 AC**。判 `weak` / `unverifiable` 的必须给替代验证（可执行命令或
  可复核文件；人工判定写清 why/judge/due）。其余必填字段与精确形状以
  `src/codist/review_schema.py` 的 `REPORT_FIELDS` 与校验器输出为准——本片不复制字段表。

### 三轴是机器事实

- 先按被评制品选 `type`，再按 `src/codist/review_model.py` 的函数签名只读调用 `axes(root, type, artifact)`，从制品及账本事实取三轴；报告只能由 `check_axes` 核对，不能覆盖机器值。
- `mode`：有已注册上一版才是 `delta`，否则是 `baseline`；`stage` 来自账本事实，不是报告自述。
- 以 `review_model.check_axes` 为准：缺 `mode/stage` 报 `E_FIELD_MISSING`，虚报 `delta` 或 stage 不符报 `E_FIELD_OUT_OF_RANGE`；回查制品与账本，再按机器值更正报告。

把四件事分开核对：

- `input`：材料哈希清单与上游 pin，说明本次评审用的是哪些材料及版本。
- `validate_report`：校验报告形状；`records=ok` 只说明扫到的文件形状没坏。
- `coverage`：核对锚点、REQ、AC、task 四面，图纸还要逐条判定 scope 内全部 AC。
- `check_release_basis`：判报告能否作为放行依据，不用形状过关或覆盖齐全代替。

### 图纸四问：`rubric.questions` 按题号建对象

权威是 `src/codist/review_rubric.py`：`DRAWING_QUESTIONS` 定题面/固定码/证据种类，
`_check_question` 判 `verdict` 与证据，`drawing_four` 判第 2/4 问专属字段、N4 与 ARCH 对齐。

四问的题号与题面固定，不得改名/换序：

1. `drawing-four#1`：是否遵循当前 milestone 与 ARCH（不得违背或可能导致架构崩塌）；
   判 `finding` 时用固定码 `E_RUBRIC_DRAWING_ARCH`。
2. `drawing-four#2`：任务需求能否真正解决、接线层怎么验证；判 `finding` 时用
   `E_RUBRIC_DRAWING_SOLVES`；答案**必须有 `wiring`**（入口 invoke / e2e 或真实测试目标）。
3. `drawing-four#3`：每条 AC 的验证是否可靠、判不了时是否给替代验证；判 `finding` 时用
   `E_RUBRIC_DRAWING_AC`。
4. `drawing-four#4`：任务划分（顺序、单任务预算）是否合理；判 `finding` 时用
   `E_RUBRIC_DRAWING_TASKS`；答案**必须有 `tasks`**（任务 id 顺序），并写出单任务预算判断
   （机器只校验 `tasks` 非空；预算判断写在同一答案里，示例用 `budget` 承载，不冒充 schema 字段）。

每题 `verdict` 只能是 `clear` 或 `finding`；每题都要给可解析证据（锚点/REQ/AC/task 之一）。
`verdict=finding` 时报告 `findings[]` 必须带该题固定码，否则报 `E_RUBRIC_ANSWER_UNBOUND`。
可直接照抄的最小骨架（只替换证据与文字）：

```json
"rubric": {
  "questions": {
    "drawing-four#1": {"verdict": "clear", "evidence": ["codist/2026-11-11-m6-review#03", "REQ-136"]},
    "drawing-four#2": {"verdict": "clear", "evidence": ["AC-161", "DRW-0016/T11"], "wiring": "EP-01 的 e2e 真跑 {python} -m unittest tests.test_review_model"},
    "drawing-four#3": {"verdict": "clear", "evidence": ["AC-161", "DRW-0016/T11"]},
    "drawing-four#4": {"verdict": "clear", "evidence": ["REQ-136", "DRW-0016/T11"], "tasks": ["T01", "T02", "T11"], "budget": "T01–T11 各不超过单任务上限；顺序按 depends_on，不产生返工"}
  },
  "ac_verdicts": {
    "AC-161": {"verdict": "strong", "evidence": ["AC-161", "DRW-0016/T11"]}
  }
}
```

- `ac_verdicts` 必须覆盖 scope 里的**全部 AC**；判 `weak` / `unverifiable` 的条目必须给
  `alternative`（可执行命令或可复核文件）。
- **N4（无实现沙箱）只判声明完整性与可解析性**：不要求 AST、运行证据或“实现后再判”。
  `findings[].requires` 或任一题答案的 `requires` 写 `ast` / `runtime`，或
  `findings[].message` 出现“AST 解析 / 运行证据 / 运行结果”，都会被
  `E_RUBRIC_DRAWING_N4_EVIDENCE` 拒。
  正例是一条声明层 finding：`{"code": "E_RUBRIC_DRAWING_AC", "severity": "P1", "path": "/tasks/0", "message": "AC-161 的替代验证没写成可执行命令", "evidence": ["AC-161", "DRW-0016/T11"]}`；
  反例是 `{"code": "E_RUBRIC_DRAWING_AC", "severity": "P1", "path": "/tasks/0", "message": "需要运行证据才算过", "evidence": ["AC-161"]}`——
  它要求实现沙箱，N4 下直接拒。

## P0–P3 是四档，不是形容词

- **P0 / P1 阻塞**：先修再继续派工；P1 没清完不许收口。
- **P2 记收口债**：可以继续施工，但收口时必须清零；**不许**自动降级成 p3。
- **P3 不阻塞**：但必须转成有 owner 与到期的欠账记录，只在报告里写一句不算。

同一处有多条时取**高的那一档**（P0/P1 取 P0，P1/P2 取 P1，P2/P3 取 P2）。
口径的权威是 `src/codist/prompts/review.md` 与 `codist.review_debt` 的策略常量；
码表在 `docs/DRAWING-CODES.md`，债务字段以校验器报错与 `fix` 行为准——本片不复制它们。

## 查债与核销

```bat
{python} -m codist.findings --severity p2 --open
{python} -m codist.review_debt list
{python} -m codist.review_debt check
```

- `findings --severity p2 --open` 只列未关闭的 p2；`--severity` 是闭集，写错档位直接拒。
- `review_debt check` 判清单的形状与到期；退出 0 才算债干净。
- 核销是**写一条新的债务记录**（状态改成已关闭），不是把旧行删掉；删行等于伪造清零。

## 收口前的债门

```bat
{python} -m codist.closure check --milestone M6
```

p1/p2 未关闭时收口必须被拒；p3 必须已经有 owner 与到期条件。
本片只读结论，不代 `closure` 判断。

## M7B 冲击锥、切片 pin 与双锚债核对

- **上游 pin 切片等价（`slice_digest.verify_upstream_pin`）**：判定 stale 必须用写死订阅集，不得用报告 `coverage` 代替：图纸 pin 取该图 `scope.req_refs`+`scope.ac_refs`（`arch` 覆盖模块/组件/全量 `layers`/相关 ADR 与 `target_state`/tech，跨图覆盖引用入口与依赖任务）；ARCH pin 取组件 `req_refs` 并集及关联 AC（已注册 ARCH 切片等价给 `W_ARCH_PRD_BEHIND_CLEAN`，不等价报 `E_ARCH_PRD_NOT_LATEST`）；PRD 取全集；`milestones` 严格比账本 `milestones.confirmed` 的 `(revision, plan_digest)`。未知类型、残缺快照或非 `pin_only` 空订阅一律 fail-closed。
- **冲击锥（`codist.impact_cone`）**：涉及修改/删除 REQ 或 AC 时，用 `{python} -m codist.impact_cone check`（或 `{python} -m codist.impact_cone check --pair PRD-0001.rev36__ARCH-0001.rev27`）核对 `codist/impact@2` 的 `cone.inputs[]` 排序清单、账本事件绑定与 `cone.sha256`（`E_IMPACT_CONE_MISMATCH`），并逐项核对 `three_defenses.contract_break` 覆盖 `second_order` 且证据路径存在（`E_IMPACT_CONE_UNANSWERED`）；禁止新建只读 `codist/impact@1`（生成用 `{python} -m codist.impact_cone record --help`）。
- **对齐修订与 `legacy_schema`**：复核 `--reason align` 修订时确认未夹带常规任务增删改，`align` 任务的 `declarations.retires` 非空且仅含 `absent_symbol`/`absent_literal`（长度 ≥3）/`absent_file`/`additive_only`（改删既有条款不得冒用 `additive_only`，否则 `E_ALIGN_RETIRE_REQUIRED`）；老图 `amend` 带 `legacy_schema` 的历史任务必须与父快照去键后逐字节一致（`E_LEGACY_TASK_MODIFIED`），`rev1` 禁用。
- **双锚例外与收口债门**：三张 ARCH 侧例外表（`arch/layers-allowlist.json`、`arch/clock-allowlist.json`、`arch/ratchet.json` 行内 `due`）使用 `M<N>[A-Z]?@YYYY-MM-DD`（里程碑已收口或过日期任一成立即逾期，新增整数报 `E_DEBT_DUE_BINDS_REV`）；四张日期表保持 `YYYY-MM-DD`。收口前须同时核对 `{python} -m codist.review_debt check` 与 `{python} -m codist.closure check --milestone M7B`（含 `RUN-DEBT` 畸形/过期与本里程碑双锚清零）。

## 不该做

- 不把 p2 自动降级成 p3，也不把“已修”写进报告就算清零。
- 不为让清单变绿去删条目或改 severity。
- 不一次加载两片：债务清完就换 `codist-supervisor`。
