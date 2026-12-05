toolfix-b9 r4 已完成。图纸注册、repair/scope/align 升版、repair apply 和里程碑确认均已迁入注册事务。生产源码扫描确认两类事件的裸 `append` 为 0。

G1–G11 全绿。G5 先生成正式收据，再成功注册并激活 rev2，归档与正本逐字节一致，重放保留原事件。B20 的有效裁决无法替代收据，缺收据仍返回 `E_REVIEW_RECORD_STALE /input/doc_receipt`。八项隔离变异均为 `expected_red=True`。

C-1 至 C-4 分别通过 65、206、110、50 项。督导八套与 HEAD 的 26 个失败、2 个错误完全同名，无新增。ARCH 检查退出 0，保留既有告警。图纸检查、`git diff --check` 和行数预算均通过，禁写集状态为空，未提交。

[验收报告](/F:/codist/dispatch/M10/toolfix-b9/report-r4.md) · [验收日志摘要](/F:/codist/run/toolfix-b9-r4/sha256.txt)