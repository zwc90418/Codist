本轮仍不能通过：**P0=0，P1=4，P2=2**。仅做只读审查和证据哈希核对，未运行测试套件、未修改文件。

r1 九项修复逐条结论：

| r1 项 | 复核结论 |
|---|---|
| ARCH 注册表不可读误算 baseline | 部分修复；坏条目仍被静默过滤，见① |
| 无归属任务／收口事件串入本图 | 指定反例已堵住，遗留 0；另发现阶段提前返回，见② |
| 孤立快照当成已注册 | 修复成立，遗留 0 |
| 删 pin 绕过 stale | 部分修复；未覆盖完整上游集合，见③ |
| 逻辑名材料／错 rubric | 指定绕过口已堵住，遗留 0 |
| 两套放行条件 | 已统一，遗留 0 |
| 里程碑版本口径 | 未修复，见⑤ |
| 64 KB 含换行边界 | 实现修复成立，遗留 0；尚缺精确边界回归断言 |
| `test_review_channel` 缺证据 | 已补齐，遗留 0 |

**P0：0。**

**P1：4 项。**

① **ARCH 注册表条目损坏仍会变成“没有上一版”。**  
位置：[review_store.py:197](/F:/codist/src/codist/review_store.py:197)。顶层 schema 和 `archs` 类型检查后，列表推导会直接跳过非对象、缺字段或 `revision` 类型错误的条目。例如目标 ARCH 的 revision 变成字符串后，返回 `[]`，最终仍得到 baseline。新增负例只覆盖 `archs` 不是数组。  
**判据：**REQ-128，注册事实不可验证必须 fail-closed。**修法：**逐条校验注册记录，非法条目抛 `StoreError`；补目标记录字段损坏的拒绝断言。

② **没有 `task.*` 会屏蔽已有收口事实。**  
位置：[review_model.py:255](/F:/codist/src/codist/review_model.py:255)。`not started` 时立即返回，后面的 `_completed` 不会执行。真实账本没有 `task.*`，但已有 **16 条 `milestone.closed`**；例如 DRW-0018 的 M5C 归属事件在 seq226–228，M5C 收口在 seq229，仍会被判“已出图未开工”。因此不能仅归为数据缺口。  
**判据：**REQ-128，stage 应反映已有账本事实。**修法：**先按归属及时间顺序核对有效收口／重开，再判断开工；补“无 task 事件但已有对应收口”的断言。

③ **必需 pin 集合仍不完整。**  
位置：[review_checks.py:190](/F:/codist/src/codist/review_checks.py:190)、[review_checks.py:243](/F:/codist/src/codist/review_checks.py:243)。函数只提取 drawing／ARCH 的 PRD pin；图纸的 `architecture.arch` 被遗漏，`milestones` 更直接被认定没有上游。实际计划同时包含 `prd` 和 `arch`。删除这些报告 pin 后，对应版本和哈希检查不会执行。  
**判据：**REQ-129、T09 D-01 明确要求上游 PRD／ARCH 完整绑定。**修法：**从权威制品提取完整 pin 集合，逐项要求存在并核验；补删除 ARCH pin、清空计划 pins 后上游变化的负例。

④ **权威 pin 的内容哈希与文件字节哈希混用，真实制品无法通过。**  
位置：[review_checks.py:164](/F:/codist/src/codist/review_checks.py:164)、[review_checks.py:255](/F:/codist/src/codist/review_checks.py:255)。完整性检查要求报告 hash 等于制品内的权威 pin，随后又要求它等于快照文件 SHA-256。实际 DRW-0016 钉的 PRD rev31 内容哈希为 `f90f4a5e…`，对应 JSON 文件字节哈希为 `e718dc46…`，两项要求无法同时满足。夹具把两种哈希直接设成同值，掩盖了接缝问题。  
**判据：**REQ-129、R15，真实注册产物应能被消费者正确解析。**修法：**区分注册内容哈希和快照字节哈希，分别核验；用真实 producer 产物补一条成功绑定证据。

**P2：2 项。**

⑤ **里程碑仍有三套版本结果。**  
位置：[review_model.py:127](/F:/codist/src/codist/review_model.py:127)、[review_store.py:204](/F:/codist/src/codist/review_store.py:204)。前者提前排除 `milestones`，使模型恒得 `baseline/rev1`；后者按事件条数制造版本。真实账本有 **33 条确认事件，但最大 `object.rev=22`**，生产者 [milestones.py:669](/F:/codist/src/codist/milestones.py:669) 采用最大版本加一。  
**判据：**REQ-128/129，模型、绑定与注册必须使用同一版本事实。**修法：**放通 milestones 分支，并统一读取有效 `object.rev`；覆盖重复确认及模型／store 一致性。

⑥ **排序键不完整，等价列表重排后仍可能产生不同字节。**  
位置：[review_schema.py:366](/F:/codist/src/codist/review_schema.py:366)、[review_schema.py:378](/F:/codist/src/codist/review_schema.py:378)。findings 可携带额外字段，但排序键忽略它们；核心字段相同、证据不同的两项会保留输入顺序。`exits` 也允许字符串 `"{}"` 与对象 `{}`，两者排序键相同。反转列表后序列化不同，现有测试仅覆盖不同排序键。  
**判据：**REQ-130、R22，列表归一化后的字节复现。**修法：**增加完整 canonical 内容作为最终排序键，区分值类型，并补同键重排断言。

五个必答面的结论：

1. **三轴：未通过。** `axes` 不采纳报告声明，无上一版声明 delta 会拒；但注册表损坏、阶段推导和里程碑版本仍有①②⑤。
2. **报告契约：部分通过。** 三个上限集中定义，超限拒绝且不截断；确有字节相等断言。`@1` 可解析，三个相关放行接口均拒绝；排序仍有⑥。
3. **输入绑定：未通过。** 已检查的制品、pin、材料确实比较哈希；stale 恒为 `block`，缺 scope 拒绝，coverage 对合法 scope 逐项核。逻辑名材料、错 rubric、孤立快照已堵住；删 pin 和真实哈希接缝仍有③④。
4. **两条探针：0。** 均先调用真实入口，再无条件 fail；失败消息与图纸逐字一致。
5. **既有测试／通道兼容：0。** `ReviewEntry` case 未改，`test_review_channel.py` 无改动；无删测试、放宽断言或新增 skip。第一段 JSON 围栏仍供 `_report_channel` 解析。

额外检查：新增拒绝码 **0**、新增子命令 **0**、判定路径墙钟 **0**；`at=unspecified` 不可放行；`run` 写报告前仍调用 `validate_report`。新增测试有实际返回值、拒绝码及输入未被截断的断言，临时夹具有 cleanup。已核对 **16 份 f 系列输出，SHA-256 不一致 0**；记录的退出码与收据一致，`98f` 明确记录 **28 tests / OK**。

**P0=0 P1=4 P2=2**