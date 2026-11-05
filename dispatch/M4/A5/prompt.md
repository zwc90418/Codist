# A5 施工派工：M4 任务证据与收据（`DRW-0014`）

> 你是**施工会话**（worker），不是督导。仓库根 `F:\codist`，分支 `main`。
> **开工前置**：`drawings/DRW-0014.md` 已注册（`drawing.validated` 存在、`--stage list` 0）；
> `py -3 -m codist.closure check --milestone M4 --json` 能跑（允许有 gaps，但要看清缺什么）。
> 本轮只做一件事：把 M4 图纸的 8 个任务的 `expected` 命令逐条跑出**可复核收据**，
> 补齐 `tests/test_artifact_review.py`（若缺），并让 `closure check --milestone M4` 的 gaps 收敛到 0。
> 注册/收口由督导做；**不改已注册图纸**、不写账本、不提交。

## 0 硬边界

1. 不改 `drawings/**`、`prd/**`、`arch/**`、`docs/plan.milestones.json`；不改 A2/A4 已交付的 `src/**` 语义。
2. 允许新增：`dispatch/DRW-0014/T0x/receipt.md`、`dispatch/M4/A5/**`、`tests/test_artifact_review.py`（若缺）；允许修**测试**里的明显缺口（先报理由），不允许改判据/放宽门。
3. 不写真实账本（保持开工时行数，预计 173）、不提交 Git。
4. 不碰 `tests/fixtures/{close-cycle,amend-cycle,scope-change}`。
5. `$env:PYTHONPATH=(Resolve-Path .).Path + '\src'`；`py -3`。

## 1 收据格式（每任务一份）

`dispatch/DRW-0014/T0x/receipt.md`，至少：

- 任务 id/标题、认领的 AC、`expected` 的 X-xx 列表；
- 每条 step 的**原命令、退出码、关键 stdout/stderr**（不要只写“通过”）；
- 每条 AC 的判定：命令输出里哪一行/哪个测试名证明它；
- 未验证/未覆盖的分句单列，不冒充通过；
- 复跑命令（一行一条，能直接粘贴）。

T08 另附：`arch check`、`milestones check`、`plan --check`、`prd_revision scan`、`claims check --strict`、
`sources check`、`sources check --prd prd/PRD-0001.md`、`ledger verify --full`、13 张图 `--stage list` 的实跑输出。

## 2 AC-91 的测试（若缺）

`tests/test_artifact_review.py` 必须覆盖：

- PRD / 里程碑 / 图纸注册时，`reviews/<id>.rev<n>.review.json` 或 `.placeholder.json` 二者之一缺失 → 拒绝（`E_PLACEHOLDER_MISSING` 或等价）；
- 评审记录的 `artifact{kind,id,rev,hash}` 与本次注册不一致 → 拒绝；
- 占位/评审记录存在且形状合法 → 放行；
- 占位只判存在与形状，不判评审质量（不要断言“结论通过”）。

用临时根，不写真实账本。

## 3 `closure check` 的用法

```text
py -3 -m codist.closure check --milestone M4 --json
```

- 它会按 M4 图纸的 `expected` 逐条执行命令并收集 evidence；**只读账本，不写事件**（确认前）。
- 先记录首次 gaps；每修一处再跑一次；目标 `ok:true` / `gaps:[]` / `event_digest_matches` 以最新一次输出为准。
- 若 gap 指向**图纸本身**（AC 未认领、REQ 未覆盖、expected 未绑 run、模块/层不在 ARCH），**停**并写 `blocked.md`：这是图纸问题，改图纸要督导升版，不能在本轮绕过。
- 若 gap 指向**测试缺失/失败**，在本轮补测试/修测试（不改判据），把理由写进 report。

## 4 codex 评审

- `dispatch/M4/A5/codex-task.md`：重点判（①8 份收据是否逐条有命令+退出码+AC 证明；②AC-91 测试是否真锁住“二者之一”；③closure gaps 是否真收敛，有没有用“跳过/删 AC”降低标准；④有没有改已注册图纸或放宽判据）。
- 命令（20+ 分钟；输出更新前不要写 DONE）：
  ```text
  Get-Content dispatch/M4/A5/codex-task.md -Raw -Encoding UTF8 |
    codex exec -m gpt-6-astra -c model_reasoning_effort="high" -s read-only -C F:\codist -o dispatch/M4/A5/codex.md -
  ```
- 到 `P0=0 / P1=0`。

## 5 交付物

| # | 交付物 | 验收 |
|---|---|---|
| 1 | `dispatch/DRW-0014/T01…T08/receipt.md` | 每份含命令/退出码/AC 证明 |
| 2 | `tests/test_artifact_review.py` | AC-91 正/反例，`unittest` 0 |
| 3 | `dispatch/M4/A5/logs/*.txt` | closure check 每轮输出 + 全量测试 |
| 4 | `dispatch/M4/A5/report.md` / `DONE.md` | `closure check` 最终 `ok:true/gaps:[]`；真实账本行数不变；未提交 |
| 5 | `dispatch/M4/A5/codex-task.md` / `codex.md`（+轮次） | P0=0/P1=0 |

## 6 明确不做

- 不改图纸/PRD/ARCH/计划；不写 `milestone.closed`（督导做）；不重收口 M1/M2/M3。
- 不删 AC、不把 manual 改成 deferred、不用 `--no-strict` 降标准。
