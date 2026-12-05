# 独立评审（DRW-0054 rev1 第三轮 / final）：spool 消费者这条 P1 是否真关上

你是独立评审者，只读。**不要跑测试套件**，不改文件，不写账本。

## 受审对象

- 图纸候选：`dispatch/DRW-0054/draft/DRAW-0054.md`，`drawing_hash` = `7c2e2a19bb23460f5fb523ae225da51c90502e43c6c84564069c0f776abb01bc`，rev1，**未注册**。
- 上一轮你的结论：`dispatch/DRW-0054/astra-r3.md`（P1×1：spool 清理丢结果；P3：回执指向旧候选）。
- 本轮修订：`dispatch/DRW-0054/report.md` 末尾「第四轮更正」。
- 被测代码（只读）：`src/codist/channel_adapter.py`（runner 返回、`ExecResult`、spool 清理、`:439` 处的旧 `output.json` 读取）、`src/codist/review_channel.py:708` 附近的结果消费。

## 只判这一件事（其余前两轮已核，不要重开）

**答案在 spool 清理后还到不到消费者手里**，并且三条性质成立：

1. **有界**：读取有明确上限（图纸说复用既有 1 MiB），不追读、不等写者；超限**拒绝**（`output_file_too_large`）而不是截断或回退 `stdout`——请判断这个取舍是否与 `review_channel` 的既有语义冲突（会不会把"成功的答案"变成"通道失败"而改变终态分类）。
2. **顺序**：读取与终态/收据校验是否都发生在清理**之前**，清理是否无论如何都执行（包括超限路径）——别出现"读失败就不清理"的泄漏。
3. **证据**：W-05 的正例是否真的"答案只写 `{output_file}`、stdout 不含答案、spool 已删、真实 `review_channel.review_once` 仍拿到原答案"；`tests/test_channel_adapter.py` 两处旧路径断言是否已迁进 T02 写集（而不是留在只读文件里变成将来源红）。

## 还要顺带确认

- 七条 wiring 仍是 W-01…W-07（无 W-08），扫描证据仍在 T02/C-06，`error_code` 与真实路径一致；
- 8 个 AC case 名逐字未变；两份 pin 未变；行数额度未超（`supervisor_wake` 398/400、`supervisor_preview` 399/400、`worker` 457/657、`channel_adapter` 450/650、`supervisor_judge` 506/706）；
- 图里没有靠"文字补接线"掩盖：`cmd`/`error_code` 必须真的走那条边。

## 输出

P0–P3（没有写"无"）。最后一句必须 **受理** 或 **暂不受理（列阻塞项）**。
