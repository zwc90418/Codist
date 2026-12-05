STATUS: done

# M9-PRD42 施工报告（PRD rev41 → rev42）

## 1. 结论摘要

已按 `dispatch/M9/PRD42/prompt.md` 与 `dispatch/M9/REVIEW-PRD39/astra-r3-rev41.md`（仅余 1 条 P1）完成 `prd/PRD-0001.md` 修订并升版至 **rev42**：

- `revision`：`41 → 42`，版本记录区首行已按原文追加 rev42 记录。
- `verify_prd.py prd/PRD-0001.rev39.json` 退出 **`0`**：`rev=42 reqs=181 acs=207 max_stmt=300`、`criterion/cases bijective: True []`、changed 仍是 M9 的 `REQ-172…REQ-181`（10 条）与 `AC-198…AC-207`（10 条）、顶层字段除 `revision`（及未重签前的 `confirmation` 口径）外与 rev39 逐项相同。
- `codist.prd check prd/PRD-0001.md` 中 M9 条款（`/requirements/171..180`、`/acceptance/197..206`）**`0` block**（仅 46 条预期 `E_AC_UNREACHABLE` warn）；`codist.sources check --prd prd/PRD-0001.md` 退出 **`0`**。

## 2. 修改落点（`prd/PRD-0001.md`）

| # | 位置 | 改动内容 |
|---|---|---|
| 1 | L3（版本记录区首行） | 追加 `rev42` 版本记录（指向 `dispatch/M9/REVIEW-PRD39/astra-r3-rev41.md`，注明仅补 REQ-179 修轮去重键与 AC-205 c5 判据，其余条款与 M1–M8 一字未动）。 |
| 2 | L105（`revision`） | `41` → `42`。 |
| 3 | L2207（`REQ-179`） | 明确未收敛轮计数以 `dispatch_id` 为轮键，`dispatch.requested/dispatch.started` 记键并在启动时映射本次 `run_id`，同一 `dispatch_id` 下的 `review.received(review_id)` 与终态信封(`run_id`)计 1 次、异键 +1；保留累计达 K（默认 2，REQ-39）停禁原样重派、CLI 各处置项、仅 `accepted` 或介入（`repair`/改图/换组）归 0（中间收敛不归）及再达 K/`BLOCK_AMEND_BUDGET` 转 `task.blocked` 全部判据；字数 **300**（≤300）。 |
| 4 | L5869 / L5895（`AC-205` c5） | criterion c5 改为「同一 dispatch_id 下同时出现 review.received（P1）与 max_rounds_reached 信封，计数为 1；另一 dispatch_id 的失败轮使计数为 2 并触发熔断；两轮之间若发生介入，计数重置」；c5 `cmd` 改为 `{python} -m unittest tests.test_supervisor_converge.Ladder.test_round_key_dedup_and_reset`。 |

## 3. 验收实测结果

| 命令 | 退出码 | 结果摘要 | 原始输出 |
|---|---:|---|---|
| `py -X utf8 dispatch/M9/verify_prd.py prd/PRD-0001.rev39.json` | **0** | `rev=42 reqs=181 acs=207 max_stmt=300`；`criterion/cases bijective: True []`；changed 为 M9 10 REQ + 10 AC；`top-level fields otherwise same`。 | `run/01-verify-prd.out` |
| `py -X utf8 -m codist.prd check prd/PRD-0001.md` | **2** | `block=112`（`E_REVISION_NOT_MONOTONIC×1`、`E_CONFIRMATION_STALE×1`、`E_PRD_BASELINE_PIN×1` 及连带存量 `E_AC_UNVERIFIABLE×109`）；`warn=51`；**M9 条款 0 block**（仅 46 条 `E_AC_UNREACHABLE` warn）。 | `run/02-prd-check.out` |
| `py -X utf8 -m codist.sources check --prd prd/PRD-0001.md` | **0** | `codist：全部章节都有判定`。 | `run/03-sources-check.out` |

## 4. 禁区核对

- 唯一受管修改：`prd/PRD-0001.md`；本轮产物：`dispatch/M9/PRD42/{receipt.md, report.md, gates.log, run/*}`。
- 未碰其它目录、未跑全量测试套件、未执行任何 Git 写操作。
- 详细哈希与命令流水见 `dispatch/M9/PRD42/receipt.md` 与 `dispatch/M9/PRD42/gates.log`。
