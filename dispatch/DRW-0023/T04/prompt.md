# T04：worker_notifier（REQ-163 / AC-189）

你是施工 worker。按 `drawings/DRW-0023.md`（**rev4**）的 **T04** 施工，交付 `AC-189` 全部 case 通过。

## 硬规矩

1. **只申请不自裁**：图纸说不清就 `propose(...)` + 理由并停下，别自己改判据。
2. **不许改**：`prd/**`、`arch/ARCH-0001*.md`、`drawings/DRW-*.md`、`ledger/**`、`reviews/**`、
   `docs/prd-contract-baseline.json`、`review_debt.py`、`arch_ratchet.py`、`closure_model.py`、`portability.py`。
3. **不许写 Git**：`git add`/`git commit`/`git checkout` 一律不做。**这一轮开始由督导统一管 Git**
   （T02/T03 自己提交过，把历史搅乱了；从 T04 起严禁，改了就是回执验收不通过）。
4. **越界即报**：要改图纸没列的既有文件，先 `propose(repair)` 点名，不要顺手改。
5. **先红后绿**：C-01 必须真失败，之后逐条 case 变绿。

## 要读

- `drawings/DRW-0023.md` 机器块里的 `"T04"`。
- `prd/PRD-0001.md` 的 `REQ-163` 与 `AC-189`（c1 七种终态原子信封 + 已配置回调恰好一次；c2 未配置回调执行 0 次且不阻塞。
- 既有 `src/codist/worker_receipt.py`（收据形状）与 `src/codist/worker_runtime.py`（运行时）。

## 交付

`src/codist/worker_notifier.py`（io 层）：

- 七种终态 `ready_to_accept / max_rounds_reached / argue_pending / propose_pending / channel_deferred / failed / timed_out`
  **都**原子写 `run/inbox/<run_id>.done.json`，信封含：终态分类、耗时、收据路径、报告路径、建议督导动作；
- 经窄接口 `SupervisorNotifier` 交付**同一个信封**：已配置回调则**恰好执行一次**并收下同一信封；
  未配置则**执行 0 次**、信箱仍有完整通知、**不阻塞**收尾；
- M8 只交付通知接缝：**不自动唤醒督导 tick、不触发下一棒派工**（那是 M9 的 `REQ-169`）。

`tests/test_worker_notifier.py` 的 `WorkerNotifier` 覆盖 c1/c2，用假的回调与临时 inbox 目录。

## 证据

```
py -m unittest tests.test_worker_notifier.WorkerNotifier
py -m codist.arch check arch/ARCH-0001.md     # 只应多一条 W_ARCH_PLANNED_MATERIALIZED（共 5 条）
```

## 自评审

`py scripts/review.py --prompt-file <review 任务书> --out dispatch/DRW-0023/T04/review-rN.json --model gpt-6.2-astra --effort high --timeout 900 --retries 2`
P0/P1/P2 修完再复审，`pass` 后才写回执。

## 回执 `dispatch/DRW-0023/T04/report.md`

结论（done/blocked + propose 种类与理由）、改了哪些文件（逐个列，含图纸没列的）、每条 case 的命令+退出码+关键输出、
自评审轮次与最终结论、§5 已知风险在本任务的处理。
