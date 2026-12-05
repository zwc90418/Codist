已完成 **M9-PRD42**（`prd/PRD-0001.md` rev41 → rev42），收口 `astra-r3-rev41.md` 剩余的 1 条 P1；未执行 Git 写操作、未跑全量测试套件、未触碰其它目录。

### 改动落点（[PRD-0001.md](file:///F:/codist/prd/PRD-0001.md)）
1. **版本记录**（[PRD-0001.md](file:///F:/codist/prd/PRD-0001.md#L3)）：首行按要求追加 `rev42` 记录。
2. **版本号**（[PRD-0001.md](file:///F:/codist/prd/PRD-0001.md#L105)）：`"revision"` `41 → 42`。
3. **`REQ-179`**（[PRD-0001.md](file:///F:/codist/prd/PRD-0001.md#L2206-L2207)）：明确未收敛轮以 `dispatch_id` 为轮键、`dispatch.requested/dispatch.started` 记键并在启动时映射 `run_id`，同键 `review.received(review_id)` 与终态信封(`run_id`)计 1 次、异键 +1，并保留全部既有判据（字数 **300** ≤ 300）。
4. **`AC-205` c5**（[PRD-0001.md](file:///F:/codist/prd/PRD-0001.md#L5868-L5897)）：更新 c5 判据（同 `dispatch_id` 双证据计 1、另一 `dispatch_id` 计 2 熔断、中间介入重置）并将 `cmd` 指向 `tests.test_supervisor_converge.Ladder.test_round_key_dedup_and_reset`。

### 验收结果

| 命令 | 退出码 | 结果摘要 | 证据 |
|---|---:|---|---|
| `py -X utf8 dispatch/M9/verify_prd.py prd/PRD-0001.rev39.json` | `0` | `rev=42 reqs=181 acs=207 max_stmt=300`；`criterion/cases bijective: True []`；changed 仍为 M9 10 REQ + 10 AC；`top-level fields otherwise same` | [01-verify-prd.out](file:///F:/codist/dispatch/M9/PRD42/run/01-verify-prd.out) |
| `py -X utf8 -m codist.prd check prd/PRD-0001.md` | `2` | M9 条款 `0` block（46 条预期 `E_AC_UNREACHABLE` warn）；其余为预期的 `E_REVISION_NOT_MONOTONIC`/`E_CONFIRMATION_STALE`/`E_PRD_BASELINE_PIN` 及连带 109 条存量债 | [02-prd-check.out](file:///F:/codist/dispatch/M9/PRD42/run/02-prd-check.out) |
| `py -X utf8 -m codist.sources check --prd prd/PRD-0001.md` | `0` | `codist：全部章节都有判定` | [03-sources-check.out](file:///F:/codist/dispatch/M9/PRD42/run/03-sources-check.out) |

### 产物
- [report.md](file:///F:/codist/dispatch/M9/PRD42/report.md)
- [receipt.md](file:///F:/codist/dispatch/M9/PRD42/receipt.md)
- [gates.log](file:///F:/codist/dispatch/M9/PRD42/gates.log)
