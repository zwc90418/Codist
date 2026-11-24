# M8 收口 runbook（2026-11-24 起，逐条可执行）

> 顺序是**算出来的**，不是口味：五件修补 → ARCH rev31 → 图纸 rev2 → 12 门禁 → 关图 → 里程碑。
> 每一步的"为什么在这个位置"写在 `dispatch/M8/REPAIR-01/SPEC.md` 与 `dispatch/M8/OPS-LOG.md` §24。

## 0. 前置（已完成）

- `DRW-0024` T01–T05 全部 `task.accepted`（seq 385 / 396 / 399 / 402 / 405）。
- 12 道门禁全 0（`py -X utf8 dispatch/M8/tools/run_gates.py`）。
- `reviews/RV-0007.json` 是 AC-23 的正式正例（束 694 字节）；旧字节在 `tests/fixtures/arch-history/RV-0007.json`。

## 1. REPAIR-01 五件（顺序固定）

| 步骤 | 命令 | 判据 |
|---|---|---|
| F05 | `run_worker.py --prompt-file dispatch/M8/REPAIR-01/F05/prompt.md --out dispatch/M8/REPAIR-01/F05/report.md` | `tests.test_next_preflight` 7 例；`next.py` ≤ 658；`worker.py` 一字未改 |
| F02 | 同上（F02） | `drawing.py` ≤ 1533；`test_drawing_amend` 5 例；`arch/ratchet.json` 未改 |
| F03 | 同上（F03） | `impact_points.py` ≤ 400；成对用例 |
| F01 | 同上（F01） | `drawing_relations.py` ≤ 397；6 条新用例；`_gaps` 不再假绿 |
| F04 | 同上（F04） | `drawing_arch.py` 判 consumes 层方向；DRW-0024 **会红**（预期，rev2 修） |

每件完成后：督导独立复验 → 提交 → 在 `CLOSURE-CHECKLIST.md` 勾掉 → 再派下一件。

## 2. ARCH rev31（钉住收口的版本）

```
py -X utf8 dispatch/M8/tools/arch31_build.py            # 3 模块转正 + 整份基线按实测重冻 + 删全部 approval/due
py -X utf8 dispatch/M8/tools/arch31_grant.py            # grant.recorded（reason 由 arch_ratchet._reason 原样算）
py -X utf8 -m codist.arch check arch/ARCH-0001.md       # 必须 exit 0
py -X utf8 -m codist.impact_cone record                 # 生成 PRD37×ARCH31 的 impact@2
py -X utf8 -m codist.impact check                       # 必要时按 E_IMPACT_PRD_FLOOR 加宽 affected
# 评审（独立只读，15 分钟/轮，通常 2–4 轮）→ reviews/ARCH-0001.rev31.review.json（含 coverage REQ-94）
py -X utf8 -m codist.arch register arch/ARCH-0001.md
py -X utf8 -m codist.plan --write                       # ARCH 头变了，派生计划要重生成
```

判据：`arch/ratchet.json` 与 `arch/ratchet-baselines/ARCH-0001.rev31.json` 字节相同；零 `approval`、零 `due`；
`arch_impact.py` 1768→1565、`next.py` 658→（F05 之后的实测值）；`03..12` 门禁全 0。

## 3. 图纸 rev2（一次升版）

```
py -X utf8 dispatch/M8/tools/build_drw0024_rev2.py       # 重钉 rev31 + 28 条声明回登 + 消费边改挂 + 契约补登
py -X utf8 dispatch/M8/tools/drw0024_placeholder.py      # 占位按模板重写（hash + reason）
py -X utf8 dispatch/M8/tools/probe_amend.py dispatch/M8/M8B/DRW-0024.rev2.md repair   # 必须 0 blocking
py -X utf8 -m codist.drawing check dispatch/M8/M8B/DRW-0024.rev2.md --stage full      # exit 0
py -X utf8 -m codist.drawing amend dispatch/M8/M8B/DRW-0024.rev2.md --reason repair --of 1
py -X utf8 dispatch/M8/tools/drawing_decl_audit.py DRW-0024   # 0 UNDECLARED
py -X utf8 -m codist.drawing check drawings/DRW-0024.md --stage full                   # exit 0
```

然后**逐条重写受理事实**（新 `object.rev = 2`）：`task.completed` / `task.accepted` ×5，
块的字节变了的**不许**复制旧断言；用 `dispatch/M8/tools/rebase_tasks.py` 的思路（块字节比对）。

判据：5 条 rebase 事实在 `ledger view --tier 1` 里能看到 5 个 accepted；`drawing check` exit 0；
12 道门禁全 0。

## 4. 关图与里程碑

```
py -X utf8 -m codist.drawing close drawings/DRW-0024.md --reason "<列七任务与十条约 AC>"
py -X utf8 -m unittest discover -s tests -t .        # 全量；红项逐条归类（E4）
py -X utf8 dispatch/M8/tools/run_gates.py
py -X utf8 -m codist.milestones close M8 --reason "<逐条引 CLOSURE-CHECKLIST 的凭据>"
```

`E4`（17 条全量红）必须在 `milestones close` 之前**逐条归类**：A=施工期真实仓状态（随本批转正）、
B=需要修（修掉）、C=历史快照（写进 `tests/fixtures/` 并把断言改成"回放不变"）。

## 5. 不许做的事

- 不许把 `arch/ratchet.json` 当数字游戏改（没有同版 ARCH 就是 `E_ARCH_RATCHET /ratchet/baseline`）。
- 不许在验收时采信 worker 自述；每条判据都由督导实跑。
- 不许为了让门禁变绿去改 `reviews/**` 的正式记录；评审债只能"补评审"或"登记到期"。
