督导转达 codex 第 1 轮：P0=0 / P1=2 / P2=2，REVISE（`dispatch/M4/A5/codex.md`）。逐条修复后重跑 codex 到 P0=0 / P1=0；拿到第 2 轮输出文件再写 DONE.md。

P1-1 `dispatch/DRW-0014/T08/receipt.md:113`：C-14 的 hash 差异解释不成立（`E_REVISION_NOT_MONOTONIC` 在 `dispatch/M4/A6/full-suite-post-register.txt:22` 已存在）。请对两次全量跑（closure 记录那次 vs 本次）的 stdout/stderr 做归一化对比，给出实际差异行；同步修正 `report.md:102`、`build_receipts.py:234`。若确属新增测试导致，请指名新增的测试类/行，不要用“新增 69 条”笼统解释。

P1-2 `dispatch/M4/A5/rerun_evidence.py:117`：42 个日志块都缺逐条 `started_at`（都写成整轮开始 20:09:04）。请从 `summary.json` 的每条真实时间补进日志格式，重新生成日志与收据。

P2-1 `report.md:99`：同表混用两次全量数据（`a6d7f5e0…`/166.53s vs 177.9s），分行注明批次。

P2-2 `dispatch/M4/A5/logs/gates.log:28`：advisory 中文损坏（116 个 `�`）。统一 UTF-8 捕获，重生成该日志。

边界不变：不写账本（174）、不提交、不改已注册产物。修完把 codex 第 2 轮存档为 `codex-round2.md` 并更新 `codex.md`。
