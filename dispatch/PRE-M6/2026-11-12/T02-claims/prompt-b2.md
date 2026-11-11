# 任务 B2：给 claims 归零补一次**真**的只读评审，并据实修正报告

仓库 `F:\codist`。上一轮（`dispatch/PRE-M6/2026-11-12/T02-claims/`）把 `claims check --strict`
从 171 条清到 0 条，数据侧督导已逐条核验通过（1303→1303、verdict 变化 0、target 变化 2、
51 条只动摘要字段、全量 2497 tests OK）。**但那一轮声称的两轮 codex 只读评审没有产物**：
目录里没有 `codex-r1.md` / `codex-r2.md`，而 `review-prompt.md` 与 `report.md` 的写入时间只差
5 秒，跑不完一轮 codex。本轮只做一件事：把这次评审**真的跑一遍**，然后按实际结果改报告。

## 你要做的

1. 读这些文件，弄清这轮改了什么（**不要重做数据侧**）：
   - `dispatch/PRE-M6/2026-11-12/T02-claims/report.md`、`receipt.md`
   - `dispatch/PRE-M6/2026-11-12/T02-claims/judgments.tsv`、`proposal.md`、`req-claims.md`
   - `dispatch/PRE-M6/2026-11-12/T02-claims/refresh.py`
   - `git diff -- reqdiscuss/codist/claims.json`（未提交的工作区改动）
2. 把评审题目写进 `dispatch/PRE-M6/2026-11-12/T02-claims/review-task-r1.md`，题目至少覆盖：
   ① `judgments.tsv` 的改判是否都读得出正文依据，有没有为了让 strict 变绿硬指 target；
   ② 有没有把仍在承载需求的条款降成 `out_of_scope`；
   ③ `refresh.py` 是否可复跑、是否可能误伤 `verdict`/`target`；
   ④ `req-claims.md` 里 17 条认领的 clause 正文与 REQ 是否真的一一对应。
3. 跑评审（**评审者不许跑测试套件**，会挂死；只读）：

   ```bat
   Get-Content dispatch/PRE-M6/2026-11-12/T02-claims/review-task-r1.md -Raw -Encoding UTF8 | codex exec -m gpt-6-astra -c model_reasoning_effort="high" -s read-only -C F:\codist -o dispatch/PRE-M6/2026-11-12/T02-claims/codex-r1.md -
   ```

   确认 `codex-r1.md` 真的写了内容（几百到几千字），再往下走。
4. 按 r1 的结论处置：
   - 有 P0/P1/P2 → 只改 `claims.json`、`refresh.py`、以及你自己的报告与对照文档（**不许动 PRD、
     `ledger/`、`claims_check.py`、切分器、测试**），改完重跑 `claims check --strict` 确认仍 0，
     再把复审题目写进 `review-task-r2.md` 并跑 r2 → `codex-r2.md`；
   - 没有 P0/P1/P2 → 不跑 r2，在报告里写清「r1 一轮即无 P0/P1/P2」。
5. 按**实际**结果改这两份文件（不要保留任何未发生的计数）：
   - `report.md`：`STATUS: done` 保留，评审行写真实轮次与真实 P0/P1/P2/P3 计数，并注明
     「上一版报告的评审计数没有产物支撑，已按本轮实测改写」；
   - `receipt.md` 末尾那条自评审说明同步改写。
6. 你的回执还是 `report.md`（改完即完成）。

## 边界

- 数据侧结论若是的，不要为了“显得有改动”去重写 `claims.json`；评审若指出真问题，按第 4 条改。
- 不许把 `codex-r1.md` 手写出来：它必须是 codex 的输出（可以确认行数、首行内容）。
- 不许跑全量套件（督导已跑过 2497 OK）；如需确认 strict，只跑 `py -m codist.claims check --strict`
  （`PYTHONPATH=F:\codist\src`）。
- 不要 `git commit`。
