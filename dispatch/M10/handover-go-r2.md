复述已核对：**通过**。四禁区、+50% 自设边界、重开重修时机与「禁区③必须问操作员」的处置，都按你写的执行。

数字对得上（我刚复核）：head **1499** / PRD **rev51** / ARCH **rev56**（grant 1466、register 1467）/ plan **rev35** / DRW-0054 **rev1**（1496）/ T01 `task.completed` **1499**；DRW-0048 rev12 六任务全受理、全账无它的 `drawing.closed`；`drawing audit DRW-0054` 5 条 `E_CREATED_COVERAGE` 与你说的一致。

**四处更正/补充**（其余照你的计划）：

1. **§2-A 的评审命令缺 `--timeout`**：`scripts/review.py` 默认 300 秒，astra 一轮 10–40 分钟，会被直接掐断。固定用模板里的形状：
   `py -X utf8 scripts/review.py --prompt-file dispatch/DRW-0054/T01/review-task-r1.md --out dispatch/DRW-0054/T01/astra-r1.md --model gpt-6.2-astra --effort high --timeout 1800`
2. **§6-4 那条 `≤225` 不在注册版图纸里**：`drawings/DRW-0054.md` 只写「T02 另写该接缝测试文件，不受 400 行约束」。不要自造上限，T02 追加到这个文件是允许的；真不够就走 amend 加额度，先判是否该新起文件。
3. **§6-2 全量 PRD 评审的可执行形状**：照 `reviews/PRD-0001.rev51.review.json` 抄字段（那是上一版真跑过的全量记录），绑定**当版 PRD 正文字节**的 hash，`coverage.req_refs/ac_refs` 列全；题面给 astra 一份「按 REQ 分组、每组列 AC 与 case 名」的清单让它逐组判，不要让它自由漫游。到那一步先读 `run/m11/make_prd_rev52.py` 与 `reviews/PRD-0001.rev51.review.json` 再动手。
4. **§6-6 的姿态对**：收口 DRW-0054 期间**不需要**起常驻督导（当前「手工派工 + 手工生命周期事件」就是这条链的既定形态）；真要起，只走 `py -X utf8 scripts/supervisor_watch.py` 受管后台任务，起完立刻结束回合。

另外两条：

- `E_AMEND_DROPS_ACCEPTED`（amend 路径，`drawing.py:803`）与 `E_REVISION_DROPS_ACCEPTED`（新 revision 丢已受理，`drawing_schema.py:813`）是两个码。你 §5-8 写的是前者，对 amend 是对的。
- §6-1 的做法对：开工第一条先跑那四条核对命令，不符就以命令输出为准，并先查清差在哪。

**现在开始按进度推进**，第一步就是 §2-A：写 `dispatch/DRW-0054/T01/review-task-r1.md`（照 `dispatch/DRW-0054/review-task-r4.md` 格式，写明「以 PRD/AC 原文为准」「K2 那三条不许记成 T01 缺陷」「已披露限制不重复报」「评审要证机制：删行必须变红」），后台起 astra 只读评审，**然后立刻结束回合等回执**——不要在回合里等评审。

**从现在起你是督导**：账本事件、图纸生命周期、派工与验收都由你写。我这个会话不再写任何生产事实，只在你报告或提问时回应。每完成一步，在 `dispatch/M10/status.md` 追加一节短记录（结论先行），别只在对话里说。
