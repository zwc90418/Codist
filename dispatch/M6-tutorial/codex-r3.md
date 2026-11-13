FAIL
P0=0 / P1=0 / P2=4 / P3=1

仅做静态只读评审；未运行测试、门禁，未修改文件、未操作 Git。以下“会失败／仍通过”均为源码推演。

| 级别 | 位置（file:line） | 现象 | 依据 |
|---|---|---|---|
| P2 | [测试:276](F:/codist/tests/test_skill_tutorial_matches_tool.py:276)、[测试:286](F:/codist/tests/test_skill_tutorial_matches_tool.py:286) | 小节引用仍可漏检：把当前第二个 `§8.16` 改成 **`§8.1`**，测试仍通过；同一分段增加第二个错误引用也只检查第一个。 | `group.startswith("8.1")` 接受 `8.16 严判与自证`；每段仍用 `re.search`。应逐处提取引用，并精确比较小节编号。 |
| P2 | [模板:115](F:/codist/docs/DISPATCH-TEMPLATE.md:115) | **首次观察不等于首次写入**。一次轮询后提前写 report，随后评审完成并覆盖 report，下一次轮询才看见它，现有判据全部可满足。“只写一次”也没有内容快照或写入历史证明。 | [模板:94](F:/codist/docs/DISPATCH-TEMPLATE.md:94) 比最终 mtime；第 115 行只记首次观察时刻，未绑定当时报告内容及评审状态。基线和观察记录存在，仍不能证明第 100 行要求的一次性写入。 |
| P2 | [模板:137](F:/codist/docs/DISPATCH-TEMPLATE.md:137)、[模板:138](F:/codist/docs/DISPATCH-TEMPLATE.md:138) | `gates.log` 的来源与追加历史仍不可验收。派工基线为 0 行时，worker 重写本轮所有日志、同步更新 `.out` 和 hash，基线检查仍通过。承认来源未证明是进步，但尚未兑现“只许工具追加”的硬规矩。 | [模板:113](F:/codist/docs/DISPATCH-TEMPLATE.md:113) 的哈希只保护派工时已有前缀；新增部分没有独立执行记录或逐次留存凭据。第 139 行又把 append-only 列为必备证据，现有文件不能证明它。 |
| P2 | [测试:317](F:/codist/tests/test_skill_tutorial_matches_tool.py:317) | 新增语义豁免测试没有锁住豁免方向：把教程“语义内容相同……**不报**”改成“……**仍报**”，该测试仍通过。 | 只检查全文包含“语义内容相同”、实现包含 `_same_content`、码已登记；没有检查该条件与“不报”的关联。实际豁免在 [实现:215](F:/codist/src/codist/drawing_arch_pin.py:215)。 |
| P3 | [教程:186](F:/codist/skills/codist-flow/SKILL.md:186)、[教程:200](F:/codist/skills/codist-flow/SKILL.md:200) | 两处门禁边界表述过宽：“red 必须 `-m unittest`”漏了测试探针；“expect 点名不到入口就报错”没有限定 red。建议分别补允许形式和适用 intent。 | [实现:1817](F:/codist/src/codist/drawing_checks.py:1817) 允许 `tests/`、`tests.` 探针；真实边检查仅在 [实现:510](F:/codist/src/codist/drawing_checks.py:510) 的 red 分支。green 可以凭“退出 0”满足 [可观察性检查:381](F:/codist/src/codist/drawing_checks.py:381)。 |

**r2 各项是否关闭**

- **P2-1：关闭。** [教程:144](F:/codist/skills/codist-flow/SKILL.md:144) 已准确补上语义内容相同的豁免，与 [实现:172](F:/codist/src/codist/drawing_arch_pin.py:172)、第 215 行一致。新增测试的不足另列上表。
- **P2-2：部分关闭。** 单把第二个引用（[教程:157](F:/codist/skills/codist-flow/SKILL.md:157)）改为 `§8.99`，现在**会失败**；但改为 `§8.1` 仍漏检，尚未达到逐处精确配对。
- **P2-3：部分关闭。** 已规定派工方保存基线、证据缺失不验收；但轮询间隙与覆盖历史仍无法判定。还缺受控的一次性报告发布记录，绑定评审文件、日志及报告内容；普通轮询只能证明“观察到过违规”，不能证明“从未违规”。
- **P2-4：部分关闭。** 已明确 `.out`＋hash 不证明执行来源；但原硬规矩未闭合。还缺把命令、退出码、输出 hash 和追加事件绑定起来的独立调用记录，以及保护本轮新增日志的机制。若暂不建设，应明确该硬规矩暂不能完成验收。
- **P3：关闭。** [模板:85](F:/codist/docs/DISPATCH-TEMPLATE.md:85) 已有最终 `PASS / 0/0/0`，第 88 行明确 done 的最终轮要求。

**已核对且成立**

- **只改 green 为 `entrypoint:EP-99` 会失败。** [测试:144](F:/codist/tests/test_skill_tutorial_matches_tool.py:144) 比较两步入口集合，再检查其属于声明集合。这里是教程测试增加的约束，不能据此声称生产检查器也要求 green 点名入口。
- **产物键可省略，出现时不可为空数组；`@7` 交付物至少提供 `produces` 或 `infrastructure`，两者同时存在分别校验。** 对照 [产物检查:117](F:/codist/src/codist/drawing_artifact.py:117)、[交付物检查:914](F:/codist/src/codist/drawing_checks.py:914)。
- **消费只需一个可用生产者；跨任务依赖闭包、本任务严格生产顺序及两个错误码的区分正确。** 对照 [消费检查:375](F:/codist/src/codist/drawing_artifact.py:375)、第 424 行。`not_consumed` 只豁免对应交付物无人消费，对照 [实现:483](F:/codist/src/codist/drawing_artifact.py:483)。
- **解析链的首次触达、去重、排除创建者、八跳、无环，以及覆盖优先于排序均成立；单跳字符串仍受支持。** 对照 [属主顺序:92](F:/codist/src/codist/entry_authority.py:92)、[链检查:172](F:/codist/src/codist/entry_authority.py:172)、[schema:462](F:/codist/src/codist/drawing_schema.py:462)。
- **`created` 的版本门、创建顺序、既有文件例外、未创建文件的方法 AST 暂缓均成立。** 对照 [实现:1139](F:/codist/src/codist/drawing_checks.py:1139)。
- **wiring 错误码绑定、复用 warning、case 点名及 manual 豁免的说明成立。** 对照 [负例检查:1595](F:/codist/src/codist/drawing_checks.py:1595)、[case 检查:1691](F:/codist/src/codist/drawing_checks.py:1691)。已核对的教程码表小节未发现当前编号错误；问题是上表的触发条件表述和测试漏检。
- **模板已有可判定部分成立：** 文件存在、最终 mtime 顺序、计数对应、输出 hash、`ANNOTATION` 格式都可检查；这些不能替代首次写入、只写一次和执行来源的历史证据。[验收判据:93](F:/codist/docs/DISPATCH-TEMPLATE.md:93)、[日志判据:132](F:/codist/docs/DISPATCH-TEMPLATE.md:132)。