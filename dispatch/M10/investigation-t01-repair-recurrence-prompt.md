# DRW-0064/T01 r8–r21 修复复发机制独立调查

角色：独立只读调查 worker。使用 Claude Code，模型 `claude-fable-5-2`，思考强度 high。不得修改生产代码、测试、账本、注册表、图纸、评审报告、运行状态或 Git；不得运行测试或命令，不得启动嵌套 agent。唯一允许写入的文件是 `dispatch/M10/investigation-t01-repair-recurrence.md`。

## 背景

DRW-0064 rev3 / T01 实施 REQ-210 / AC-236：锁内单调有效时间、真实 seq 1898 生效边界、连续可见前缀、九类消费者、AST 单一所有者、恢复不变性、REQ-87 CAS。权威为 `prd/PRD-0001.md` rev53、`arch/ARCH-0001.md` rev75、`drawings/DRW-0064.md` rev3、`dispatch/M10/design-m10c-foundation.md`。

r5 后已派一次独立调查 `dispatch/M10/investigation-t01-time-contract-concurrency.md`，由此产生 r6 裁决：物理后缀只做否决、生效后门时取锁内 `gate_time`、无时区统一严格拒绝、负向绑定成员资格保留但不参与时间。r6 之后官方 HostReview 又经历 r8–r20 共多轮 fail；r21 刚完成 F-01–F-07 修复，尚未运行官方 HostReview。操作员要求解释修复轮次为何过多，并要求按止损规则再次调查，不得继续逐条盲修。

## 必读

1. `dispatch/M10/investigation-t01-time-contract-concurrency.md` 与 `dispatch/DRW-0064/T01/adjudication-r6.md`。
2. `dispatch/DRW-0064/T01/adjudication-r8.md` 至 `adjudication-r21.md`。
3. `dispatch/DRW-0064/T01/repair-r8.md` 至 `repair-r21.md`。
4. 对应官方报告：`reviews/D-214306301b024832bbbf64de2ecb6d7d.json`、`D-849de44623654df896dcbf4eeb9c9156.json`、`D-efd14a9758d64066b3e33f19e8597ee8.json`、`D-17d147231e6a4f17ac88fca5fe78935d.json`、`D-e502bdb462ef42f9a0d4bc06db1489e8.json`、`D-6ec838bcaeba4dd48e2113fdbcac75e2.json`、`D-7fca4f9482324c2cac5700cd618c4b75.json`、`D-559138bde6304c938b821546d806b8eb.json`、`D-993d32c5e3fc4576b8b9f9c42784d226.json`、`D-d213ef86790f4c76a84a739194888f22.json`、`D-ea318c512ab34623b3461b8a10d14cf4.json`、`D-b1ceccb9b73f402396042d3c63d1c593.json`、`D-ed29804bf44247d98f73145ca9d423f8.json`。
5. 当前相关生产代码与测试，重点 `ledger_time_view.py`、`ledger_store.py`、`supervisor_recovery_projection.py`、`supervisor_authority.py`、`supervisor.py`、`supervisor_wake.py`、`supervisor_adhoc.py`、`supervisor_lease.py`、`closure.py`、`submit.py`、`activation.py`、`grant.py`、`drawing.py`、`evidence_waiver.py`、`scripts/ledger_task_event.py`、`tests/test_ledger_time_view.py`。

## 调查问题

1. **复发矩阵**：把 r8–r21 的正式 finding 按根因族归类，不只按文件或轮次归类。每条给出：报告/ finding ID、直接机制、为什么会逃过上一轮修复、当前是否已有单一所有者。重点判断是否存在共同不变式缺失，例如“可见前缀与物理头分离”“锁内门时与盖章同点”“幂等键必须查完整物理历史”“时间来源只能有一个”“隐藏事实只能拒绝不能解阻”。
2. **修复轮次归因**：区分哪些是彼此独立的真实缺陷，哪些其实是同一机制反复换位置出现，哪些是测试/AST 门覆盖不足，哪些是评审过严或题面冲突。给出可复核的 file:line 证据，不得只复述评审标题。
3. **r6 调查为何没止住复发**：是调查结论本身不完整、施工迁移漏接、还是后续修复又引入新耦合？请追到机制，并指出 r6 方案中需要补强的唯一或少数关键点。
4. **r21 残留风险**：只读检查 r21 当前代码，列出同族但尚未被 r21 修复的具体反例；每条给触发序列、错误结果、file:line、把握等级。不得运行测试，不得把“可能”写成“已复现”。
5. **GO / NO-GO**：现在是否应直接运行官方 HostReview？若 GO，说明为何下一次评审有合理收敛理由，并给出最多一轮的止损条件；若 NO-GO，给出最小结构补救，必须落在 T01 现有 53 条写集、已封顶文件净增 ≤0、`ledger_store.py` ≤423、新模块 ≤400、单函数 ≤150 内。不得建议放宽 AC-236、删 case、skip/expectedFailure、force 后门或修改 T01 禁改路径。
6. **根治方案与验证**：如需补救，比较 A（在现有模块内补唯一不变式/单一入口）与 B（拆分职责或调整任务边界），给推荐和代价。列出必须新增的不变式测试、必须保留的 90 个 C-06 方法、可执行验证命令，以及如何证明不是再次换位置修补。

## 输出

直接写完整中文报告到 `dispatch/M10/investigation-t01-repair-recurrence.md`，结构固定：

1. 结论（200 字内，必须明确 GO 或 NO-GO）；
2. 证据与复发矩阵；
3. 根因链：症状 → 触发 → 直接原因 → 为何门禁/测试没拦住；
4. r6 调查未止住复发的机制；
5. r21 当前残留风险（区分已证实/高概率推断/待验证）；
6. 方案 A/B 与推荐；
7. 文件级修补计划与行数预算；
8. 必须新增/保留的测试与验证命令；
9. 风险、不做事项与止损条件。

完成后结束，不要启动宿主 Goal、自循环或嵌套 agent。
