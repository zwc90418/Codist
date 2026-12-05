PASS-WITH-NOTES
P0=0 / P1=0 / P2=0 / P3=0

本轮收口成立，**仅剩已知边界**。仅做静态只读核对；未运行测试或门禁，未修改文件、未操作 Git。以下测试行为是源码推演，不是运行结果。

| 级别 | 位置（file:line） | 现象 | 依据 |
|---|---|---|---|
| 已知边界，不计缺陷 | [DISPATCH-TEMPLATE.md:81](F:/codist/docs/DISPATCH-TEMPLATE.md:81) | 文件证据不能证明报告只写一次、写在评审完成后。 | 已明确否认这两种证明能力；F1/F2 分别要求评审进程退出时间、全部报告写入次数与时间。 |
| 已知边界，不计缺陷 | [DISPATCH-TEMPLATE.md:93](F:/codist/docs/DISPATCH-TEMPLATE.md:93) | 输出文件与哈希不能证明同次调用、工具来源或追加历史。 | 已限定为字节一致性；F3/F4 单列调用 ID、工具写入及后续只追加的事实。 |

**r4 各项处理是否成立**

- **P2-1：成立，修复关闭。** [测试:272](F:/codist/tests/test_skill_tutorial_matches_tool.py:272)仅跳过没有 `§` 的段落；含 `§` 就必须提取、核对数量并验证完整编号。`§8.16.1`、`§9.16` 会完整保留，随后与码表的 `8.16` 精确比较失败；`§x8.16`、`§8.16..` 在完整编号格式断言处失败。没有靠跳过问题段落通过。
- **P2-2：成立，按已知边界收口。** [F1/F2:100](F:/codist/docs/DISPATCH-TEMPLATE.md:100)覆盖完成时间、写入次数与各次时间。[缺事实处理:110](F:/codist/docs/DISPATCH-TEMPLATE.md:110)明确只写 `blocked.md`、不创建 `report.md`，评审已经完成也一样；不存在先写 blocked 报告、再覆盖成 done 的冲突。
- **P2-3：成立，按已知边界收口。** [F3/F4:102](F:/codist/docs/DISPATCH-TEMPLATE.md:102)把调用 ID／工具来源要求限定于非 `ANNOTATION` 行；人工补记仍须只追加、不写精确时刻，没有被额外要求提供命令调用身份。
- **没有发现隐藏的新判据或测试。** 静态检索 `tests/`、`src/`、`scripts/`，未发现针对上述历史事实的自动验收实现或测试。F1–F4 是明确披露的事实清单；[第115行](F:/codist/docs/DISPATCH-TEMPLATE.md:115)允许督导明确授权后列明未证事实并收口，仍禁止声称“已证明”。这是显式例外，与默认 blocked 规则不矛盾。

**已核对且成立**

- **产物与交付物必填范围：** `consumes`／`produces` 可省略，出现时不可为空数组；`@7` 交付物至少提供 `produces` 或 `infrastructure`，两者都提供则分别校验。见 [drawing_artifact.py:117](F:/codist/src/codist/drawing_artifact.py:117)、[drawing_checks.py:914](F:/codist/src/codist/drawing_checks.py:914)。
- **消费顺序与错误码：** 一个可用生产者即可；跨任务按依赖闭包，同任务按严格步骤先后；两个错误码未讲反，`not_consumed` 只豁免无人消费。见 [drawing_artifact.py:375](F:/codist/src/codist/drawing_artifact.py:375)、[豁免:483](F:/codist/src/codist/drawing_artifact.py:483)。
- **入口解析：** 首次触达、去重、排除创建者、八跳、无环及覆盖优先于排序均一致；单跳字符串兼容，引用入口的省略条件也有实现。见 [entry_authority.py:157](F:/codist/src/codist/entry_authority.py:157)、[drawing_schema.py:462](F:/codist/src/codist/drawing_schema.py:462)、[drawing_selfproof.py:1547](F:/codist/src/codist/drawing_selfproof.py:1547)。
- **red／green：** red 点名真实调用边并绑定命令；green 要求可观察 token，没有被讲成必须点名入口；CLI 负例对应 `E_STEP_RED_NOT_TEST`。见 [drawing_checks.py:418](F:/codist/src/codist/drawing_checks.py:418)、[意图检查:484](F:/codist/src/codist/drawing_checks.py:484)、[测试形式:1806](F:/codist/src/codist/drawing_checks.py:1806)。
- **其余已修断言：** ARCH 语义内容相同不报 stale；`created` 的顺序、既有文件例外与 AST 暂缓；wiring 错误码、复用 warning、case 点名及 manual 豁免均与实现一致。见 [drawing_arch_pin.py:215](F:/codist/src/codist/drawing_arch_pin.py:215)、[创建覆盖:1120](F:/codist/src/codist/drawing_checks.py:1120)、[wiring:1595](F:/codist/src/codist/drawing_checks.py:1595)、[case:1691](F:/codist/src/codist/drawing_checks.py:1691)。