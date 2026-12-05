# M9-PRD42：按 astra r3 收口最后一条 P1（rev41 → rev42）

只改 `prd/PRD-0001.md`（`revision` 41 → 42 + `REQ-179` 一句话 + `AC-205` c5 的判据/命令）。不 Git、不跑全量套件、不碰别的目录。

## 事实

`astra-r3-rev41.md` 只剩 1 条 P1：
> `review.received` 带 `review_id`/`dispatch_id`，终态信封按 `run_id` 标识；REQ-179 与 AC-205 c5 直接称二者为"同一修轮"，
> 没有给出可据以关联或区分两轮的去重键。

代码事实（我已核）：`src/codist/worker.py:195` 的 `run_id = uuid4().hex` 是**每次 worker 运行新生成**的，
与 `dispatch_id` 不同值；信封路径是 `run/inbox/<run_id>.done.json`。

## 改法（照做）

1. `REQ-179` 的 statement 里，把"计数单位是未收敛轮……"那句补成（保持 ≤300 字，超了就删修饰词、不许删判据）：
   > 计数单位是**未收敛轮**，轮的键是 `dispatch_id`：`dispatch.requested/dispatch.started` 记 `dispatch_id`
   > 并在启动时把本次 `run_id` 映射进同一派发记录；同一 `dispatch_id` 下的 `review.received`（含 `review_id`）
   > 与终态信封（`run_id`）视为**同一轮**，只计 1 次；不同 `dispatch_id` 才 +1；介入后从 0 起算。
2. `AC-205` 的 c5 criterion 改成：「c5 同一 `dispatch_id` 下同时出现 `review.received`（P1）与 `max_rounds_reached` 信封，
   计数为 **1**；另一 `dispatch_id` 的失败轮使计数为 **2** 并触发熔断；两轮之间若发生介入，计数重置」。
   c5 的 `cmd` 指向 `tests.test_supervisor_converge.Ladder.test_round_key_dedup_and_reset`（M9 施工落地）。
3. 版本记录区最前加：
   `> 版本记录：**rev42**（2026-11-25）按 astra r3（P0=0/P1=1/P2=1，dispatch/M9/REVIEW-PRD39/astra-r3-rev41.md）补 REQ-179 的修轮去重键（dispatch_id ↔ run_id 映射）与 AC-205 c5 判据；其余条款与 M1–M8 一字未动。`

## 验收

```powershell
cd F:\codist; $env:PYTHONPATH="F:\codist\src"; $env:PYTHONIOENCODING="utf-8"
py -X utf8 dispatch/M9/verify_prd.py prd/PRD-0001.rev39.json
```

期望：`rev=42 reqs=181 acs=207 max_stmt<=300`、`criterion/cases bijective: True`、changed 仍是那 10+10、
顶层字段除 `revision`/`confirmation` 外同。

产物：`dispatch/M9/PRD42/{receipt.md, report.md, gates.log}`。
