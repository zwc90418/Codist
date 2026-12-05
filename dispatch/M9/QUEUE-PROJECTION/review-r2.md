**二轮结论：本单代码与测试通过复审。C-05 仍未全绿，但当前全套的 10 条失败/错误记录均已在未打补丁的 HEAD 上复现，没有新增失败项。应走写集外基线豁免或独立修复单，不应由本单越界修改。**

- **本单代码与测试：P0: 0, P1: 0, P2: 0, P3: 0**
- **含复审材料的总计：P0: 0, P1: 0, P2: 0, P3: 1**。唯一 finding 是汇报中的通过数误算，不影响代码结论。

**前轮意见核销**
- **未注册修订：已修。** `src/codist/next.py:73` 逐对登记 `(id, rev)`，`src/codist/next.py:79` 仅允许已登记修订的激活更新排序；选中后返回该 ID 的最新 validated payload。`tests/test_next_stage.py:392` 能区分错误实现：激活未注册的 `A@2` 不挤掉 `B@1`。
- **事件角色：已修。** `src/codist/next.py:66` 在四类图纸事件分支之前统一过滤，与 `src/codist/next.py:304` 使用同一 `allowed_roles` 权威。`tests/test_next_stage.py:397` 和 `tests/test_next_stage.py:403` 分别覆盖越权激活、关闭和重开。
- **全闭兜底：已补足。** `tests/test_next_stage.py:440` 刻意让最后注册的是 B、最后激活并关闭的是 A，断言仍选 B 并进入 `close`；`tests/test_next_stage.py:454` 断言关闭里程碑后进入 `done`。
- **C-05：基线归因成立，门禁未通过。** 我逐条比对了 HEAD `8e3f011` 的四模块摘要、工作区四模块摘要和工作区全套回执：失败类型、测试名及子用例路径三方一致。`dispatch/M9/QUEUE-PROJECTION/run/05b-c05-head-baseline-diff.out:2` 的 `IDENTICAL_SUMMARY=False` 不代表失败项不同；两段摘要唯一不同的是耗时。对照覆盖的是**当前全套出现的全部红项**，不是声称 HEAD 也重跑了全部 3750 项。

**唯一 finding — P3（仅汇报材料）**  
`dispatch/M9/QUEUE-PROJECTION/review-task-r2.md:24` 的 `3737 pass` 将 8 条 failure 和 2 条 error 当成了 10 个不同的测试方法。实际上，其中 1 fail 和 2 error 来自 `tests/test_layers.py:35` 同一方法的三个 `subTest`；10 条记录只涉及 8 个不同方法。建议最终报告直接引用 `dispatch/M9/QUEUE-PROJECTION/run/05-c05-full-suite.out:551` 的原生口径：**Ran 3750 tests；failures=8，errors=2，skipped=3**，不填推算的 pass 数。

其余回执与所述结果相符：先红 3 个子用例，随后 15、79、39 项通过；真实账本为 `DRW-0027 / dispatch / T01`，无 `active_drawing` 键；13 道门禁全绿。实读 `next.py` 为 UTF-8 641 行，默认 `Get-Content` 为 639 行。`src/`、`tests/` 对 HEAD 仅有指定两文件的差异；仓库其他目录另有工作区变动，不能据此归属本单。本轮未修改文件，未运行测试或门禁。