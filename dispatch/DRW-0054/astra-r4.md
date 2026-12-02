**P0：无。**

**P1：T02/W-05 关上了正常答案随 spool 删除而丢失的问题，但超限分支会把原本成功的评审改判为通道失败。** 反例：`custom-cli` 正常退出，`output.json` 为 1 MiB + 1 字节，另有合法的 `lens-answer.json`。现行 `review_once` 会把后者追加为独立候选，拒绝超限的第一项后，仍可返回第二项；这不是回退 `stdout`。候选却要求适配器返回失败的 `ExecResult`，于是 `review_once` 在读取任何候选之前就跳到下一通道；若无下一通道，整次评审失败。见 `dispatch/DRW-0054/draft/DRAW-0054.md:19`、`src/codist/review_channel.py:646`、`src/codist/review_channel.py:707`、`src/codist/review_channel.py:723`。

**最小修订：** 将 `output_file_too_large` 记为该**输出候选**的拒绝原因，不改写成功进程的执行终态；不交付截断字节、不回退 `stdout`，但保留独立的 `lens-answer.json` 候选。给 W-05 补一组对照：同样超限、spool 均已删，有合法备用文件时返回其原答案，无备用文件时拒绝。

**P2：无。** 图纸已明确单次最多读 1 MiB + 1 字节、不追读、不等写者；文件读取及 Codex 终态、请求绑定和收据校验均先于清理，成功、失败及超限路径均须清理并保留日志。W-05 正例已绑定到 T02/C-01 的具体命令：只写 `{output_file}`，stdout 无答案、不写备用文件，适配器返回后先断言 spool 已删，再由真实 `review_once` 比对原答案。`tests/test_channel_adapter.py:157`、`tests/test_channel_adapter.py:350` 两处旧断言已纳入 T02 写集和 C-08。这是**施工合同已覆盖**，不是测试已通过。

**P3：无。** 第四轮回执已绑定题给哈希，候选机器块与 JSON 镜像一致。仍只有 W-01…W-07；W-05 的反例命令指向适配器拒绝仓内 spool 父路径的 `E_FIELD_OUT_OF_RANGE`，扫描拒绝 `BLOCK_WORKER_DENYLIST` 单列在 T02/C-06，没有用预检码替代。八个 AC 用例命令逐字一致；PRD rev51、ARCH rev56 两份 pin 未变。五处行数按题给顺序复核为 398/400、399/400、457/657、450/650、506/706。全程只读，未跑测试、未写账本。

暂不受理（阻塞项：T02/W-05 将单个输出候选超限提升为整次执行失败，跳过原可成功交付的备用答案）