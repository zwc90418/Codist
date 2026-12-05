# DRW-0019 注册收据（最终 rev3）

**结论：DRW-0019 已注册，最终为 rev3**（`drawing.validated` seq **239**，
`revision=3`，`reason=repair`，`drawing_hash=4216a19c7d3aef2e886d8ccbcc3c7d2cb48fd3abf28cf797dd5e4558f08ea725`）。
机器块 `codist/drawing@7`，pin **PRD-0001 rev31** / **ARCH-0001 rev17**；scope
**8 REQ / 12 AC**、3 个任务、27 个步骤、8 个 case、16 条入口/接线、4 个模块。

## 0. 三个版本

| 版本 | 事件 seq | 方式 | hash | 说明 |
|---|---|---|---|---|
| rev1 | 237 | `drawing check --stage full` | `2f17b432…` | 首注册；合同要求的 `revision: 1` |
| rev2 | 238 | `amend --reason repair --of 1` | `9bb5fdb7…` | r1 的 5 P2 / 2 P3：AC-42 过期反例、五片 skill 交付、人工记录、EP 引用 |
| rev3 | 239 | `amend --reason repair --of 2` | `4216a19c…` | r2 的两条声明形状 + 收口接缝合同 |

rev1 / rev2 的事件与产物（`drawings/DRW-0019.rev1.json` / `.rev2.json`）与对应占位都保留，
未被覆盖。本文件余下以 **rev3** 为准。

## 1. 逐条命令与退出码

命令均在 `F:\codist`，每条前设 `PYTHONPATH=src`、`PYTHONIOENCODING=utf-8`。

| # | 命令 | 退出码 | 摘要 |
|---|---|---|---|
| 1 | `py dispatch/DRW-0019/build_drawing.py` | 0 | 由 `block.json` 生成正文 + 机器块、算 hash、写 rev1 占位 |
| 2 | `py dispatch/DRW-0019/fix-gates.py` | 0 | 首跑 14 条阻塞：handover / config / time / 类级入口 / 负例码 |
| 3 | `py dispatch/DRW-0019/build_drawing.py` | 0 | 重生成已修机器块与占位 |
| 4 | `py -m codist.drawing check drawings/DRW-0019.md --stage list`（首跑） | 2 | 14 条；`gates.log` #1 |
| 5 | 同上（二跑） | 2 | 3 条；`gates.log` #2 |
| 6 | 同上（三跑） | 0 | `pass`，0 条 |
| 7 | `py -m codist.drawing check drawings/DRW-0019.md --stage full` | 0 | `pass`；rev1 seq 237 |
| 8 | `py -m codist.drawing registry rebuild --check` | 0 | 106 条（rev1 后） |
| 9 | `py -m codist.drawing registry`（裸命令） | 3 | 用法错误：只有 `rebuild` 子命令；改用 #8 + 直接读 REGISTRY |
| 10 | `py -m codist.review_placeholder check reviews/DRW-0019.rev1.placeholder.json` | 0 | rev1 占位合法 |
| 11 | `py dispatch/DRW-0019/fix-r2.py`；`build_drawing.py` | 0 | r1 修复：EP-16/W-16/C-14/C-15、D-12、EP 引用；生成 rev2 占位 |
| 12 | `py -m codist.drawing check drawings/DRW-0019.md --stage list`（rev2） | 0 | `pass` |
| 13 | `py -m codist.drawing amend drawings/DRW-0019.md --reason repair --of 1` | 0 | rev2 seq 238 |
| 14 | `py -m codist.drawing registry rebuild --check` | 0 | 107 条 |
| 15 | `py -m codist.drawing check ... --stage full`（rev2 重放） | 0 | `pass`，不追加事件 |
| 16 | `py -m codist.review_placeholder check reviews/DRW-0019.rev2.placeholder.json` | 0 | rev2 占位合法 |
| 17 | `py dispatch/DRW-0019/fix-r3.py`；`build_drawing.py` | 0 | r2 修复：移除证据 created、删 modified、接缝测试合同；生成 rev3 占位 |
| 18 | `py -m codist.drawing check drawings/DRW-0019.md --stage list`（rev3） | 0 | `pass` |
| 19 | `py -m codist.drawing amend drawings/DRW-0019.md --reason repair --of 2` | 0 | rev3 seq 239 |
| 20 | `py -m codist.drawing registry rebuild --check` | 0 | 108 条 |
| 21 | `py -m codist.drawing check ... --stage full`（rev3 重放） | 0 | `pass` |
| 22 | `py -m codist.review_placeholder check reviews/DRW-0019.rev3.placeholder.json` | 0 | rev3 占位合法 |
| 23 | `py -c "…重算 hash…"` | 0 | `parse_findings=0`；rev3 hash 与 confirmation、rev3.json 三方一致 |
| 24 | `Get-Content ledger/HEAD.json -Raw`；`Get-Content ledger/current.jsonl -Tail 1` | 0 | `last_seq=239`；末行 `type=drawing.validated`、`object.rev=3` |
| 25 | `Get-Content ...review-task.md \| codex exec ... -o codex-r1.md -` | 0 | 自评审 r1：P0/P1 无，P2×5、P3×2 |
| 26 | 同上（r2） | 0 | 自评审 r2：P0/P1 无，P2×4、P3×1 |
| 27 | 同上（r3） | 0 | 自评审 r3：见 `codex-r3.md` |

## 2. 注册事实（rev3）

- 事件：`drawing.validated` seq **239**，`at=2026-11-12T15:42:47.793Z`，
  `actor=codist.drawing/validator`，`object={id:DRW-0019,kind:drawing,rev:3}`，
  `reason=repair`。
- `drawing_hash`：`4216a19c7d3aef2e886d8ccbcc3c7d2cb48fd3abf28cf797dd5e4558f08ea725`
  （前 8 位 `4216a19c`）。
- `json_hash`：`898f7135859d8718bd35a150a2f6c7f0c53634fa5322ec0c2081a3384ae7a5d5`。
- 派生产物：`drawings/DRW-0019.rev1.json` / `.rev2.json` / `.rev3.json`；
  `drawings/REGISTRY.json` 三条 DRW-0019 条目。
- 占位：`reviews/DRW-0019.rev1/rev2/rev3.placeholder.json`，`artifact.hash` 分别为三版全值，
  `created_by=supervisor`，`target_milestone=M6`。
- confirmation（rev3）：`by=supervisor`、`at=2026-11-12T23:30:00+08:00`、
  `capability_ref=arch/grants/GRANT-M5C-M6-2026-11-12.json#grant_id`、
  `drawing_hash` 覆盖当前机器块（confirmation 不进 hash，所以 rev1→rev3 的 `at` 不变）。

## 3. 影响面 / 授权（与合同预期的差异）

合同预期 full 可能被 `E_IMPACT_HOLD` 挡住。**实测没有 hold**：当前对 PRD rev31 / ARCH rev17
判定 minor，通道③/④可用；`arch_impact.grant_allows` 在没有 `task` 上下文时先按
`scope.drawings` 匹配，未命中再按 `scope.milestones` 相交匹配——本图 `milestone=M6` 与授权
`scope.milestones=["M5C","M6"]` 相交，所以通道④放行。本轮没有改 grant、没有改影响面记录、
没有绕过；因此没有生成 `grant-draft.json`（合同只在被 `E_IMPACT_HOLD` 挡住时才要）。

留给督导确认：授权原文是「放行 M5C 收口与 DRW-0016 rev2 注册、M6 派工」，
`scope.drawings` 只列 DRW-0016；机器按 milestone 相交放行了第二张图。是否收紧到逐图由
operator 决定，不在本图写权内。

## 4. 自评审

- `codex-r1.md`：P0 无、P1 无、P2×5、P3×2。
- `codex-r2.md`：P0 无、P1 无、P2×4、P3×1；r1 的 AC-42 反例与 EP 引用关闭。
- `codex-r3.md`：**P0 无、P1 无、P2×1、P3×1**；两条声明形状关闭，AC-42 两条反例关闭，
  收口接缝给出委托链；P3（§5 仍写旧 `created`）在 r3 后按正文修正（不改机器块、hash 不变）。
- 三轮均 `-m gpt-6-astra`、`model_reasoning_effort="high"`、`-s read-only`、stdin 传提示。

## 5. 未证明 / 残留

1. **12 条 AC 的实现仍待施工轮**：`codist.findings`、`codist.rules`、`tests/test_review_channel.py`、
   `tests/test_review_closure.py`、`tests/test_findings.py`、`tests/test_review_policy.py`、
   `tests/test_rules_injection.py`、`tests/test_skills_inventory.py`、`tests/test_plan_report.py`
   都还不存在；green 步骤现在会失败，red 在施工前保持失败。本图不把“测试还没写”当已通过。
2. **manual 人工半**：AC-40/43/46/47 只有机器半；`dispatch/M6/manual.jsonl` 由督导在 M6 收口前
   写（D-10）。它不进 `created`：`forbidden: dispatch/**` 是实现禁区，证据由督导写。
3. **码表缺口（r2 残留 P2）**：`DRAWING_CODES` 没有 skill 漂移 / 规则块过期 / 报告过期的领域码；
   本轮写权不含 `src/codist/drawing_codes.py` 与 `docs/DRAWING-CODES.md`，不能造新码也不能登记。
   图里绑最接近的已登记码（`E_TRACE_UNKNOWN` / `E_CONFIRMATION_STALE` / `E_DOC_BOM`）并要求
   负例断言具体码；下一轮 repair 建议登记 `E_SKILL_DRIFT` / `E_RULE_STALE` / `E_PROGRESS_STALE`。
4. **收口接缝（r3 残留 P2）**：`review_debt#closure_gate` 是 p1/p2/p3 债务清零的唯一判定；
   DRW-0016 T12 的 `closure#run_cases` 在跑 case 前调用 `review_checks#gates`，后者**委托**
   本图的 gate，不再写成两道平行门。本图 T01/D-06 给出“真实 `closure.run_cases` + 注入假
   下游执行器”的测试合同（未清 p1/p2 时执行器 0 次；放行时 gate→runner 顺序）；实际调用点
   的改动在 DRW-0016 T12，本图不改 `closure.py`。两图施工顺序必须 DRW-0016 T12 的接缝先行。
5. **`review_channel` 与 DRW-0016 T12 同文件**：DRW-0016 认领 `argue_event`，本图认领
   `probe`/`backoff`/`reuse`；施工顺序“谁先建谁写文件，后建者只改自己符号区段”。
6. **模块属主移交**：`review_debt`（原 DRW-0014）、`review_channel`（原 DRW-0016）、
   `doctor`（原 DRW-0002）经 `handover[]` 移交给本图；`capability_ref` 指向 operator 派发
   本图的 `dispatch/DRW-0019/prompt.md`，不是那份 grant。
7. **`py -m codist.drawing registry` 没有列表子命令**：只有 `registry rebuild`；合同里
   “用 `registry` 复核”的字面命令会退 3。本轮用 `registry rebuild --check` + 直接读
   `drawings/REGISTRY.json` 复核，缺口记在这里。
8. **本轮未跑全量测试套件**：合同未要求；评审者也只做只读静态复核（未跑测试）。
