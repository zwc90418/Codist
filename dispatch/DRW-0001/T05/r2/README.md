# T05 实现记录（DRW-0001 rev21）

> 结论：**T05 已实现并通过独立复审判定“能收”**。364 条测试全绿（基线 334 + T05 30）；无 p0/p1；5 条 p2 债务记录在案。

## 1. 身份与参数

| 项 | 值 |
|---|---|
| 图纸 | `DRW-0001` **rev21**，`drawing_hash = 9b893d82…` |
| PRD | `PRD-0001` **rev8**，`prd_hash = 38f4e15c…` |
| 任务 | `T05`「越界判定与 import_only」，`scope_drift#check`，5 步 |
| worker | codex `gpt-6.1-sol` / `xhigh`，主路径；r1 先提规则③方向歧义，r2 按出边口径实现 |
| 评审 | DSH 新会话 `deepseek-flash` / `high`，判“能收” |
| 测试 | 334（T05 前）→ **364**（T05 新增 30 条） |

## 2. 规则③口径（r2 裁定）

图纸正文写明“否则 T01 会因 W-18/W-19 顺带认领 `drawing.py` 与 `milestones.py`，`import_only` 当场作废”，因此：

- **只沿 authority 符号的 `wiring.from` 出边**取一跳目标模块；入边（`wiring.to == authority`）不认领调用方；
- W-18/W-19 是入边，`drawing.py`/`milestones.py` 对 T01 只按 `import_only` 判；
- `impl-line.diff` 必须 2，不能变 0；r2 已把这条写成回归。

## 3. 实现内容

- 新增 `src/codist/scope_drift.py`（331 行）：`parse_diff` 多段/多 hunk/上下文/行号；`judge` 纯函数；`check` 应用入口；CLI `-m codist.scope_drift check`；`SCOPE_CODES` 恰好 2 码且 fix 非空；不 import `codist.ledger`，不读 git、不写文件。
- 新增 `tests/test_scope_drift.py`（327 行，30 条）：十条 AC-67 + 出入边方向、精确符号、`import_only` 优先级、重命名双路径、畸形 diff、确定性、CLI 退出码、非法声明等。
- 新增 `tests/fixtures/scope-drift/{import-only,impl-line,undeclared}.diff`。

## 4. 独立复核

| 项 | 结果 |
|---|---|
| C-01 红 | 退出 1，`codist.scope_drift` 不存在/未实现 |
| C-02 | import-only 0 |
| C-03 | `tests.test_scope_drift` **30 条 OK** |
| C-04 | undeclared 2，首行点名 `src/codist/prd_checks.py:37` |
| C-05 | `discover` **364 OK** |
| impl-line | 2，首行 `E_SCOPE_DRIFT src/codist/drawing.py:80 已声明 import_only 却改了实现行…` |
| nope.diff | 3，无 Traceback |
| 确定性 | 同一 impl-line 跑两次 stdout 逐字相同；无绝对路径/主机名 |
| 方向 | W-18/W-19 入边不认领 drawing/milestones；W-23 出边认领 ledger_codes |
| 依赖 | 无 `codist.ledger` import；`judge`/`parse_diff` 无 IO；无 `git` |

## 5. 未解债务（p2，不阻断）

| id | 内容 | 归属 |
|---|---|---|
| T05 p2-1 | finding 缺“该行内容摘要（≤60 字符）”（图纸越界段明确要求） | T03/下一版 |
| T05 p2-2 | 只有 `diff --git` 头、无 `---/+++`/hunk 的段被当零变更接受 | T03/下一版 |
| T05 p2-3 | 测试属主用 `allowed`（authority + 出边目标）而非仅 `authority_of`；T06 可能经 W-18/W-19 认领 `tests/test_ledger_store.py` | T03/下一版图纸 |
| T05 p2-4 | `import_only` 先于测试属主判，比图纸“测试→import_only”顺序更严（无错误放行） | 记录 |
| T05 p2-5 | 绝对路径 DECL_INVALID 文案只写“不能含 ..”，未写“须相对” | 记录 |

## 6. 记录

- 合同：`dispatch/DRW-0001/T05/r1/prompt.md`、`r2/prompt.md`
- worker：`dispatch/DRW-0001/T05/r2/worker.md`（r1 为 propose 回执）
- 评审：`dispatch/DRW-0001/T05/r2/review.md`
- 本轮未 push、未改图纸/PRD/真实账本。
