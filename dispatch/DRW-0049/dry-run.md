drawing_hash: 77a00ec0e09e95d1fe877c4574dc73e7a0f9c7f20f1b6ff0abddd3b4885088c1
at: 2026-11-30T14:24:00+08:00
# DRW-0049 rev1 开图前干跑记录（督导，2026-11-30T14:2x+08:00）

## 结论

候选可登记。`codist.drawing check --stage list` 在本记录写作前只剩 `E_PLACEHOLDER_MISSING` 一条（占位由注册流水线在 `--stage full` 前写入），其余全绿。

## 对象

| 项 | 值 |
|---|---|
| 图 | `DRW-0049` rev1，milestone `M10A`，schema `codist/drawing@7` |
| 范围 | `REQ-184` ↔ `AC-210`（唯一一组） |
| 任务 | T01 引擎（`arch_headroom` + 事件载体） → T02 配置面（`agents.json` 的 `arch` 段 + 打印面） → T03 七个 case |
| 候选正本 | `dispatch/DRW-0049/draft/DRAW-0049.md`（917 行） |
| 候选 JSON | `drawings/DRW-0049.rev1.json`（888 行，与正本机器块逐字相等） |
| `drawing_hash` | `77a00ec0e09e95d1fe877c4574dc73e7a0f9c7f20f1b6ff0abddd3b4885088c1` |
| PRD pin | rev51 `7f839cd52383df2d494fbef45d2a08d3a981fe85ae3e88cd2d7dd4ae0d3feca7` |
| ARCH pin | **rev54** `0593bc1cf3de009c1dbbd08c3a609db92f769c21953d74b2a081aa7b3e001ffb`（本班 seq 1396 登记） |

## 已过的门

- `drawing check --stage list`（两轮）：第一轮 5 条阻断，第二轮只剩占位。
- 七个 AC-210 case 名逐字对齐 PRD rev51（`expect` / `run.cmd` / `created` 三处），7/7。
- `authority_of` 跨任务互异且每条都被 wiring 的 `to` 消费；`entrypoint:EP-01/EP-02` 都有真实 `invoke`。
- `traces` 三个任务都指向 `REQ-184` + `AC-210`。
- 写集不含 `ledger/**`、`arch/**`、`prd/**`、`reviews/**`、`.codist/agents.json`（`forbidden` 明确列出）。

## 本轮督导裁决（随图生效）

1. **`ratchet.allocated` 是额度载体**：`grant.recorded` 的 `ratchet_headroom@1` scope 被 `GRANT_SCOPE_FIELDS` 限死为 `{kind, milestone?}`，装不下逐文件额度；`arch_ratchet.allocation_valid` 早就在等 `{grant_seq, file, from, to}`。本图交付该事件（闭集 + 深验 + 棘轮消费）。
2. **额度逐笔批、落地后批**：`ledger_core`（979 → 994，+15）、`ledger_shapes`（540 → 552，+12）、`agents_config`（400 → 405，+5）。这三个文件在 R1 基线内，T01 落地后由我按 `ratchet_headroom@1` 逐文件记 `ratchet.allocated`（`from` 取落地前的实测），再跑 `arch check`。**不许预发授权号**，worker 也不得自批。
3. **测试文件不进 `architecture.modules`**：只进 `created`（`tests` 不是 ARCH 模块）。T03 的权威落在 `arch_ratchet#allocation_valid`，钉的是"复用既有判据"这条契约。
4. **评审由督导起**：worker 在 codex 里套 `scripts/review.py` 必失败（app-server `os error 5`），本图两轮都实测过。

## 已知项

- `reviews/DRW-0049.rev1.placeholder.json` 是本记录之后、注册之前由流水线写入的占位；独立评审随后补，不拿占位当放行。
- `agents_config.py` 现为 400 行整，任何增长都越基线，故 +5 行必须走裁决 2 的分配，不得先斩后奏。
