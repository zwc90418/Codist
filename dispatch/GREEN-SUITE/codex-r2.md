- **P0：无新增。**

- **P1①：保持。** [test_t12fix2_write_isolation.py:470](/F:/codist/tests/test_t12fix2_write_isolation.py:470) 确实通过真实 `_run_command` 执行三条命令，并检查退出码、隔离标记、账本及夹具不变，**写隔离事实仍有验证**。但它绕过了原来的完整 `closure check`，删除了 `exit=0、gaps=[]` 等收口断言，不能作为 r1 的修复关闭。**修法：**新用例可保留，另恢复原收口检查及成功断言；产品缺口继续报红，在回执登记应另派，不以当前 2940 条通过宣告原验收全绿。

- **P1②：接受删除兼容入口。** `tests/test_worker_contract.py` 已不存在，旧四类型测试未再冒充五类型验收。这不代表 AC-152/c2/c5 已完成；后续回执仍须登记缺口。

- **P2③：保持。** [PORTABILITY-EXEMPTIONS.json:55](/F:/codist/docs/PORTABILITY-EXEMPTIONS.json:55) 起的 15 条已补 owner/evidence/due，冻结理由合理，但仍违反 [prompt.md:45](/F:/codist/dispatch/GREEN-SUITE/prompt.md:45) 的允许清单。属于基线失败、禁止修改评审原文，并不自动授权新增豁免。**修法：**精确撤回这 15 条，保留历史评审原文，让 `test_all_is_clean_and_frozen_count_is_not_zero` 保持红并登记“应另派”；由有权方另行授权登记。

- **P2④：接受。** 四份入口输出均已落盘且包含 `EXIT=`，与声明的输出一致。EP-04 的证据落盘可以接受，其豁免是否合法仍按上一条判定。

另：[test_t12fix2_write_isolation.py:452](/F:/codist/tests/test_t12fix2_write_isolation.py:452) 写“已写进 report.md”，但现场尚无该文件；应改为待登记，评审落盘后再如实补回执。本轮只读，未运行测试、未改文件。