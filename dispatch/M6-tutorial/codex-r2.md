FAIL — P0=0 / P1=0 / P2=4 / P3=1

本轮仅做静态只读评审；未运行测试、门禁，未修改文件、未操作 Git。下文“测试会失败/通过”均为源码推演。

| 级别 | 位置（file:line） | 现象 | 依据（实现或模板 file:line） |
|---|---|---|---|
| P2 | [SKILL.md:144](F:/codist/skills/codist-flow/SKILL.md:144) | `E_ARCH_STALE` 已纠正版本号口径，但仍漏掉“注册 hash 不同、语义内容相同则放行”。回滚回原内容时，不能仅按所列三条件判断。应明确区分注册 hash 与语义内容。 | [drawing_arch_pin.py:172](F:/codist/src/codist/drawing_arch_pin.py:172) 明确注册 hash 含 revision；[同文件:215](F:/codist/src/codist/drawing_arch_pin.py:215) 在影响面判定前豁免相同语义内容。另有 [回滚用例:91](F:/codist/tests/test_arch_rollback.py:91)。 |
| P2 | [test_skill_tutorial_matches_tool.py:263](F:/codist/tests/test_skill_tutorial_matches_tool.py:263) | 小节号测试只取 `resolution_by` 段**第一个** `§8.x`。保留教程第 150 行、仅把第 157 或 159 行改成 §8.99，测试仍通过。小节引用漂移尚未封住。 | [SKILL.md:150](F:/codist/skills/codist-flow/SKILL.md:150)、[同文件:157](F:/codist/skills/codist-flow/SKILL.md:157) 有多个独立引用；测试使用一次 `re.search`，未逐处配对码与小节。 |
| P2 | [DISPATCH-TEMPLATE.md:89](F:/codist/docs/DISPATCH-TEMPLATE.md:89) | 最终 mtime 不能判定“首次写入在评审后”“只写一次”。先写 `report.md`、评审完成后覆盖，最终文件仍可满足存在性、计数与 mtime 条件。拆成两个文件没有补上历史证据。 | [同文件:93](F:/codist/docs/DISPATCH-TEMPLATE.md:93) 要判历史违规；[同文件:98](F:/codist/docs/DISPATCH-TEMPLATE.md:98) 又明确承认最终 mtime 无法证明历史。需强制保存独立观察记录，而非仅写“看到即拒”。 |
| P2 | [DISPATCH-TEMPLATE.md:112](F:/codist/docs/DISPATCH-TEMPLATE.md:112) | `.out` 与 sha256 只证明字节一致，不能证明它来自所写命令、同一次调用或该退出码。人工生成 `.out`、计算 hash、填写工具行，仍满足文件判据。前缀哈希也未规定首次基线的保存者与保存时点。 | [同文件:32](F:/codist/docs/DISPATCH-TEMPLATE.md:32) 要求工具来源；[同文件:107](F:/codist/docs/DISPATCH-TEMPLATE.md:107) 的命令/退出码没有独立执行记录绑定；[同文件:117](F:/codist/docs/DISPATCH-TEMPLATE.md:117) 仅说“可”比较两次检查。 |
| P3 | [DISPATCH-TEMPLATE.md:83](F:/codist/docs/DISPATCH-TEMPLATE.md:83) | 最小 `STATUS: done` 示例只有一轮 `PASS-WITH-NOTES / 0/1/2`，容易被直接照抄成未清 P1/P2 的完成报告。建议示例用零计数，或补最终复审行。 | [同文件:63](F:/codist/docs/DISPATCH-TEMPLATE.md:63) 要求 P0/P1/P2 修完再复审。 |

**六条绕过路径**

1. **示例改成 `entrypoint:EP-99`：red 改动会失败；仅改 green 仍会通过。**  
   夹具固定声明 EP-01，[测试:91](F:/codist/tests/test_skill_tutorial_matches_tool.py:91)；red 的真实入口检查在 [drawing_checks.py:510](F:/codist/src/codist/drawing_checks.py:510)，测试第 143 行要求无 finding。  
   但 green 的 `expect` 仍有“退出 0”，满足 [drawing_checks.py:381](F:/codist/src/codist/drawing_checks.py:381) 的可观察性检查；第 138 行正则也接受 EP-99。两步一起替换会因 red 失败，不能据此宣称 green 入口真实性也被锁住。

2. **`MAX_RESOLUTION_HOPS` 改成 9：会失败。**  
   [测试:274](F:/codist/tests/test_skill_tutorial_matches_tool.py:274) 直接断言导入的常量等于 8，并与教程字面值绑定。

3. **§8.16 改成 §8.99：不保证失败。**  
   改第一个引用或全部替换会失败；仅改后续引用仍通过，见上表。

4. **把指定的“不豁免 `E_ARTIFACT_UNPRODUCED`”改成“豁免……”：会失败。**  
   [测试:224](F:/codist/tests/test_skill_tutorial_matches_tool.py:224) 要求同一行依次出现“不豁免”、该码、另一个“不豁免”及两个顺序码；删除前面的“不”后无法匹配。

5. **移除 `check_created_coverage` 内的版本门：会失败。**  
   [测试:319](F:/codist/tests/test_skill_tutorial_matches_tool.py:319) 截取该函数，再要求存在完整条件行。当前条件位于 [drawing_checks.py:1139](F:/codist/src/codist/drawing_checks.py:1139)。不过这仍是源码文本检查，不证明 `_needs_v7` 自身的版本语义或条件内的控制流。

6. **模板两条硬规矩：只能部分判定，不能全部关闭。**  
   文件存在、计数一致、最终 mtime 顺序、输出 hash、人工补记格式均可检查；首次写入历史、只写一次、真实调用来源仍不可由最终文件独立证明。应规定由执行器或验收方保存调用记录及历史观察基线，并明确证据缺失时不予验收。

**四项复审中的错误码与小节核对**

当前教程已标注的小节号未发现实际编号错误；问题在触发条件解释及测试漏检。逐码归组如下，已对照 [drawing_codes.py:548](F:/codist/src/codist/drawing_codes.py:548) 与 [DRAWING-CODES.md:10](F:/codist/docs/DRAWING-CODES.md:10)：

- §8.1：`E_SCOPE_EMPTY`、`E_FIELD_OUT_OF_RANGE`。
- §8.3：`E_DEPENDS_UNKNOWN`、`E_DEPENDS_CYCLE`、`E_ENTRY_UNREACHABLE`。
- §8.4：`E_TRACE_UNKNOWN`。
- §8.5：`E_ARCH_LAYER_UNKNOWN`、`E_ARCH_MODULE_UNKNOWN`、`E_ARCH_PIN_UNKNOWN`、`E_ARCH_PIN_HASH`、`E_ARCH_STALE`。
- §8.6：`E_ENTRYPOINT_NO_E2E`、`E_WIRING_NO_E2E`、`E_WIRING_NO_NEGATIVE`。
- §8.7：`E_RED_EXPECT_ZERO`、`E_RED_NO_EXPECT`、`E_DONE_WHEN_NO_FAIL`、`E_CMD_NOT_PORTABLE`。
- §8.8：`E_EVIDENCE_UNKNOWN`。
- §8.13：`E_PREREQUISITE_UNKNOWN`。
- §8.16：`E_ENTRY_CROSS_AUTHORITY`、`E_RESOLUTION_ORDER`、`E_RESOLUTION_CHAIN`、`E_ENTRY_REF_RESOLUTION`、`E_ENTRY_REF_CONFLICT`、`E_STEP_CONSUMES_BEFORE_PRODUCE`、`E_CONSUME_OUTSIDE_DEPENDENCY`、`E_ARTIFACT_UNPRODUCED`、`E_ARTIFACT_UNUSED`、`W_ARTIFACT_UNUSED_EXEMPT`、`E_DELIVERABLE_NO_REQ`、`E_AC_NOT_EXECUTED`。
- §8.21：`E_STEP_INTENT`、`E_DELIVERABLE_INDEX`、`E_CREATED_COVERAGE`、`E_TRIGGER_UNKNOWN`。
- §8.22：`E_STEP_RED_NOT_TEST`、`E_WIRING_NO_NEGATIVE_CODE`、`E_WIRING_NEGATIVE_CODE_UNKNOWN`、`W_WIRING_NEGATIVE_REUSED`、`E_AC_CASE_UNPROVEN`、`E_STEP_CASE_UNKNOWN`。

未就地标注小节的码也已核对：`E_CHECK_MISSING` 属 §8.10；`E_E2E_MISMATCH`、`W_E2E_COVERS_DECLARED` 属 §8.16；`E_DOCTOR_MISSING` 属 §9.2。`E_SRC_COVERAGE_OPEN` 由 [prd.py:327](F:/codist/src/codist/prd.py:327) 发出；`E_SEGMENT_TAMPERED` 是 [ledger_codes.py:7](F:/codist/src/codist/ledger_codes.py:7) 的账本码，在教程中作为负例绑定值使用，未冒充图纸检查器直接发出的码。

**r1 各项是否关闭**

- **P2-1：关闭。** [教程:152](F:/codist/skills/codist-flow/SKILL.md:152) 已保留单跳字符串；与 [schema:462](F:/codist/src/codist/drawing_schema.py:462) 一致。
- **P2-2：关闭。** [教程:155](F:/codist/skills/codist-flow/SKILL.md:155) 已区分漏跳与排序；对应 [entry_authority.py:190](F:/codist/src/codist/entry_authority.py:190) 的覆盖检查及第 233 行之后的排序检查。
- **P2-3：关闭。** [教程:180](F:/codist/skills/codist-flow/SKILL.md:180) 已写“一个可用生产者”；与 [drawing_artifact.py:424](F:/codist/src/codist/drawing_artifact.py:424) 的两个放行分支和后续错误优先级一致。
- **P2-4：部分关闭。** 已纠正版本号驱动，但语义内容相同的豁免仍遗漏，见本轮第一项。
- **P2-5：部分关闭。** EP-99/red、常量、指定否定词、删除版本门均已补强；小节号逐处核验仍缺失，green 入口真实性也未锁住。
- **P2-6：未关闭。** 增加最终状态检查，未补首次写入历史证据。
- **P2-7：未关闭。** 增加输出完整性检查，未补执行来源证据。
- **P3-1：关闭。** [教程:305](F:/codist/skills/codist-flow/SKILL.md:305) 已改为“至少一个、同时存在分别校验”；对应 [drawing_checks.py:923](F:/codist/src/codist/drawing_checks.py:923) 与第 975 行两个独立分支。
- **P3-2：关闭。** [模板:9](F:/codist/docs/DISPATCH-TEMPLATE.md:9) 与第 70 行使用四反引号，内部三反引号不会提前关闭外层围栏。

**已核对且成立**

- 产物键可省略，出现时不可为空数组；`@7` 交付物另受生产索引要求约束。[drawing_artifact.py:117](F:/codist/src/codist/drawing_artifact.py:117)
- 本任务步骤消费要求生产步骤严格更早；交付物级消费要求任一有效生产步骤证据。跨任务闭包只沿 `depends_on`，步骤编号不能替代依赖边。[drawing_artifact.py:375](F:/codist/src/codist/drawing_artifact.py:375)
- `not_consumed` 仅豁免对应交付物的无人消费检查，不豁免未生产、消费顺序或 REQ 回指。[drawing_artifact.py:483](F:/codist/src/codist/drawing_artifact.py:483)
- 创建形式解析链按首次触达、去重、排除创建者、八跳及可达环检查；引用形式另按直接 `wiring.to` 属主判定。[entry_authority.py:92](F:/codist/src/codist/entry_authority.py:92)、[drawing_selfproof.py:1066](F:/codist/src/codist/drawing_selfproof.py:1066)
- `created` 顺序、已声明既有文件例外、未创建文件暂缓方法 AST 检查，与教程一致。[drawing_checks.py:1146](F:/codist/src/codist/drawing_checks.py:1146)
- 删除 red 入口点名、换成给定 CLI 负例、恢复空数组措辞、删除解析链关键说明，均有对应断言拦截。[测试:146](F:/codist/tests/test_skill_tutorial_matches_tool.py:146)、[同文件:178](F:/codist/tests/test_skill_tutorial_matches_tool.py:178)、[同文件:242](F:/codist/tests/test_skill_tutorial_matches_tool.py:242)
- [AGENTS.md:101](F:/codist/AGENTS.md:101) 的模板指针正确。