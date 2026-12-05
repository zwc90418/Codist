# B5b 派工：DRW-0013 T07 集成收据（M3 评审记录与端到端证据）

你在 `F:\codist`（Windows，Python 3.12，`$env:PYTHONPATH='F:\codist\src'`）。你是被派工的施工会话：
**不写 Git、不写账本、不改 `drawings/**`、`prd/**`、`reqdiscuss/**`、`arch/**`**。
只写 `dispatch/DRW-0013/T07/**`、`dispatch/M3/B5b/**`；若发现实现缺陷，只在报告里写 blocked，不擅自改实现。

## 起点

- 图纸：`drawings/DRW-0013.md`（已注册，rev1，`codist/drawing@6`）；读它的 **T07** 任务：
  steps（14 步）、deliverables（`dispatch/DRW-0013/T07/receipt.md`、`codex-review.md`）、
  expected（machine + X-07 人工核对）、done_when。
- 已有：`dispatch/M3/B1c-fix/report.md`（十轮 codex 到 P0/P1/P2=0）、
  `dispatch/M3/B1c/codex-fix-10.md`、`reviews/PRD-0001.rev17.review.json`、
  `src/codist/evaluate.py`、八个 AC 测试、`dispatch/DRW-0013/dry-run.md`。
- 八个 AC：AC-82/85/87/97/98/99/100/108；T07 的 6 个入口 EP-01…EP-06。

## 要做的事

1. **按 T07 的 steps 逐条实跑**（严格按图纸命令，`--root F:\codist`；不要用 `--no-strict` 代替正式验收），
   记录每条命令、exit code、关键输出摘要（≤3 行）。
2. 写 `dispatch/DRW-0013/T07/receipt.md`：
   - 头部：图纸 id/rev/hash（`1c0887e6…`）、PRD/ARCH pin、日期、执行者；
   - 逐条 `T07/C-xx` 的 cmd / expect / actual / 证据；
   - 8 条 AC 到测试/入口的对照表（含正例与至少一个反例的退出码）；
   - `evaluate --root F:\codist --record reviews/PRD-0001.rev17.review.json --json` 的 machine 通过率与
     `review.pending[]` 为空；
   - 全量测试数、strict check、audit 的 exit code；
   - 明确“REQ-78–81 的机器化 review.jsonl 留 M4”的边界。
3. 写 `dispatch/DRW-0013/T07/codex-review.md`：指向 `dispatch/M3/B1c/codex-fix-10.md`（P0=0/P1=0/P2=0），
   摘录评审范围与结论；再对**收据本身**跑一次只读 codex 复核（任务写在
   `dispatch/M3/B5b/codex-task.md`），要求核对“命令是否真跑、退出码是否与记录一致、AC 对照是否自洽”，
   输出 `dispatch/M3/B5b/codex.md`；若有 P0/P1，修收据后重跑直到 P0=0/P1=0。
4. 写 `dispatch/M3/B5b/report.md` 与 `DONE.md`（一行 `P0=0 P1=0 P2=n`）。

## 验收底线（任何一条不满足就写 blocked，不要凑）

- `py -m codist.drawing check --stage full drawings/DRW-0013.md --root F:\codist` → 0；
- `py -m codist.drawing audit DRW-0013 --root F:\codist` → 0 findings；
- 八条 AC 测试 + `tests.test_review_record` + `tests.test_review_gate_roots` → exit 0；
- 全量 `py -m unittest discover -s tests` → 全过（当前基线 1797 tests）；
- `py -m codist.evaluate --root F:\codist --record reviews/PRD-0001.rev17.review.json --json` → 0，
  machine 全 pass、pending 空。
