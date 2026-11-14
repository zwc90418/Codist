# M6 收口单（2026-11-14 深夜版）

> 结论先行：**M6 的判据在仓库副本上已经缺口 0**（`30 REQ / 35 AC / 71 任务证据 / 35 AC 证据`，
> 内容摘要 `a1dd2575…d9b7`）。真实仓库根上还**差最后一道保护**（把写账本的证据命令纳入隔离，
> `T12-fix2` 在跑），补完即具备收口条件。真实账本至今仍 240 条，未被写过。

## 1 已经做完的（本日）

| # | 事项 | 证据 |
|---|---|---|
| 1 | DRW-0016 的 12 张任务全部交付并验收（T01…T12） | `dispatch/DRW-0016/*/report.md`，各轮全量与门 |
| 2 | 两条真回归修掉（resign 被注册门误挡、夹具根 closure 被当自指） | `a2d84ca`，`T12-fix` |
| 3 | 4 条人工 AC 由 supervisor 签署 | `dispatch/M6/manual.jsonl` + `dispatch/M6/manual/*.txt` |
| 4 | 103 条拆分建议裁决（reject 59 / defer 44 / accept 0） | `reviews/PRD-0001.split-decisions.json` |
| 5 | 副本全量收口预检缺口 0 | 三次预检，`%TEMP%\m6-precheck*` |

## 2 收口前还差什么

| # | 事项 | 谁做 | 状态 |
|---|---|---|---|
| A | 写账本命令纳入 closure 隔离（`prd confirm/register`、`arch register`、`milestones confirm`、`drawing register`） | worker（`T12-fix2`） | 在跑 |
| B | 补完后在新副本上跑第 4 次预检确认仍缺口 0 | 督导 | 待 A |
| C | 真实根 `codist.closure check --milestone M6` | 督导 | 待 A+B |
| D | `codist.closure confirm --milestone M6`（写收口事件 + `docs/closure/M6.json`） | 督导 | **需操作员点头** |
| E | RUN9：建沙箱跑实验，与 RUN8 对比（过程 + 产物质量） | 督导 | 待 D |

## 3 收口命令与预期

```bat
set PYTHONPATH=src
set PYTHONIOENCODING=utf-8
py -m codist.closure check  --milestone M6        :: 预期 exit 0、缺口 0
py -m codist.closure confirm --milestone M6       :: 预期 exit 0，追加 milestone.closed，写 docs/closure/M6.json
py -m codist.plan --write                          :: 收口后重生成进度报告
py -m codist.ledger verify --full                  :: 预期 exit 0（哈希链自洽）
```

预期账本变化：`240 → 241`（`milestone.closed`），对象 `{kind: milestone, id: M6}`。
**除这一条外不应有任何新事件**；若出现第二条，立刻停手并报告。

回滚口径：账本 append-only，**没有回滚**。因此 D 之前必须确认：
①`closure check` 在真实根上缺口 0；②跑完 `ledger verify --full` 退 0；
③除 `milestone.closed` 外无新事件。

## 4 需要操作员裁决的三件事

| # | 事项 | 我的建议 | 你的选择 |
|---|---|---|---|
| 1 | 44 条 `defer` 的拆分建议 | 保持 defer，M7 逐条判；`accept` 会拆 REQ 边界＝需求变更，必须你批 | 同意 / 点几条 accept |
| 2 | AC-43 的第三步（六档都出现过） | 口径齐、实表命中 4 档（另两档当前无实例），已在证据里如实写；按「判据成立」签 | 认可 / 要求补造实例（不建议） |
| 3 | 是否现在收口 | 建议**明早**：等 `T12-fix2` 落地 + 第 4 次预检，再一次性 `check` → `confirm` → `verify` | 现在收 / 明早收 |

## 5 RUN9 计划（收口后立即执行）

- 沙箱：沿用 `dispatch/RUN8/build8.py` 的建场脚本，新建 `dispatch/RUN9/`，**不覆盖 RUN8**。
- 对比维度：①过程（派工轮次、评审轮数、返工次数、门禁拦截次数）；②产物质量（PRD/图/代码的
  可执行证据数、被评审拦下的真问题数、收口一次通过率）；③耗时。
- 交付：`dispatch/RUN9/report.md`，含与 RUN8 的逐项对照表与结论（是否达到「M6 完工＝需求实现」）。

## 6 已知的口径与偏差（如实记录）

1. **AC-43**：六档定义在 `docs/PROGRESS.md` §9；本期实表命中 4 档（`PRD 已注册 / 图纸已注册 /
   当前实施图纸 / 当前任务`），`需求未决`、`需求明确` 无实例——因为 139 条需求都已过注册阶段。
2. **44 条 defer**：M6 收口时这 44 条 REQ 仍是「评审建议拆分、未拆」的状态，`owner=supervisor`、
   `due=2026-12-31`，在 `split-decisions.json` 里可查。
3. **`reviews/REVIEW-DEBT.json` 的 22 条历史债**：owner=supervisor、due=2026-12-31、
   target=M5，属 M5 结转，不阻塞 M6（`closure_gate` 只读 `P2-DEBT.json`，当前空仓）。
4. **T06 的 X-01 偏差**：图纸写「同一状态下 `milestone_close` 仍报 hold」，实现沿用既有语义
   （授权按里程碑放行该里程碑的 confirm/close），未改 `test_milestone_hold`。这条**未写进图纸
   rev5**（收口不依赖它，故今晚不动图纸与账本）。
