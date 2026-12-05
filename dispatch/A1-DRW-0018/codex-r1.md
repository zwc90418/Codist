VERDICT: changes-requested  
P0=0 P1=0 P2=2 P3=0

评审对象：rev4，文件内 `confirmation.drawing_hash=54cf59baea2a31b40ca5e9a85cfb0709fe911b351ded29ddf8517c34155bd0ea`。与任务描述中的前缀不同，本结论以实际文件为准。

## findings

- [P2] [drawings/DRW-0018.md:195](/F:/codist/drawings/DRW-0018.md:195) — **F2 的 W-02 接线证据仍未闭环**。W-02 声明从 EP-01 到 `check_created_coverage`，但其 `e2e` 绑定的 `CreatedCoverage` 类通过 [tests/test_m5c_rules.py:427](/F:/codist/tests/test_m5c_rules.py:427) 直接调用判据函数，未经过声明入口。即使删除入口链中的调用，这组测试仍可通过。C-05 已降级为兼容性证据，也不能补上此缺口。最小修法：绑定隔离 `@7` 正反夹具经过真实入口的测试，断言 `E_CREATED_COVERAGE`，并保证断开入口调用后测试失败。（不可收）

- [P2] [dispatch/DRW-0018/dry-run.md:13](/F:/codist/dispatch/DRW-0018/dry-run.md:13) — **当前哈希缺少对应的完整干跑收据**。该节绑定 `54cf59ba`，但没有逐步骤命令、退出码和摘要；现存 [steps.json:239](/F:/codist/dispatch/A1-DRW-0018/run/steps.json:239) 的 C-19 是旧命令，结果为 exit 1，与当前 [drawings/DRW-0018.md:707](/F:/codist/drawings/DRW-0018.md:707) 的两个指定测试类不同。指定的 `run/04-full-copy.out` 也不存在。最小修法：由 worker 补齐当前哈希对应的逐步结果及隔离 full 输出，再更新干跑记录；旧命令失败不能推断当前命令失败，也不能证明当前命令通过。（不可收）

## 四问结论

1. **F1：已修，可收。** X-01/02/03 分别绑定 C-10/C-16/C-17，命令确实选择整个测试类；对应位置为 [392](/F:/codist/drawings/DRW-0018.md:392)、[565](/F:/codist/drawings/DRW-0018.md:565)、[791](/F:/codist/drawings/DRW-0018.md:791)。D-06 在 [751](/F:/codist/drawings/DRW-0018.md:751) 已改为五条。未发现这三项继续用单 case 或 list 冒充整类。

2. **F2：部分修复，不可收。** [C-05](/F:/codist/drawings/DRW-0018.md:299) 已明确只作兼容性证据；W-01 的补充测试确实经过 `drawing.validate_machine`。EP-02 为允许的 unittest API 入口，归 T03，W-03 同步改属，关系自洽。SchemaPromotion 的 c1/c2 直接验证真实 `register_check` 的 `@6` 拒绝及 `@7` 放行；c3 在临时目录验证已注册 `@6` 的 `check_file` 全链和幂等。**这些不等于新图 `@7` 完整注册实跑证据，且 W-02 仍有上述缺口。**

3. **F3：引用修复已完成，可收。** [materials](/F:/codist/drawings/DRW-0018.md:723) 列出的路径全部存在：迁移表在 [receipt.md:89](/F:/codist/dispatch/DRW-0018/T03/receipt.md:89)，教学核对在 [§2.2](/F:/codist/dispatch/DRW-0018/T03/receipt.md:63)，skill、`run6-check.log` 和 RUN6 收据均存在。未发现编造章节或行号。RUN6 收据自身明确记载未执行其施工步骤，引用它不能扩张为测试全绿证明。

4. **@7 迁移：字段齐全，执行证据尚不可收。** 19 步均有 `do/intent/expect/run`，11 个交付物均有 `infrastructure.owner/reason`，四条 wiring 均有错误码；confirmation 键集符合规定。PRD rev33、ARCH rev19 及三任务 traces 的 pin 已同步。原有 14 步的 `run` 保持不变，scope 仍为 REQ-124～126 / AC-149～151；新增汇总步骤、材料核对及 D-11 均对应本轮修复，未发现无关任务或需求范围变更。全部 `expected[].run` 均进入所属任务的 `done_when.evidence`。命令目标真实存在、采用可移植占位符；但当前版本是否实际全部通过，现有收据不足以证明。

## 未证明事项

未运行测试、`drawing check`、`review check`，未写文件或账本。上述结论来自只读文件核对与差异比较；不构成当前版本执行通过的证明。