# 工具修复 B7：`repair_amend@1` 必须能被 `codist.grant record` 记录

本班职责：修一个**硬墙缺陷**——`codist.drawing amend --apply` 要求“current repair-amend grant”，
但记录授权的 CLI 闭集里没有这个 kind，导致**任何** repair amend 都无法执行（DRW-0056 rev6 就卡在这里）。

根因与证据见 `dispatch/M10/defect-log.md` 的 **B7**；本次复现见 `dispatch/M10/status.md` 2026-12-03T20:55 段。

## 0. 环境

```powershell
cd F:\codist
$env:TEMP='F:\codist\.tmp'; $env:TMP='F:\codist\.tmp'
$env:PYTHONPATH='F:\codist\src'
```

## 1. 现状（必须自己复现一次）

```powershell
E:\python\python.exe -X utf8 -m codist.grant record --role supervisor --actor-id codist.supervisor `
  --capability-ref 'operator@2026-12-03T20:51-05:00:drw0056-rev6-writeset' `
  --reason 'repair_amend: rev6 写集补登' `
  --object-kind drawing --object-id DRW-0056 --revision 6 `
  --expires-at '2026-12-31T23:59:59+08:00' `
  --scope '{"kind":"repair_amend@1","drawing_id":"DRW-0056","revision":6}'
# 期望现在报：E_SEGMENT_TAMPERED … scope.kind 必须是 [evidence_waiver@1, fastlane@1, gate_adjudication@1, historical_close@1, ratchet_headroom@1] 之一
```

## 2. 要做的（最小改动）

1. **`src/codist/ledger_shapes.py`**：把 `repair_amend@1` 加进 grant scope 的 kind 闭集；字段闭集按
   `{kind, drawing_id, revision}`（`drawing_id` 用 `DRW-\d+` 形状、`revision` 正整数、`kind` 常量）。
   形状校验与其它 kind 一致（未知字段/类型错误仍 `E_SEGMENT_TAMPERED`）。
2. **`src/codist/grant.py`**：让 `record` 对 `repair_amend@1` 走同一套校验与落账（若闭集集中在 ledger_shapes，
   这里可能零改动——**不要为了对称而加代码**）。
3. **不改** `supervisor_authority._repair_grant_matches` 的判据：它已接受
   “`grant.recorded` + object 是 drawing + revision ∈ {base,cand} + `reason` 以 `repair_amend:` 开头 + 未过期”。
   你的修复要让 CLI 能落出**满足这三条的**事件即可。
4. **测试**：在既有 grant 测试文件里加一例——用 `--scope {"kind":"repair_amend@1",…}` 记录成功，
   且 `supervisor_authority._repair_grant_matches` 对该事件返回 True；再加一例反例（`drawing_id` 不合法或
   `revision` 非正 → 仍拒）。测试文件按现有命名习惯选（`tests/test_grant*.py` 或最近的同类文件）。

## 3. 预算

`ledger_shapes.py` 的棘轮上限是 **605/605（零余量）**：加一个字符串常量不增行；若必须增行，
把等量的重复分支合并掉。`grant.py` 若需要增行，也按净增 ≤0 处理。测试文件无硬顶。
不许压行、不许一行多语句、不许删解释性注释、不许抬上限。

## 4. 验收（落 `run/toolfix-b7/`）

| # | 命令 | 判据 | 证据 |
|---|---|---|---|
| C-1 | 上面 §1 那条 `grant record`（**改用 `--root run/toolfix-b7/sandbox` 的副本根**，不许污染真实账本） | 成功落账，打印 seq | `run/toolfix-b7/01-grant.out` |
| C-2 | `-m unittest tests.test_m10_grant` 或你选定的 grant 测试模块 | 全绿 | `run/toolfix-b7/02-test.out` |
| C-3 | `-m unittest tests.test_m10_repair tests.test_m10_dispatch_wiring` （回归） | 全绿 | `run/toolfix-b7/03-regression.out` |
| C-4 | `-m codist.arch check arch/ARCH-0001.md --root .` | exit 0 | `run/toolfix-b7/04-arch.out` |
| C-5 | `git diff --check -- src/codist tests` | exit 0 | `run/toolfix-b7/05-diff-check.out` |
| C-6 | 两文件行数 | `ledger_shapes` ≤605、`grant` 净增 ≤0 | `run/toolfix-b7/06-budgets.out` |

**注意**：C-1 必须在**沙箱副本**里跑（复制 `ledger/` 与必要文件到一个临时根），
**绝不许**往真实账本 `ledger/current.jsonl` 里写事件。

## 5. 硬规矩

不 commit、不动真实账本/图纸/ARCH/`reviews/`/`arch/REGISTRY.json`、不跑 `arch register`、
不改任何 AC 与既有断言、不开宿主 Goal。每项最多试 2 次；不成就写 `blocked.md`。

## 6. 报告（`dispatch/M10/toolfix-b7/report.md`，首行 `STATUS: done`）

1. 改了哪几处（函数:行）、为什么这是最小改动。
2. C-1…C-6 结果 + `ledger_shapes` 行数前后。
3. 明确写：**真实账本零写入**（沙箱副本路径）。
4. 说明 rev6 amend 现在能否执行（不要自己执行 amend）。
