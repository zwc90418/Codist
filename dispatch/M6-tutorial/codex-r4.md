FAIL
P0=0 / P1=0 / P2=3 / P3=0

仅做静态只读评审；未运行测试或门禁，未修改文件、未操作 Git。下述测试结果均为源码推演。

| 级别 | 位置（file:line） | 现象 | 依据 |
|---|---|---|---|
| P2 | [test_skill_tutorial_matches_tool.py:276](F:/codist/tests/test_skill_tutorial_matches_tool.py:276) | 引用校验仍可绕过：第二个 `§8.16` 改成 `§8.16.1`，仍按 `8.16` 比较；改成 `§9.16`，该段直接跳过。 | 正则只提取 `8.\d+`，没有读取完整编号；无匹配时 `continue`。应提取完整层级编号，不能把无法识别的引用当成没有引用。 |
| P2 | [DISPATCH-TEMPLATE.md:131](F:/codist/docs/DISPATCH-TEMPLATE.md:131)、[第100行](F:/codist/docs/DISPATCH-TEMPLATE.md:100) | “首次写入晚于评审创建”仍不能闭合“只写一次、评审完成后写”。 | 新判据没有核对报告全部写入事件，且比较的是评审**创建**时间。反例：评审文件先创建、报告提前写入、评审完成、报告覆盖；首次时间与最终 mtime 均可满足。应核对评审完成事件和报告写入次数；会话不能提供这些事实时明确不可验收。 |
| P2 | [DISPATCH-TEMPLATE.md:128](F:/codist/docs/DISPATCH-TEMPLATE.md:128)、[第156行](F:/codist/docs/DISPATCH-TEMPLATE.md:156) | 命令对账证明执行发生过，仍不能证明日志由同次调用生成、之后只追加。 | 真实执行命令后，通过文件编辑人工补写对应日志，命令、退出码仍能逐条对应；空基线也不能保护本轮新增行。现有判据没有绑定调用 ID、输出 hash 与日志追加事件，也未核查后续改写。需要补这种关联证据，或明确硬规矩 4 暂不可验收。 |

**r3 各项是否关闭**

- **P2-1：部分关闭。** 只把第二个 `§8.16` 改成 `§8.1`，现在会失败；同段多个不同的、可被当前正则识别的编号也会失败。但完整编号提取仍有上表漏洞。
- **P2-2：部分关闭。** 如果会话确实提供完整文件写入事件，能抓住“评审文件创建前写 done、之后覆盖”。但“只写一次”和“评审完成后写”尚未闭合。
- **P2-3：未关闭。** 能抓住没有对应执行记录的伪造命令，不能排除对真实执行结果人工补写日志或改写新增行。
- **P2-4：关闭。** 只把教程第144行的“不报”改成“仍报”，[新增断言:326](F:/codist/tests/test_skill_tutorial_matches_tool.py:326) 会失败；与 [语义豁免实现:215](F:/codist/src/codist/drawing_arch_pin.py:215) 一致。
- **P3：关闭。** 已补测试探针，并把入口点名要求限定于 red；green 的可观察 token 要求与 [实现:492](F:/codist/src/codist/drawing_checks.py:492) 一致。

**已核对且成立**

- 产物键可省略，出现时不能为空数组；`@7` 交付物至少提供 `produces` 或 `infrastructure`，同时提供时分别校验。见 [产物检查:117](F:/codist/src/codist/drawing_artifact.py:117)、[交付物检查:914](F:/codist/src/codist/drawing_checks.py:914)。
- 消费只需一个可用生产者；跨任务依赖闭包、同任务严格生产顺序、两种错误码及 `not_consumed` 的豁免范围正确。见 [消费检查:375](F:/codist/src/codist/drawing_artifact.py:375)、[豁免:483](F:/codist/src/codist/drawing_artifact.py:483)。
- `resolution_by` 的首次触达、去重、排除创建者、八跳、无环及覆盖优先于排序成立；单跳字符串兼容成立。见 [解析链:157](F:/codist/src/codist/entry_authority.py:157)、[schema:462](F:/codist/src/codist/drawing_schema.py:462)。
- `created` 的创建顺序、既有文件例外和未创建文件的方法 AST 暂缓成立。见 [实现:1120](F:/codist/src/codist/drawing_checks.py:1120)。
- wiring 错误码绑定、复用 warning、case 点名与 manual 豁免正确。见 [负例检查:1595](F:/codist/src/codist/drawing_checks.py:1595)、[case 检查:1691](F:/codist/src/codist/drawing_checks.py:1691)。
- 模板已明确会话记录不可得时硬规矩 3/4 不得通过，见 [第135行](F:/codist/docs/DISPATCH-TEMPLATE.md:135)。但**记录可得、所需历史事实仍不可证**的情况尚未明确拒收，第133行“真正闭合”的结论仍过强。