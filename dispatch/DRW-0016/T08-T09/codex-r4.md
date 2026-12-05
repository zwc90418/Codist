**暂不能收口：P0=0 P1=3 P2=1。** 本轮只读审查、核对证据哈希，未运行测试套件、未修改文件。

r3 修复逐条确认：

| r3 项 | 复核结果 |
|---|---|
| 非法注册版本 | PRD/drawing/ARCH 注册表校验已补齐；原问题修复。里程碑账本另有遗漏，见② |
| 源 pin 缺失/损坏 | 必填 PRD 与实际 ARCH pin 形状已补；来源完整性仍未闭合，见① |
| drawing pin 自证 | `registered_content_hash` 已核账本 `json_hash`，对应负例存在；此路径问题为 0 |
| 投影落后账本 | 已合并账本与投影，内容哈希入口会交叉核对；本项 0 |
| 最终全量证据 | `90h…98h` 齐全，哈希匹配；原缺失问题为 0 |

**P0：0。**

**P1：3 项。**

① **被评制品仍可用当前文件字节冒充已注册内容，进而删除上游 pin。**  
位置：[review_checks.py:98](/F:/codist/src/codist/review_checks.py:98)、[review_store.py:891](/F:/codist/src/codist/review_store.py:891)、[review_store.py:748](/F:/codist/src/codist/review_store.py:748)。

`_check_artifact → read_registered` 只核版本存在、计算当前文件哈希；新增内容完整性校验仅在 `_check_pins` 路径调用。按当前调用链，将已登记图纸的 `architecture.arch` 删除，同时更新报告的制品字节哈希并删除 ARCH pin，仍可通过绑定：必需 pin 集合来自修改后的文件，未与注册时内容核对。`architecture=[]` 或 `arch=null` 也会被当成没有 ARCH pin。

**判据：**REQ-129，完整 pin 集合必须来自可验证的已注册内容，不能由当前文件与报告共同自证。  
**修法：**被评制品读取及提取上游前必须验证注册内容；复用已有内容校验，并严格区分可选键缺失与坏形状。补直接调用 `bind_inputs` 的“改快照、重绑哈希、删 ARCH pin”负例，不能仅测试哈希辅助函数。

② **里程碑账本里的非法 revision 被静默过滤，未 fail-closed。**  
位置：[review_store.py:301](/F:/codist/src/codist/review_store.py:301)。

`_milestone_revisions` 遇到 `object.rev=true/0/负数/字符串` 直接忽略，随后仍返回合法版本集合或空集合，三轴可据此接受 `baseline`。`verified_events` 的封套校验没有校验 `object.rev` 值域，不能替此处兜底。

**判据：**REQ-128及本轮明确要求：非法注册版本必须拒绝，不能解释为“没有上一版”。  
**修法：**遇到显式非法 `object.rev` 抛出已有拒绝码；补 `check_axes` 层负例，断言拒绝而非得到默认轴值。

③ **里程碑收口会覆盖后续图纸重开，stage 错判“已完工”。**  
位置：[review_model.py:282](/F:/codist/src/codist/review_model.py:282)。

遇到归属匹配的 `milestone.closed` 就立即返回 `True`；后续 `drawing.reopened` 仅在 `drawing.closed` 分支检查。因此“图纸属于 M1 → M1 收口 → 图纸重开”的事件序列仍被判为已完工，并接受报告的同名声明。

**判据：**REQ-128，stage 必须反映账本状态；实现自身也声明收口后不得有重开。  
**修法：**按事件顺序折叠收口与重开，使后续重开撤销对应完成事实；补“无 task 收口、随后重开、再次收口”的断言。

**P2：1 项。**

④ **两条最终收据记录的命令与实际执行命令不一致。**  
位置：[T08/_gate.py:46](/F:/codist/dispatch/DRW-0016/T08/run/_gate.py:46)、[T09/_gate.py:46](/F:/codist/dispatch/DRW-0016/T09/run/_gate.py:46)。

非 module 分支实际执行 `args.argv`，日志却额外前缀 `py `，导致 T08 `05h`、T09 `03h` 记录为 `cmd=py py dispatch/...`。输出哈希正确，但日志命令不能原样复现。

**判据：**M1，可复核收据必须准确关联命令、退出码和输出。  
**修法：**从实际执行参数生成日志命令；通过工具追加更正说明或新收据，保留旧行。

五个必答面：

1. **三轴：未通过。** 不采纳报告自证，无上一版 delta 会拒，六档及无 task 收口有断言；剩余问题见②③。
2. **`@2` 契约：0。** 三个上限集中定义、超限拒绝且不截断；普通排序、extra 差异及 exits 类型差异有字节比较断言。`@1` 可解析，验证和放行入口拒绝。
3. **输入绑定：未通过。** stale 为 block；材料字节、rubric、孤立快照、coverage 对外部 scope、缺 scope 拒绝均已实现；剩余问题见①。
4. **两条探针：0。** 先调用真实入口，再无条件 fail；消息与图纸逐字一致。
5. **既有测试：0。** `ReviewEntry` 方法未改，未删测试、放宽断言或加 skip；T02 `_report_channel` 仍解析第一段 JSON 围栏。

额外检查：新增拒绝码 **0**、新增子命令 **0**、所审判定路径墙钟调用 **0**。`at=unspecified` 不可放行；`run` 写报告前仍调用 `validate_report`。新增回归具有拒绝码、结果及不截断断言，临时夹具使用 `tempfile` 与清理机制。

最终 **17 条 h 收据**的 SHA-256 全部匹配；两条探针退出 **1**，其余退出 **0**。`90h` 为 **2789 tests / OK**，`98h` 为 **28 tests / OK**。两份 `report.md` 尚不存在，无法核对报告数字；符合评审落盘后才写报告的流程，不另计缺陷。

**P0=0 P1=3 P2=1**