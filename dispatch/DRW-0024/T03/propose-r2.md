**`propose(repair)` — `DRW-0024/T03` 停在 `AC-184/c1` 的历史字节校验接缝，未开工。**

- 前置通过：`codist.next --json` 指向 T03，T01/T02 已验收。两种方式复核：49 份 `@2` 报告中，47 份在 seq 381 截点内，另 2 份属于 `pre_gate`；47 份中实有 9 份 ARCH 缺透镜，不应筛回 8 份。
- **接线冲突**：`dispatch/DRW-0024/T03/ruling-1.md:38` 要求注册门共用 `arch_rubric.history()`，但 `src/codist/review_record_gate.py:158` 读取后只把解析对象交给下游；内容相同、字节不同的报告无法据此区分。该文件也不在图纸写集内。
- **回执冲突**：派工禁止写 `dispatch/**`，同时要求在那里落自评审和 `report.md`。本回执只在此提交，原文件未覆盖。
- **请督导裁定**：将 `src/codist/review_record_gate.py` 加入写集，允许从同一次读取传入可信路径和原字节摘要；并明确放行 T03 的评审产物与回执路径。
- 基线 `arch check` 和 `src_slack.py` 均退出 `0`，余量分别为 `0`（`review_rubric.py`）和 `+6`（`review_checks.py`）。C-01…C-06、自评审、清单生成和代码搬迁均未执行。

STATUS: propose