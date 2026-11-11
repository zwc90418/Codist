结论：**PASS**

P0：无

P1：无。`decision.py:45` 保持 `DEC-\d{2}` 属于成立的范围判断：任务只要求 `REF_TOKEN` 与 manual `AC_ID_PATTERN`，且既有 DEC 契约明确拒绝 `DEC-001`。`REF_TOKEN` 的三位 DEC 仅是形状预筛，`_dangling_refs` 仍要求命中真实 decision，因此没有放宽解析。

P2：无。`tests/test_contract_checklist.py:195` 已将非法 token 加入 `scope.ac_refs`；若退化为 `AC-\d+`，`AC-1` 与 `AC-1234` 的 subTest 会因不再产生悬空 finding 而失败。

P3：无。

四项复核：

1. A1 按图纸自身 `prd.rev` 过滤，rev17 及更早图保留，之后图排除；解析失败或缺 pin 不会被静默排除，未发现漏测当前 rev17 世界图纸。
2. A2 只改变编号位宽，并复用 `prd_schema` 的 REQ/AC 模式；`fullmatch` 及 scope/decision 归属判定保持不变。
3. A3 与实际流程一致：`drawing check --stage full` 不执行 evidence 命令；执行与逐 case 留痕在收口流程。
4. 三位正例、manual `AC-101`，以及退化正则下会失败的反例均有覆盖；A1 旧过滤若保留也会继续被 `DRW-0018` 触发的链路 finding 暴露。

未能证明的事项：按任务要求未运行测试套件，因此未独立确认运行时退出码与完整测试计数。