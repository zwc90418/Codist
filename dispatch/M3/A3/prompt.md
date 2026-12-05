# A3 派工：DRW-0004 rev5（REQ-74 + close/reopen + `--help` 换真命令）

## 0 角色与目标

你是 codist 被督导派工的施工会话，**只做 A3 这一轮**。目标：
1. 补齐 REQ-74 的三条实现缺口（重开后冻结判定、repair/fix-only 限制、写权回收断言）；
2. 给 `codist.drawing` 加真实写入口 `close` / `reopen`（写 `drawing.closed` / `drawing.reopened`，重开次数计入预算）；
3. 把 DRW-0004 EP-01 的 `{python} -m codist.drawing --help` 弱证据换成真实命令；
4. 产出 **DRW-0004 rev5 候选图纸** 与干跑记录，交督导应用/注册；**你不要直接改 `drawings/DRW-0004.md`**；
5. 自己调 codex 只读 review，改到本轮无 P0/P1，写报告。

## 1 环境

- 仓库根 `<仓库根>`；先设 `$env:PYTHONPATH="<仓库根>\src"`。
- 必读：`drawings/DRW-0004.md`（rev4，`@5`，scope `REQ-39/73/74/75`）、`prd/PRD-0001.md` 的 REQ-74/AC-93、`src/codist/drawing.py`（`drawing_closed`/`close_drawing`/`reopen_drawing`）、`drawing_checks.py`、`drawing_codes.py`、`tests/test_drawing*.py`、`docs/TODO.md` §5-8/§5-9、`dispatch/M2/round-2026-11-04c-report.md` 的 REQ-74 段。

## 2 硬边界

- **不写 Git**（不 add/commit/stash/checkout/push）。
- **不写账本**：不在真实 `ledger/` 上 append；不跑 `drawing check --stage full`、`closure confirm`、`register`。测试用临时 `--root`/tmp 夹具。
- **不改 `drawings/**`、`prd/**`、`reqdiscuss/**`**。DRW-0004 的修改写到 `dispatch/M3/A3/DRW-0004.rev5.candidate.md`（整份候选），督导应用。
- 不改已有测试期望来“过”；不放宽检查；不删 AC/交付物/步骤。
- 只改 `src/**`、`tests/**`、`dispatch/M3/A3/**`、`dispatch/DRW-0004/dry-run.md`（只追加 rev5 干跑段）。

## 3 任务

### 3.1 代码实现
- `drawing_closed(block, events)`：`drawing.reopened` 出现在最近一次 `drawing.closed` 之后时，不得再判为冻结；重开后重新取得写权。
- 重开限制：重开后只允许 `repair` / `fix-only` 任务；已受理任务的 `traces` 与断言/expected 不可改；违反报新码或复用既有闭集码（新码必须进 `drawing_codes.py` 闭集 + fix + 文档）。
- 写权回收：重开的图不得把已交给别的图/任务的模块抢回来；在合适的检查器里给断言。
- `codist.drawing close` / `reopen` 子命令：
  - `close` 写 `drawing.closed`（含 reason/scope/actor），`reopen` 写 `drawing.reopened`（reason、批准人、capability_ref、范围）；
  - 重开次数 ≥3 拒绝（已有预算代码，复用）；
  - 只在真实 CLI 调用时写账本；测试用 tmp root + 假 ledger，不碰真实账本。
- 测试：重开冻结、repair-only、traces/断言不可改、写权回收、close/reopen 事件形状、重开预算、CLI 退出码；全部离线。

### 3.2 DRW-0004 rev5 候选
- 基于当前 rev4 生成整份候选 `dispatch/M3/A3/DRW-0004.rev5.candidate.md`：
  - `revision: 5`，其余 scope/wiring 尽量不动；`@5`（A5 才升 `@6`）。
  - EP-01 的 `invoke`/`e2e` 换成真实命令（建议 `{python} -m codist.drawing check --stage list drawings/DRW-0004.md`，以实际能跑、且不触发 `E_ENTRY_RELABELED` 为准；若必须改成 `ref`，在 diff 说明里写清）。
  - 新增 `close`/`reopen` 入口（EP-06/EP-07 或合适编号）、对应 task 步骤/交付物/expected；REQ-74/AC-93 的 traces 保持。
  - 新增/更新步骤时，命令必须能解析（`E_STEP_CMD_UNRESOLVED` 不能出现）；e2e 与 invoke 同签名。
- 跑 `py -m codist.drawing check --stage list dispatch/M3/A3/DRW-0004.rev5.candidate.md --root <仓库根>`，把 findings 清零或逐条说明；不要 `--stage full`。
- 在 `dispatch/DRW-0004/dry-run.md` 追加 rev5 干跑段：对象、rev5、候选路径、判据映射、缺口与处置。

### 3.3 codex review（必须）
写 `dispatch/M3/A3/codex-task.md`，用：

```powershell
Get-Content dispatch/M3/A3/codex-task.md -Raw -Encoding UTF8 | codex exec -m gpt-6-astra -c model_reasoning_effort="high" -s read-only -C <仓库根> -o dispatch/M3/A3/codex.md -
```

注意：模型 `gpt-6-astra`，强度 `high`，**不是** `gpt-6-astra-high`。让 codex 只读评审：三条缺口是否真补、close/reopen 是否真写事件/是否可能越权、候选图是否真能过 `--stage list`、EP-01 是否仍是弱证据、测试是否假绿。有 findings 就改，重复到无 P0/P1（目标无 findings）。`.err` 不是结论。

### 3.4 报告
写 `dispatch/M3/A3/report.md`：
- 结论；改了哪些文件；候选图路径；`check --stage list` 的 exit code/findings；
- codex P0/P1/P2 与逐条处置；全量测试 `Ran ... / OK`；
- `git status --porcelain` 实际输出（不得有 drawings/prd/reqdiscuss/ledger 改动）；
- 督导应用候选图 + 注册的步骤建议（含需要 override 的 scope）。

完成后结束本轮，等督导确认；不要派下一轮、不要写 Git/账本/图纸。

## 4 验收

1. 新增测试通过；全量 `py -m unittest discover -s tests -t .` OK。
2. `drawing check --stage list` 对候选 exit 0（或 findings 逐条解释并由督导裁决）。
3. `dispatch/M3/A3/{DRW-0004.rev5.candidate.md,drawing-diff.md,report.md,codex.md}` 齐全；`dispatch/DRW-0004/dry-run.md` 有 rev5 段。
4. 无 Git/账本/`drawings/**`/`prd/**`/`reqdiscuss/**` 改动。
