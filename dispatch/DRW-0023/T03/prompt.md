# T03：worker_status（REQ-162 / AC-188）

你是施工 worker。按 `drawings/DRW-0023.md`（**rev4**）的 **T03** 施工，交付 `AC-188` 全部 case 通过。

## 硬规矩

1. **只申请不自裁**：图纸说不清就 `propose(...)` + 理由并停下，别自己改判据。
2. **不许改**：`prd/**`、`arch/ARCH-0001*.md`、`drawings/DRW-*.md`、`ledger/**`、`reviews/**`、
   `docs/prd-contract-baseline.json`、`review_debt.py`、`arch_ratchet.py`、`closure_model.py`、`portability.py`。
3. **越界即报**：要改图纸没列的既有文件，先 `propose(repair)` 点名，不要顺手改（T01 因此被退过一次）。
4. **先红后绿**：C-01 必须真的失败，之后逐条 case 变绿。

## 要读

- `drawings/DRW-0023.md` 机器块里的 `"T03"`（steps/expected/deliverables/declarations）。
- `prd/PRD-0001.md` 的 `REQ-162` 与 `AC-188`（c1 原子 status + 11 字段、c2 watch 只读增长尾部）。

## 交付

`src/codist/worker_status.py`（io 层）：
- 执行期把通道输出流**实时追加**落盘；
- 按阶段切换与流增量**原子**更新极小 `status.json`，字段恰好是
  `run_id/task_id/worker_type/channel/model/phase/self_review_round/started_at/updated_at/stream_bytes/last_activity`；
- `worker watch` 只靠 `mtime/size` 感知变化并**增量读文件尾部**，未变化不读流，禁止反复整文件解析大 JSON；
- 启动、执行、自审、收尾四个阶段都可见；不引入守护进程、不额外消耗 Token。

`tests/test_worker_status.py` 的 `WorkerStatus` 覆盖 c1/c2，用假通道，不用真实模型。

## 证据

```
py -m unittest tests.test_worker_status.WorkerStatus
py -m codist.arch check arch/ARCH-0001.md     # 只应多一条 W_ARCH_PLANNED_MATERIALIZED
```

## 自评审

`py scripts/review.py --prompt-file <review 任务书> --out dispatch/DRW-0023/T03/review-rN.json --model gpt-6.2-astra --effort high --timeout 900 --retries 2`
P0/P1/P2 修完再复审，`pass` 后才写回执。

## 回执 `dispatch/DRW-0023/T03/report.md`

结论（done/blocked + propose 种类与理由）、改了哪些文件（逐个列，含图纸没列的）、每条 case 的命令+退出码+关键输出、
自评审轮次与最终结论、§5 已知风险在本任务的处理。
