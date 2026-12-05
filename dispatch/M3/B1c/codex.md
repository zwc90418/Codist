P0=0 / P1=8 / P2=1

- [P1] [src/codist/prd_revision.py:717](F:/codist/src/codist/prd_revision.py:717) 评审门对所有已注册 PRD 直接返回；正常流程先注册 PRD 再出图，因此新版本也能绕过评审。未注册版本本就不能通过图纸的 PRD 一致性门，“首张图门”不能替代注册门 → 接入真实 PRD 注册前路径；历史豁免限定既有版本，补真实注册及收口反例。

- [P1] [tests/test_code_capability_trace.py:58](F:/codist/tests/test_code_capability_trace.py:58) “基线＝当前枚举”不能防洗白：新增未认领能力并同步追加基线即可通过；合法认领但不扩基线反而失败。`unclaimed_capabilities` 只消费测试夹具，没有真实仓库认领消费者 → 固定历史基线，对“当前枚举－基线”逐条核对真实 REQ/AC 或已注册图的 infrastructure。

- [P1] [src/codist/prd_revision.py:782](F:/codist/src/codist/prd_revision.py:782) 实际调用未传注册时刻，永远不执行“复核早于注册”比较；内存反例把 `at` 改成 2999 年仍放行。`test_registration_gate_rejects_late_record` 实际删除的是处置字段 → 注入本次注册时刻，解析并比较时间；测试只改变时间，验证真实门拒绝。

- [P1] [src/codist/prd_consistency.py:266](F:/codist/src/codist/prd_consistency.py:266) 差异处置只检查非空，填 `pending`／`todo` 仍获放行；评估器却明确把这些值识别为未处置 → 明确处置状态及关闭条件，注册门拒绝未处置项，补对应反例。

- [P1] [dispatch/M3/B1c/DRW-0013.candidate.md:451](F:/codist/dispatch/M3/B1c/DRW-0013.candidate.md:451) 声明的 `evaluate#review_gate_atomicity`、`review_gate_capabilities`、`review_gate_architecture` 均不存在；`fit_findings`、`extraction_diff` 也没有生产调用方。W-12/W-16/W-20 与实际调用链不符，声明图通过不能证明接线成立 → 补齐实际消费者并同步 authority/wiring，以调用证据验证各边。

- [P1] [dispatch/M3/B1c/DRW-0013.candidate.md:458](F:/codist/dispatch/M3/B1c/DRW-0013.candidate.md:458) W-08…W-20 使用的三个 `bad/` 根均缺 `docs/capability-baseline.json`；实跑在读取评审记录前就退 2，删除目标 validator 仍能得到预期退出码 → 使用完整根及单一缺陷记录，断言目标 finding，并验证断开对应检查后反例失效。

- [P1] [tests/test_review_record.py:70](F:/codist/tests/test_review_record.py:70) 正式记录声称覆盖 PRD rev17，却只评了 90 条 REQ 中的 8 条；第 83 行还直接把能力清单自身当作生产者集合。实际校验得到 165 条 finding，其中 5 条能力无生产声明，候选也没有补齐 → 明确记录覆盖范围并与消费者一致，从真实图纸建立生产索引，消除自证断言。

- [P1] [src/codist/evaluate.py:75](F:/codist/src/codist/evaluate.py:75) 无法解析的图纸被静默丢弃；内存加入坏图后仍报告 100%。把既有图的 `tasks` 清空，同样得到 7/7，通过率不能反映链路缺口 → 保留逐份产物的解析与结构失败；不可解析输入明确退 2，合法输入中的缺口进入失败报告。

- [P2] [src/codist/arch_review.py:195](F:/codist/src/codist/arch_review.py:195) minimal 允许省略 `concurrency` 和 `deployments`；只给组件与豁免理由即可通过，无法证明“无并发、单部署” → 两字段必填并严格校验类型，增加缺字段反例。

阻断：上述 8 项 P1 尚未处置，建议修复并补齐实际路径证据后再注册。