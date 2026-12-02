**结论：PRD rev52 应保持未注册。** `review run` 的退出码 0 只表示报告发布成功，不表示评审通过。code 路径确实调用外部通道；四种文档路径只探针，不送正文、不取回答。当前 rev52 机器块有 **206 条 REQ、232 条 AC**，不能把这 438 个 ID 抄进 `coverage` 当作评审。建议将 Q 单列为 M10B 需求，同时修复报告生产与注册端证据复核，不放宽注册门。

按“不要改任何文件”，未写入 `dispatch/M10/investigation-doc-review.md`；以下为报告正文。未运行测试、外部模型或宿主 Goal。现场记录的数值依据题给证据及 `docs/M10-BACKLOG.md:285`，原证据文件本次读取被拒；代码路径和 rev52 机器块已独立核对。

**一、code 评审在哪里真跑**

| 步骤 | 代码证据 | 实际行为 |
|---|---|---|
| 绑定材料 | `src/codist/review.py:809`、`src/codist/review.py:987` | 校验 `code_bundle`，读取绑定哈希的源码、diff、任务 traces 和规则，构造 `ReviewLenses`。 |
| 定轴与提示 | `src/codist/review_model.py:475`、`src/codist/review_lenses.py:368` | `review_model.axes` 是本地的类型、模式、阶段计算器，**不是模型客户端**。提示由 `ReviewLenses.prompt` 生成。 |
| 真正执行 | `src/codist/review.py:991`、`src/codist/review_channel.py:706`、`src/codist/channel_adapter.py:312` | `review_once` 调 `execute(group, ExecRequest(..., read_only=True))`；原生适配器启动进程。Codex 的实际 argv 在 `src/codist/channel_adapter.py:118`。 |
| 取答、判答 | `src/codist/review_channel.py:708`、`src/codist/review_lenses.py:384`、`src/codist/review.py:992` | 从本次通道输出提取结构化答卷，校验三栏；报告的 `findings` 取自通过校验的答卷。没有合格答卷则最终抛错，不是“无发现”。 |
| 生成 coverage 与 exits | `src/codist/review_schema.py:794`、`src/codist/review_lenses.py:237`、`src/codist/review.py:997`、`src/codist/review.py:1025` | **混合来源**：REQ/AC 来自模型答卷中的 coverage 行，本地校验、去重、排序；任务与锚点来自可信本地上下文。不是把整个 scope 自动盖章。**code 的顶层 `exits` 也固定为 `[]`**；适配器有 `exit_code`，但 `review_once` 成功只返回答案与 proof。 |

**判据：**在注入的 adapter 上分别计数 `probe` 与 `execute`。只有 `execute` 收到绑定材料、只读请求返回合格答卷，才算执行过评审；探针成功、进程退出 0、`findings=[]` 三者均不能单独证明这一点。

**二、四种文档缺什么**

- **缺执行分支，不是缺通道路由。** `src/codist/review_channel.py:362` 已按 `review.<type>` 选组；`src/codist/review_channel.py:439` 的非 code `reuse` 是中性返回。真正断点在 `src/codist/review.py:813` 和 `src/codist/review.py:987`：文档正文只算哈希和长度；普通文档调用不保留执行配置，也不进入 `if bundle` 的送审分支。
- **缺文档提示和答卷解析，不是四套 rubric 都没有。** PRD baseline/delta 已有 `src/codist/review_rubric.py:663`、`src/codist/review_rubric.py:867`；ARCH 双线在 `src/codist/review_rubric.py:1174`；里程碑在 `src/codist/review_rubric.py:1212`、`src/codist/review_rubric.py:1342`；图纸四问在 `src/codist/review_rubric.py:1533`。缺的是把正文、上游材料、机器结果送入对应题面，再用这些规则验答。`src/codist/review_channel.py:454` 的提示和 `src/codist/review_channel.py:712` 的提取都写死了代码三栏；单换 prompt 不够。
- **缺可注册的证据。** `src/codist/review.py:997` 至报告构造处给文档空 coverage、空 findings、空 pins、空 exits 和默认 `pass-with-notes`。`src/codist/review_report.py:141` 对非 code 只做通用形状校验。未传 `--at` 还有独立阻断：`unspecified` 不是放行时点，见 `src/codist/review_schema.py:765`。
- **注册不是只检查“有文件”。** `src/codist/prd_registration.py:333` 是签署侧的 review-aware 门；实际 PRD 注册另从 `src/codist/prd.py:408` 将快照和独立 scope 送入共享门。PRD scope 是本版全部 REQ/AC，**不要求四个面都非空**。`src/codist/review_checks.py:559` 按项找缺口；少一个 AC 就拒。

**判据：**对四种文档分别输入带唯一正文标记的夹具。若标记和适用机器结果未进入真实执行请求，或只给三栏代码答卷就能通过文档 rubric，则 Q 未修复。

**三、推荐改法与验收**

1. **共用注册端的 scope、pins 和候选身份，不另造一份定义。** 从首次读入的同一份字节生成快照和本地清单：PRD 取 `src/codist/prd.py:422` 的全量 REQ/AC；ARCH 取 `src/codist/arch_register.py:282` 的变化范围和上游 pin；图纸取 `src/codist/drawing_arch_pin.py:555` 的任务、traces 和 pins；里程碑取 `src/codist/milestones.py:591` 的计划 REQ 并集和 pins。尤其不能原样抄 `axes` 的里程碑身份：`src/codist/review_model.py:502` 用 `PLAN` 和已确认最大版，确认门用 `MILESTONES` 和候选下一版，见 `src/codist/milestones.py:603`、`src/codist/milestones.py:739`。让生产端和消费端调用同一个候选身份解析器。
2. **宿主执行，模型只作答。** 在 `src/codist/review.py:850` 分流到新的文档执行模块，沿用原有安全发布边界。将 `src/codist/review_channel.py:677` 内的选组、只读执行、回退、限量读输出抽为共享传输；代码路径保留原三栏解码，文档用按类型和 mode 的解码器。宿主记录每次实际尝试的序号、通道、provider/model、请求哈希、终态、实际 `exit_code` 和答卷哈希；未启动或超时拿不到退出码时记 `null` 和原因，**不补 0**。探针另记，不充当执行。
3. **本地逐项判 coverage，不信模型勾选。** 宿主按 scope 生成待审行；模型只回答宿主给定的项目键、判断、理由及所给材料中的证据位置。宿主逐项核对快照、证据位置和适用 rubric，输出 `covered` 或 `missing` 及原因；顶层四个字符串数组只投影 `covered` 项。发现缺陷也可以是“已审”，但仍按严重度判结论。未知键、重复、漏答、伪造位置、任一应审项未覆盖均不能放行。对于 rev52 这样的 delta，不能把未改项说成“本轮重审”：仅在有**可复核的前版独立收据**且该项与相关输入未变时继承覆盖，保留来源；否则列为缺口，不冒充 baseline。逐项证据分片保存，主报告只放摘要与哈希，守住 `prd/PRD-0001.md:1669` 的 64 KB 上限。
4. **独立性由宿主证明，并在消费端复核。** 采用新起的外部 reviewer 会话、实际生效的只读执行策略，与绑定本制品的作者/worker 身份比较。可复用 `src/codist/review_schema.py:906` 的异通道判定；不能拿配置默认值代替文档作者事实。只读仅自报、作者不明、同 worker、生产 `fake`、仅探针、无答卷均不得声明独立。新规则生效后的文档，由 `src/codist/review_checks.py:1460` 所在的共享门按**受信生效点和对象**要求执行收据并重算，不按报告自选标志启用；否则手填 `coverage` 和 `true` 仍有机会绕过。失败报告写 `fail`、命令非零；使用独立尝试路径，避免不可覆盖的失败文件占住正式注册报告名。
5. **明确 `exits` 的契约冲突。** `docs/M6-REVIEW-REQUIREMENTS.md:235` 把顶层 `exits[]` 定义为“阻塞 finding 的处置出口”，不是子进程退出码；PRD 的 `rubric.delta.exits` 也有业务闭集，见 `src/codist/review_rubric.py:924`。**推荐在版本化文档执行收据的 `exits[]` 记录真实通道退出，并由主报告绑定该收据**，保留旧业务出口。若验收硬性要求是**顶层** `exits[]` 存执行记录，则需显式升版或批准有判别字段的兼容扩展，并同步消费者；不能因为 `src/codist/review_schema.py:644` 恰好允许任意对象就偷换语义。

**行数预算（设计估算，不是实测补丁）：**

| 文件 | 当前行数 | 建议净变化 | 方法 |
|---|---:|---:|---|
| `src/codist/review.py` | 2090 | −5 至 0 | 抽走文档报告拼装，入口仅分流 |
| `src/codist/review_channel.py` | 1402 | −50 至 −25 | 迁出共享执行循环，保留原 code 包装 |
| `src/codist/review_model.py` | 616 | ≤0 | 以共享候选解析替换里程碑现有分支 |
| `src/codist/review_lenses.py` | 398 | 0 | 保持代码三栏专用，不塞文档条件 |

新代码估算：共享传输约 70–100 行，文档输入/判答和证据复核约 200–320 行，按职责拆分；不含测试。固定值见 `arch/ratchet.json:146`、`arch/ratchet.json:150`、`arch/ratchet.json:162`。**不调整锚、不以压行腾额度。** 验收运行 `py -X utf8 -m codist.arch check arch/ARCH-0001.md --root .`，同时检查新模块归属和依赖方向；不能只看四个文件净行数。

**四、需求归属与启动顺序**

| 已有依据 | 覆盖什么 | 不足以认领什么 |
|---|---|---|
| `prd/PRD-0001.md:1018`、`prd/PRD-0001.md:1636`、`prd/PRD-0001.md:1691` | REQ-72 要 agent review；REQ-127 要统一只读入口；REQ-132～136 已定义分制品题面 | 不必重立“要评文档”或重写四套 rubric |
| `prd/PRD-0001.md:1658`、`prd/PRD-0001.md:4597` | REQ-129/AC-154 管绑定与覆盖；REQ-130/AC-155 管报告合同；REQ-131/AC-156 管结论、债与注册 | 未规定文档执行尝试、可重放逐项收据和生产者失败语义；它们属于 **M6** |
| `prd/PRD-0001.md:2086`、`prd/PRD-0001.md:5793` | REQ-167/AC-193 管配置与探针；REQ-168 提供 `execute` 基座 | 选得到通道不等于已经评审；REQ-167 属 **M8**，见 `docs/plan.milestones.json:231` |

**这需要操作员批准新需求。** 建议归 **M10B**，不抢编号，不把 M6/M8 的 REQ 写入新图 scope，也不塞进 DRW-0055。依据是 `docs/M10-BACKLOG.md:294`、`docs/plan.milestones.json:128`；跨里程碑认领由 `src/codist/prd_revision.py:588` 以 `E_TRACE_OUT_OF_SCOPE` 拒绝。

- **建议 REQ：** 宿主须对 PRD、ARCH、图纸和里程碑候选快照发起独立只读评审，绑定实际执行和逐项审阅证据；注册端从相同候选输入复核。仅探针、执行失败、独立性不可证或应审范围未覆盖，不得生成可放行结论。
- **建议 AC：** 四类正例可从执行收据重建 scope 覆盖和结论；少一项、缺答卷、同作者、非只读、篡改快照或收据均拒；回退保留各次真实结果；无真实退出码不伪造；历史报告不追溯改写。
- **先解自锁。** 若新增 REQ 的 PRD 注册本身依赖 Q，不能把“先注册新 REQ”列为唯一开工条件。可由操作员批准一次**独立外审的启动安排**，用当前契约允许且现有门能复核的真实材料评 rev52；不是给空报告补字段，也不是豁免评审。若当前门与材料不能合法完成这一步，就维持阻塞，由操作员决定启动路径。需求讨论先追加到 `reqdiscuss/codist/`，再走覆盖、PRD 和里程碑确认。

**五、最小离线验证**

建议新增 `tests/test_doc_review_run.py`。用隔离临时根，沿用 `tests/test_review_channel.py:1173` 的只读输出夹具和 `tests/test_m6_review.py:1593` 的缺项反例；**同时断言命令结果、落盘报告和真实注册门**，不只验 JSON 外形。

| 用例名 | 必须成立的断言 |
|---|---|
| `test_probe_only_or_empty_answer_fails` | probe 成功但未执行，或执行退出 0 却无答卷：命令非零，报告 `fail`，无独立性，注册拒绝。 |
| `test_scope_is_local_and_missing_one_ac_fails` | 本地清单含两个 AC，答卷漏第二个，即使模型自报全覆盖也只能投影第一个；逐项证据点名遗漏 AC，门拒。重复键、越界键、错引证据同拒。 |
| `test_four_document_types_execute_then_register` | 四类型参数化；替身进程在**原生适配器的 runner 接缝**收到只读参数、正文标记和对应 rubric，返回与请求绑定的答卷。完整且无阻断时，报告具备独立性、实际退出 0，真实注册门接受。计划第二版必须绑定候选 ID/rev。 |
| `test_fallback_records_actual_exits` | 第一组退出 7、第二组合格退出 0，收据依序保留两次，reviewer 指第二组；全失败或超时则 `fail`，未取得退出码记 `null`。 |
| `test_nonindependent_or_tampered_receipt_rejected` | 同 worker、未知作者、非只读、生产 fake 都不放行；改报告布尔值、删执行收据、换制品字节或篡改答卷后，消费端独立拒绝。 |
| `test_delta_coverage_needs_prior_evidence` | 未变项只能从有效前报继承；变更项须有本轮答卷。前报缺失、pin 漂移或一片缺答即失败；分片后的主报告仍在 64 KB 内。 |

离线定向命令：`py -X utf8 -m unittest tests.test_doc_review_run`。**离线测试证明的是“没有执行证据绝不放行”，不证明某个在线模型真的评过 rev52。** 最终验收还需一次获授权的真实只读调用，以带时区的 `--at` 固定评审时点；核对实际通道退出、答卷及 206/232 项覆盖来源，然后再交注册门。真实评审如果发现阻断问题，正确验收结果是 `fail`，不是强求 rev52 注册成功。

**风险与不做**
- `docs/M2-INPUT-GAPS.md:103` 的 R-1～R-4，本方案覆盖真实执行、机器结果入提示、复用分类题面、结论进门；R-5 的评估器集成不影响本次注册，留原待办。授权方式不改，见 `docs/M2-DESIGN-REVIEW.md:54`。
- 不改 code 三栏语义，不重开已收口的 M6/M8，不回填历史占位，不取消 ARCH 已核实的纯重钉特例。新执行路径无应审证据时不产出 pass；既有纯重钉按独立 pin 差集判，不能拿来替 PRD 空覆盖开门，见 `src/codist/review_checks.py:1759`。
- 不截断大 PRD 后冒充全量已审。rev52 正文为 **363,110 字节**；超出通道容量应确定性分片并验证全部收据，或明确失败。修复前保留原始空报告作反例，不将其恢复为注册依据。