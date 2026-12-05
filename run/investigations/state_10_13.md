
## 10.13 2026-11-28 01:25 DRW-0028/T02 第 1 轮：worker 干完了，督导自己把它判死

- `D-50cd49403ce4`（2310 s，agy `gemini-4-neon-high`）：三轮自审把 8 条 P1/P2 修掉、`C-01`–`C-04`
  与 `codist.arch check`、`tests.test_supervisor_preview` 45/45 全绿、写集零越界；第 3 轮 delta 仍开 1 条 P1
  （`supervisor_preview.py:291-296`：以冒号结尾的禁改清单声明若冒号后只有注释或空行、下一行才是方括号列表，
  逐项完整性核对被整段跳过）+ 2 条 P2，worker 依 `self_review.limit=3` 写 `terminal.json(max_rounds_reached)`
  收尾，`report.md` 完整落盘（7713 字节）。
- 终局却写成 `failed` / `BLOCK_WORKER_DENYLIST`、`report_path: null`：禁改快照
  （`run/workers/b7705dff…/denylist-before.json` → `denylist.json`）里唯一一条变更是
  `dispatch/M9/DRAW-0037/dry-run.md` —— **我在它跑的 38 分钟里为新图准备的候选稿**，不是 worker 写的。
- 两条工具缺陷（收口轮一起修）：
  1. 禁改快照按「派发前/后受保护路径的哈希」归因，分不清**督导自己**写的文件；督导任何一次落在 glob 内的写
     都会把在途派工判死，而 `dispatch/*/dry-run.md` 正好在受保护 glob 里。
  2. 判死后终局被改写成 `failed`、`report_path: null`，worker 真实的 `max_rounds_reached` 与报告一起被丢掉，
     验收再也看不到 —— 归因失败不该吞掉 worker 的交付物。
- 立即规避（本轮已做）：候选稿暂存区挪到 `run/investigations/staging/`（`drw37_build.py` 同步改路径），
  **施工轮内不往 `dispatch/**` 写任何东西**。
- 处置：T02 按「只修 `F-01` 一条 P1」重派第 2 轮（同任务上限 2 轮），`F-02`/`F-11` 两条 P2 交督导落账。
