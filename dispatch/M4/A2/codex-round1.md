本轮不通过。以下反例由代码路径确认；运行复现未验证，沙箱中的 `py -3` 报未找到 Python。

**P0**

1. **图纸升版可沿用旧 pin 绕过当前 major。** [drawing_arch_pin.py:126](/F:/codist/src/codist/drawing_arch_pin.py:126)、[drawing_arch_pin.py:505](/F:/codist/src/codist/drawing_arch_pin.py:505)。已有图在 ARCH rev5 注册后升版，仍钉 rev4：生效点检查找不到新图版本，会退回旧版本的注册时间而免报 stale；hold 又查询 pin 对 `(19,4)`，其 bootstrap 可放行，忽略当前 `(19,5)` 的 major。

2. **派工入口缺少影响面上下文，minor 会漏挡。** [dispatch.py:369](/F:/codist/src/codist/dispatch.py:369)。只把完整匹配 `DRW-xxxx` 的 target 当图纸；实际支持的 `T03` 或 `DRW-0009/T01` 得到 `drawing_id=None`，且没有传 modules。即使该任务所属图纸或模块受影响，minor 分支仍返回空 findings。

3. **最新影响面记录非法时，会重新启用旧的宽松记录。** [arch_impact.py:153](/F:/codist/src/codist/arch_impact.py:153)。同一对保留 revision=1、level=none，再把 revision=2 的 major 记录中 `revision` 改成字符串 `"2"`：后者被选择器直接跳过，前者生效，没有退化为 major。JSON 损坏或 schema 被改也被加载器静默跳过。

4. **缺少内容证据时，伪造 diff 仍能通过影响面门。** [arch_impact.py:484](/F:/codist/src/codist/arch_impact.py:484)。找不到前版或任一侧正文时直接返回 `[]`；因此将 diff/affected 改成空集并重算 `diff_sha256`，在历史快照缺失时仍可令 level=none 生效。`verified_content=true` 也不改变此行为；“只能加宽”此时只对记录自己提供的候选集成立。

5. **`@3` 事件缺 snapshot 会被错误认作历史事件。** [arch_snapshot.py:138](/F:/codist/src/codist/arch_snapshot.py:138)、[ledger_core.py:360](/F:/codist/src/codist/ledger_core.py:360)。`schema=codist/arch@3` 但省略 snapshot，payload 校验接受，rebuild 设置 `legacy=True` 并成功重建。现有缺快照探针只覆盖“字段存在、文件丢失”，未覆盖此路径。

6. **独立任务授权扩大成整张图或整个里程碑授权。** [arch_impact.py:717](/F:/codist/src/codist/arch_impact.py:717)。`task`、drawing scope、milestone scope 使用 OR 放行。授权 `DRW-0009/T01` 且 scope 包含 `DRW-0009`，调用时换成同图的 T02，仍可返回该授权；违反 AC-120“只放行自身”。

**P1**

1. **重复注册会破坏已提交快照。** [arch_register.py:102](/F:/codist/src/codist/arch_register.py:102)。写快照发生在查重之前。注册后仅修改机器块外说明或 confirmation，再注册同 revision：内容 hash 相同，返回 `already=True`，但快照字节已覆盖，旧事件的 sha256 随即失配，rebuild 拒绝。

2. **真实入口未接入时钟，独立任务解除通道无法使用。** [dispatch.py:406](/F:/codist/src/codist/dispatch.py:406)、[drawing_checks.py:117](/F:/codist/src/codist/drawing_checks.py:117)、[closure.py:574](/F:/codist/src/codist/closure.py:574)。这些调用没有传 now；存在授权文件且处于 minor/major 时，`active_grants()` 必然抛 `ValueError`。派工已有 clock 参数，也没有传给门。

3. **PRD 回滚通道没有落实为实际解除条件。** [arch_impact.py:907](/F:/codist/src/codist/arch_impact.py:907)、[arch_impact.py:730](/F:/codist/src/codist/arch_impact.py:730)。`revert_of` 仅被状态查询读取，`check_hold` 不消费它；即使查询显示通道②可用，major 仍阻塞。此外比较的 `prd_hash` 包含 revision，真实“新 revision 回滚”不能靠完整 hash 相等识别。测试使用手填相同 hash，并在矩阵里另设 level=none，掩盖了此问题。

4. **图纸升版会把历史评审债务误判为不存在。** [review_debt.py:84](/F:/codist/src/codist/review_debt.py:84)。已知图纸只取当前 `drawings/*.md`，不取历史事件或归档。任一图正常升版后，清单保留旧 revision 的债务便触发 `E_REVIEW_DEBT_UNKNOWN`，无法持续登记真实历史欠账。

5. **本轮新增门的变异测试要求尚未满足。** [test_arch_rollback.py:34](/F:/codist/tests/test_arch_rollback.py:34)、[test_milestone_arch_gate.py:74](/F:/codist/tests/test_milestone_arch_gate.py:74)。回滚测试直接调用 `check_rollback`，没有抽掉注册链判据的变异用例；未注册 ARCH 的 CLI 用例也只断言 exit=2，不断言目标错误码。派工、图纸和收口的实际接线没有被影响面矩阵覆盖，不能据此认定 AC-125 完成。

已核实真实账本仍为 **170 条**，列出的受保护文件及三组夹具无 Git 差异。收据记录了副本 172 条、12 图通过和两项探针通过；`1988 tests OK` 未找到对应全量原始日志，标为未验证。hash 基础计算、固定占位模板及 wake 仅写 note 的路径未发现独立问题；duplicate 派工重放返回已有结果，不重新运行 worker。

P0=6 P1=5 P2=0