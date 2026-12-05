# 续跑：DRW-0056 / T01（解除 arch check 阻塞后收口）

你上一轮已把 T01 的实现与测试做完，只在 `arch check` 上停手（`dispatch/DRW-0056/T01/blocked.md`）。

**阻塞已由督导解除**：ARCH rev68 已注册（`arch.registered` seq 1629，`arch_hash f655287e…`），
`review_transport` 已按 `existing` 入 ARCH（`io`），其余 9 个模块按未落盘记 `planned`。
现在 `py -X utf8 -m codist.arch check arch/ARCH-0001.md --root .` 应为 **0**。

## 现在只做四件事

1. 复跑 `arch check`（应为 0）与 `headroom`（写集内无负剩余），贴退出码与输出。
2. 复跑 C-01…C-04 与三组回归（`tests.test_review_channel tests.test_review_run_path`、`tests.test_review_bridge`、外加 `tests.test_m10_dispatch_wiring tests.test_review_debt_dispute_atomic`），贴退出码。
3. 自评审：写 `dispatch/DRW-0056/T01/review-task-r1.md`（只读、不跑套件），然后
   `py -X utf8 scripts/review.py --prompt-file dispatch/DRW-0056/T01/review-task-r1.md --out dispatch/DRW-0056/T01/astra-r1.md --model gpt-6.2-astra --effort high --timeout 2400`
4. `verdict: pass` 后写 `dispatch/DRW-0056/T01/report.md`（首行 `STATUS: done`），内容：①结论 ②改动与行数（review_channel 1402→? 、review_transport ?）③C-01…C-04 与回归退出码 ④arch check/headroom 输出 ⑤剩余风险。
   若评审 `fail`：按 P0/P1 修完再复审；仍不过则写 `blocked.md`（首行 `STATUS: blocked`）并说明。

## 约束不变

- 只动写集：`src/codist/review_transport.py`、`src/codist/review_channel.py`、`tests/test_doc_review_run.py`、`dispatch/DRW-0056/T01/**`。
- `review.py` 一字不改；不写账本/图纸/ARCH；不 git commit。
