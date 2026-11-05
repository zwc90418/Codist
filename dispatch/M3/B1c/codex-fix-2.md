P0=0 / P1=1 / P2=2

1. **[P1，第 4 项] 原子性理由仍模板化，新增断言拦不住。** 86 条中，51 条套用“长句／条件与后果”，29 条套用“源锚点／同一决定”，1 条套用“共享同一导出”。例如 [REQ-05 理由](F:/codist/reviews/PRD-0001.rev17.review.json:777) 直接称 AC-08、AC-09 无法独立拆分，但两者分别验收 doctor 环境检查与 portability 仓库扫描，没有解释依赖关系。内存保留 REQ-69，将其余 85 条理由替换为“各自 REQ 编号＋同一句话”，[非模板断言](F:/codist/tests/test_review_record.py:108) **仍绿**。需补真实的逐条判定依据，并让这种模板变异被检出。

2. **[P2，第 3 项] W-16 的机器块 negative 仍不能证明该边接通。** 内存仅移除包装层 `extraction_diff(...)` 调用，新增 `ExtractionDiffReportTest` **确实变红**；但 [W-16 声明的 negative](F:/codist/dispatch/M3/B1c/DRW-0013.candidate.md:545) 仍返回预期的 2，拒绝来自 `prd_consistency` 的另一处复算。应把该 negative 换成新增的报告消费测试。

3. **[P2，第 6 项] 注册操作步骤仍保留非 strict 命令。** 候选机器块已清除 `--no-strict`，但 [report.md 的“给督导的注册步骤”](F:/codist/dispatch/M3/B1c/report.md:134) 仍要求带该参数复核，并在第 142 行要求签入旧哈希 `81a2e28f…`。这部分是操作指令，不能算纯历史叙述；应更新或明确废止。

其余核对结果：

- **第 1 项：已核，证据在 [LedgerRegistrationTimeTest](F:/codist/tests/test_blind_extraction.py:199)。** 夹具没有 registry；用内存替代文件 IO 后三例通过，改回 payload 时间后精确时间断言变红。两个读取路径均验证了 2999 年记录被拒、不可解析注册时间报 `E_DECISION_MISSING`。
- **第 2 项：已核，证据在 [基线冻结测试](F:/codist/tests/test_code_capability_trace.py:86)。** 同步新增公开码和 `claimed_by: REQ-01` 基线条目后，冻结测试红、集合相等测试仍绿。向 inventory 注入指定 CLI 开关后没有认领；恢复模块名兜底则被错误认领。
- **第 3 项其余部分：已核。** 分别删除 W-10、W-12、W-14、W-15 的生产调用，对应 `ProductionCallTest` 均红；W-10/W-12 negative 已指向逐边测试，W-16 报告字段确实消费包装层结果。
- **第 4 项其余部分：已核。** REQ-69 为 `split`，带 owner/due；`missed` 确为 first 有、second 无。删除复算一致性判据后，盲抽取及坏记录测试变红。
- **第 5 项：已核，证据在 [坏记录测试](F:/codist/tests/test_review_gate_roots.py:94)。** 11 个案例各只有一个目标 `(code,path)`，抽掉各自目标函数后目标码均消失。
- **第 7 项：已核。** 重算哈希为 `a470f768dfafd071e49158a89a2ef870991edc94339734321dd465a291ab31dd`；strict drawing check、scan、evaluate 均返回 0。

实跑 54 条只读测试全部通过，另完成账本三例的内存 IO 适配及上述变异。未运行会落盘的完整测试集；未写文件、未修改仓库。