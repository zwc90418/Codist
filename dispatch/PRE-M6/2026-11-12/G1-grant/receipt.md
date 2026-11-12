# G1 收据：通道④可用 + 影响面记录加宽

## 结论

- **G1-A 完成**：`closure check/confirm`、`drawing check` 增加可选 `--now`，缺省取带时区的系统时钟；
  时钟只在 CLI 判定入口取一次，沿 `check_hold(..., now=...)` 注入。过期、坏形状、无授权三种情况仍
  fail-closed；非法 `--now` 退 3。`impact status/check` 也改为缺省系统时钟并用同一校验器，
  因此 `impact check` 不再因“存在授权但没注入时钟”报 `E_IMPACT_GRANT_SHAPE`。
- **G1-B 完成**：用 `py -m codist.impact record --write` 重写为
  `arch/impacts/PRD-0001.rev30__ARCH-0001.rev16.r2.json`，`affected` = 旧集合 ∪ PRD 候选集，
  `level` 仍为 `minor`，`revision=2`，`evidence` 由工具重算。
- **验证**：`impact check` 退出 0；`closure check --milestone M5C` 缺口 0 且无 `E_IMPACT_HOLD`；
  全量 `2513 tests OK`、0 失败（最终跑）。

## 环境说明

本机未把仓库安装成包，直接 `py -m codist...` 会 `ModuleNotFoundError`；所有命令均在
`$env:PYTHONPATH="F:\codist\src"` 下执行（`tests` 包会自行把 `src` 放进 `sys.path`）。

## 逐条命令与退出码

| # | 命令 | 退出码 | 结果摘要 |
|---|---|---:|---|
| 1 | `py -m codist.impact check` | 0 | `记录可用：arch/impacts/PRD-0001.rev30__ARCH-0001.rev16.r2.json（等级 minor）` |
| 2 | `py -m codist.impact status` | 0 | 等级 minor；`affected` 已加宽；通道④「可用（1 条未过期授权）」；授权 `GRANT-M5C-M6-2026-11-12` 到期 `2026-11-30T23:59:59+08:00` |
| 3 | `py -m codist.closure check --milestone M5C` | 0 | `缺口 0`；无 `E_IMPACT_HOLD`（hold 已由通道④放行） |
| 4 | `py -m codist.closure check --milestone M5C --now 2026-12-01T00:00:00+08:00` | 2 | 反向证据：授权过期后仍报 `E_IMPACT_HOLD` + `E_IMPACT_GRANT_EXPIRED`（fail-closed 不变） |
| 5 | `py -m codist.impact check --now not-a-time` | 3 | `E_USAGE`，不是静默回退系统时钟 |
| 6 | `py -m codist.closure check --milestone M4 --now not-a-time` | 3 | `E_USAGE` |
| 7 | `py -m codist.drawing check <path> --now not-a-time` | 3 | `E_USAGE` |
| 8 | `py -m unittest tests.test_arch_impact_gate tests.test_arch_unblock tests.test_arch_impact` | 0 | `Ran 61 tests ... OK` |
| 9 | `py -m unittest discover -s tests -t .` | 0 | `Ran 2513 tests ... OK`（0 failures/errors） |

## 记录重写命令与证据

实际执行的写盘命令（退出码 **0**，输出末行为
`已写 arch/impacts/PRD-0001.rev30__ARCH-0001.rev16.r2.json`）：

```bat
py -m codist.impact record --prd-rev 30 --arch-rev 16 --level minor ^
  --components "adapters,closure,dispatch,gates,ledger,ownership,review,spec-arch,spec-drawing,spec-prd" ^
  --modules "arch_impact,closure,closure_model,declarations,drawing,drawing_checks,drawing_schema,drawing_selfproof,ledger_core,milestones,prd,prd_registration,prd_schema,review,review_channel,review_checks,review_model,review_rubric,review_schema,review_store,review_placeholder" ^
  --milestones "M5C,M6" --drawings "DRW-0016,DRW-0018" ^
  --summary "PRD rev30 新增 REQ-124..139 并改写 REQ-15/18/19/57/108；ARCH rev16 重钉并加 7 个评审模块，组件集合不变" ^
  --rationale "按 PRD 候选集加宽 affected（现有集合 ∪ PRD 候选集，只加宽不缩）；ARCH diff 无删除/换层/组件增删、只有新增模块，level 仍为 minor（工具未改等级口径）" ^
  --decided-by supervisor ^
  --capability-ref "operator@2026-11-11T20:20+08:00:M5C 与 M6 需求及计划由督导代签（操作员本会话明确授权）" ^
  --at 2026-11-12T18:19:15.699707+08:00 --revision 2 --write
```

- `at` = `2026-11-12T18:19:15.699707+08:00`（带时区，本次重写时间）。
- `decided_by=supervisor`，`capability_ref` 与 revision 1 完全一致。
- `evidence` 由工具重算：`diff_sha256=b424dcf3…a970a`，`diff` 为 ARCH rev15→rev16，
  `components.added/removed=[]`、`modules.removed=[]`、`modules.relayered=[]`、
  `flags=["modules"]`，`verified_content=true`。
- 等级判定口径未变：工具不自动推导 level；按同一 ARCH diff 的三条口径（无组件增删、无模块删除、
  无换层）仍落在 `minor`，因此没有手改等级。

## 改动清单

实现：

- `src/codist/arch_impact.py`：新增 `now_iso()`（唯一系统时钟来源）与 `clock_arg()`；
  被 hold 时把授权不可用的诊断（过期/坏形状/缺时钟）一并报出。
- `src/codist/closure.py`：`check`/`confirm` 增加 `--now`（缺省系统时钟，只取一次）；
  `check` 现在与 `confirm` 同源报告 `E_IMPACT_HOLD`；`_impact_hold_findings` 注入 `now`。
- `src/codist/drawing.py`：`validate_machine`/`check_file` 增加 `now`，`drawing check --now`
  沿 `check_file → validate_machine → run_checks → check_impact_gate → check_hold` 传递。
- `src/codist/drawing_checks.py`：`run_checks` 增加 `now` 并传给 `check_impact_gate`。
- `src/codist/drawing_arch_pin.py`：`check_impact_gate` 保留授权诊断的原始 code/path，
  只把主 `E_IMPACT_HOLD` 映射到图纸路径。
- `src/codist/impact.py`：`status`/`check` 缺省系统时钟；`--now` 用 `clock_arg`；非法值退 3。

数据 / 基线：

- `arch/impacts/PRD-0001.rev30__ARCH-0001.rev16.r2.json`（新增，revision 2）。
- `docs/capability-baseline.json`：新增两条能力 `cli:codist.closure#opt:--now`、
  `cli:codist.drawing#opt:--now`（`claimed_by=AC-119`，即 REQ-98 通道④），
  `ratchet.total` 346→348。
- `tests/test_code_capability_trace.py`：冻结摘要更新为 `4f7f6edd…cb3d8`（基线条目变了）。
- `tests/test_capability_claim_binding.py`：清单条数 346→348。

测试（`tests/test_arch_unblock.py`，本轮新增 16 条中的关键项）：

- `ClockInjectionTest`：未过期授权消 hold；过期仍 hold 且报 `E_IMPACT_GRANT_EXPIRED`；
  坏形状仍 hold 且报 `E_IMPACT_GRANT_SHAPE`；无 `arch/grants/` 与旧判据逐码一致；
  `check/confirm` 缺省取钟各 1 次；`confirm` 在证据收集前挡住过期授权；
  `impact status/check` 缺省取钟、显式 `--now` 不取系统时钟；非法 `--now` 退 3。
- `DrawingClockInjectionTest`：`--stage list` 与 `--stage full` 都在有授权时不报
  `E_IMPACT_HOLD`、过期后仍报；坏形状保留 `E_IMPACT_GRANT_SHAPE`；缺省取钟一次、
  显式 `--now` 不取系统时钟；非法 `--now` 退 3。
- `WidenedRepoRecordTest`：真实仓库 r2 的四个集合 = r1 ∪ PRD 候选集，`level=minor`、
  `revision=2`、`capability_ref` 不变，`validate_record` / `validate_against_record` /
  `verify_content` 全通过。

新增交付文件：

- `dispatch/PRE-M6/2026-11-12/G1-grant/review-task-r1.md`、`codex-r1.md`
- `dispatch/PRE-M6/2026-11-12/G1-grant/review-task-r2.md`、`codex-r2.md`
- `dispatch/PRE-M6/2026-11-12/G1-grant/review-task-r3.md`、`codex-r3.md`
- 本收据与 `report.md`

工作树既有改动（不是本轮产生，未纳入本收据）：`dispatch/PRE-M6/2026-11-12/T02-claims/report.md`；
未跟踪的 `arch/grants/`（授权原文）与 `dispatch/PRE-M6/2026-11-12/AB-evidence/` 也在本轮开始前已存在。

## 自评审轮次与最终计数

| 轮次 | P0 | P1 | P2 | P3 | 处理 |
|---|---:|---:|---:|---:|---|
| r1（`codex-r1.md`） | 0 | 0 | 3 | 1 | 全部 P2 修复：保留图纸授权码；补 confirm/CLI/full/默认取钟测试；加记录回归测试（P3 记下） |
| r2（`codex-r2.md`） | 0 | 0 | 1 | 1 | P2 修复：补 `impact check` 的默认/显式时钟测试；P3 由本收据补命令证据 |
| r3（`codex-r3.md`） | 0 | 0 | 0 | 1 | 确认 r2 唯一 P2 关闭；P3 仅余过程收据（本文件已补） |

红绿验证（临时回退后恢复，未提交）：

| 回退点 | 结果 |
|---|---|
| `closure.check` 去掉 `now=now` | `test_unexpired_grant_removes_the_close_hold` 变红 |
| `drawing_checks.run_checks` 把 `now` 改成 `None` | `test_grant_removes_the_drawing_hold_until_it_expires` 变红 |
| `impact.main` 把 `check(root, now=now)` 改成 `check(root)` | `test_impact_check_uses_default_and_explicit_clock` 变红 |
| 删除 r2 记录 | `impact check` 恢复 `E_IMPACT_PRD_FLOOR`（退出 2） |

## 未能证明的事项

- **没有在真实仓库跑 `closure confirm`**（任务边界明确禁止；收口事件由督导写）。因此“真实 confirm
  在有效期内退 0”只由临时夹具测试 + 真实 `closure check` 证明；真实 confirm 的写入仍待督导执行。
- **`record --write` 的历史执行输出没有逐字落盘**：本收据记录了实际命令、`--at`、退出码与写出的文件；
  记录内容由 `WidenedRepoRecordTest` 重算 diff/摘要并校验。若要求“执行时的完整 stdout 原样归档”，
  这一项无法补造。
- **全量套件在 `PYTHONPATH=src` 下运行**（本机未安装包）。若验收环境的解释器已安装 codist，命令等价。
- **授权有效期依赖当前日期**：`impact status/check` 缺省系统时钟，当前 2026-11-12 在
  `2026-11-30` 前故通道④可用；过期后按 fail-closed 仍会挡住。
