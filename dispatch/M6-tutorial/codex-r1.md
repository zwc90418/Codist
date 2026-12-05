FAIL — P0=0 / P1=0 / P2=7 / P3=2

仅做静态只读评审；未运行测试、门禁，未修改文件或操作 Git。

| 级别 | 位置（file:line） | 现象 | 依据（实现 file:line） |
|---|---|---|---|
| P2 | [SKILL.md:152](F:/codist/skills/codist-flow/SKILL.md:152) | “`@5` 起是有序字符串数组”遗漏仍接受的**单跳字符串**，把推荐写法讲成了唯一合法形状。 | [drawing_schema.py:462](F:/codist/src/codist/drawing_schema.py:462)、[entry_authority.py:183](F:/codist/src/codist/entry_authority.py:183) |
| P2 | [SKILL.md:155](F:/codist/skills/codist-flow/SKILL.md:155) | “漏跳报 `E_RESOLUTION_ORDER`”不成立：漏报真实外部属主时，先返回 `E_ENTRY_CROSS_AUTHORITY`。不能把覆盖不足、凑数、换序混写。 | [entry_authority.py:190](F:/codist/src/codist/entry_authority.py:190)、[entry_authority.py:233](F:/codist/src/codist/entry_authority.py:233) |
| P2 | [SKILL.md:180](F:/codist/skills/codist-flow/SKILL.md:180) | 闭包说明遗漏“至少一个合法生产者即可”。有闭包内生产者或合规本任务证据就通过；两者都没有时，有外部生产者优先报 `OUTSIDE_DEPENDENCY`，否则报 `BEFORE_PRODUCE`。仅重排消费步骤不能修复跨任务依赖闭包。 | [drawing_artifact.py:415](F:/codist/src/codist/drawing_artifact.py:415) |
| P2 | [SKILL.md:144](F:/codist/skills/codist-flow/SKILL.md:144) | “ARCH 升版后未重钉就报 `E_ARCH_STALE`”过度概括；同内容、影响面为 `none` 等情况不会报。 | [drawing_arch_pin.py:199](F:/codist/src/codist/drawing_arch_pin.py:199) |
| P2 | [test_skill_tutorial_matches_tool.py:83](F:/codist/tests/test_skill_tutorial_matches_tool.py:83)、[同文件:151](F:/codist/tests/test_skill_tutorial_matches_tool.py:151) | 防漂移测试仍有关键漏检：入口仅检查名称形状；豁免、八跳、码表编号等未绑定真实语义或权威常量。具体反例见下文。 | [drawing_checks.py:510](F:/codist/src/codist/drawing_checks.py:510)、[entry_authority.py:23](F:/codist/src/codist/entry_authority.py:23)、[drawing_codes.py:626](F:/codist/src/codist/drawing_codes.py:626) |
| P2 | [DISPATCH-TEMPLATE.md:73](F:/codist/docs/DISPATCH-TEMPLATE.md:73) | 四项判据只能验证最终文件一致性，无法判定写入先后。先写 `done`、后补齐评审文件，最终仍可全部满足；需要指定可复核的调用顺序记录。 | 模板自己的反例：[DISPATCH-TEMPLATE.md:83](F:/codist/docs/DISPATCH-TEMPLATE.md:83) |
| P2 | [DISPATCH-TEMPLATE.md:90](F:/codist/docs/DISPATCH-TEMPLATE.md:90) | `ANNOTATION` 和禁止精确时刻可以检查；“常规行由实际命令过程追加”无法仅凭日志内容判断。模板未指定执行记录关联或追加证据，人工仿写示例行仍不可辨。 | [DISPATCH-TEMPLATE.md:49](F:/codist/docs/DISPATCH-TEMPLATE.md:49)、[同文件:98](F:/codist/docs/DISPATCH-TEMPLATE.md:98) |
| P3 | [SKILL.md:303](F:/codist/skills/codist-flow/SKILL.md:303) | “二选一”容易被理解为互斥；实现只要求**至少一个**，两者同时存在时分别校验。记录为措辞问题。 | [drawing_schema.py:127](F:/codist/src/codist/drawing_schema.py:127)、[drawing_checks.py:923](F:/codist/src/codist/drawing_checks.py:923) |
| P3 | [DISPATCH-TEMPLATE.md:9](F:/codist/docs/DISPATCH-TEMPLATE.md:9) | 外层与内层均用三个反引号；第 47 行会提前关闭外层模板围栏，影响渲染和整段复制。外层宜用四个反引号。 | 同文件第 42、47、67 行；CommonMark 围栏规则。 |

**问题 2：错误码与小节核对。**

已标出的数字小节未发现编号错配；主要错误是上表中的**触发条件**。逐码归属如下：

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

以上编号对应 [drawing_codes.py:548](F:/codist/src/codist/drawing_codes.py:548) 的分组，以及 [DRAWING-CODES.md:10](F:/codist/docs/DRAWING-CODES.md:10) 起的对应小节。步骤、接线、case 的实际发码分别核到 [drawing_checks.py:1770](F:/codist/src/codist/drawing_checks.py:1770)、[drawing_checks.py:1595](F:/codist/src/codist/drawing_checks.py:1595)、[drawing_checks.py:1713](F:/codist/src/codist/drawing_checks.py:1713)。

教程另有未就地标注小节的码：

- `E_CHECK_MISSING`：§8.10；实际版本门见 [declarations.py:276](F:/codist/src/codist/declarations.py:276)。
- `E_E2E_MISMATCH`、`W_E2E_COVERS_DECLARED`：§8.16；实际发码见 [drawing_selfproof.py:398](F:/codist/src/codist/drawing_selfproof.py:398)。
- `E_DOCTOR_MISSING`：§9.2，属于其他入口码。
- `E_SRC_COVERAGE_OPEN`：来源覆盖注册拒绝码，见 [prd.py:327](F:/codist/src/codist/prd.py:327)，不属于 `DRAWING_CODES`。
- `E_SEGMENT_TAMPERED`：账本码，见 [ledger_codes.py:7](F:/codist/src/codist/ledger_codes.py:7)；教程将其用作 `negative.error_code` 的示例值，§8.22 明确允许，未冒充图纸检查器的直接发码。

**问题 3：新增测试能拦什么、漏什么。**

以下是静态推导，没有执行变异测试：

- **改成普通 CLI 负例：会失败。** 第 90 行要求 unittest 前缀。
- **删除示例的入口点名且不补其他边：会失败。** 第 87、96 行检查边名称正则。
- **改回“可为空数组”：会失败。** 第 117 行起明确禁止该措辞。
- **删除 `resolution_by` 标题或示例键：会失败。** 小节定位或 JSON 取键失败；删除“首次触达／去重／无环／八跳”也会触发断言。
- **换成不存在的 `entrypoint:EP-99`：仍可通过这些测试。** 没有入口声明夹具，也没有核对 `_real_edges`、`_step_runs_edge`。
- **实现把八跳改成九跳：测试不会发现。** 没有对照 `MAX_RESOLUTION_HOPS`；将引用小节改成 `§8.99` 也满足第 179 行正则。
- **把“它不豁免 `E_ARTIFACT_UNPRODUCED`”改成“它豁免……”：仍可通过。** 第 157 行只要求全文某处存在“不豁免”。
- **移除 `check_created_coverage` 的版本保护调用：对应测试仍可通过。** 第 218 行起只检查整个源码中还存在函数名、`>= 7` 和错误码。

因此它确实解析示例，能够拦住指定的简单退化，但还不能证明教程与实现保持语义一致。

**已核对且成立**

- `consumes`／`produces` 出现时不能为空数组；缺省允许，但 `@7` 交付物仍须满足至少一种生产索引。[drawing_artifact.py:114](F:/codist/src/codist/drawing_artifact.py:114)
- 使用本任务生产证据时，步骤消费要求生产步骤严格更早；交付物消费要求同一产物具有有效 `produces[].step`。[drawing_artifact.py:375](F:/codist/src/codist/drawing_artifact.py:375)
- `task_accepted(...)` 不扩展产物依赖闭包；显式消费无生产者报错，派生消费无生产者不报。[drawing_artifact.py:181](F:/codist/src/codist/drawing_artifact.py:181)、[同文件:349](F:/codist/src/codist/drawing_artifact.py:349)
- `not_consumed` 只豁免本交付物的无人消费问题；`owner`、`reason` 必须非空，产生 warning，不免生产、顺序或 REQ 回指检查。[drawing_artifact.py:338](F:/codist/src/codist/drawing_artifact.py:338)、[同文件:483](F:/codist/src/codist/drawing_artifact.py:483)
- 创建形式解析链按首次触达的外部属主去重、排除创建者，最多八跳，并检查可达环；引用形式另按直接 `wiring.to` 属主声明顺序检查，不能把两种入口的合同混用。[entry_authority.py:92](F:/codist/src/codist/entry_authority.py:92)、[drawing_selfproof.py:1048](F:/codist/src/codist/drawing_selfproof.py:1048)
- red 正例已包含断言、入口和 case 点名；正文补出的入口声明及命令关联要求与检查路径相符。[drawing_checks.py:404](F:/codist/src/codist/drawing_checks.py:404)
- `created` 三条边界成立：创建任务不得更晚；已声明且存在的路径可免创建；尚未创建的受覆盖文件暂缓方法 AST 检查，既存非文件及存在性不可确认不享受该豁免。[drawing_checks.py:1073](F:/codist/src/codist/drawing_checks.py:1073)、[同文件:1146](F:/codist/src/codist/drawing_checks.py:1146)
- 模板的评审路径、份数、逐轮计数，以及人工补记标记和时间格式可以检查；不足在于历史顺序和写入来源的证据。
- [AGENTS.md:101](F:/codist/AGENTS.md:101) 的模板指针正确。