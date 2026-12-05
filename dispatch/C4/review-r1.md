## 总结
**P0：0；P1：8；P2：2。结论：ARCH-0001 rev20 不应签字或注册。** 缺退役日期、单个驱动缺优先级、同组件兄弟映射漏项都已能真拒；但清空全部驱动、把派工文档标成代码证据，真实 `arch check` 仍退 **0**。棘轮还把本轮对两个超限文件的增长直接写进了基线。依据：`src/codist/arch_drivers.py:15`、`src/codist/arch_evidence.py:43`、`arch/ratchet.json:7`。

本次用 Python 3.12.9、`-B`、`PYTHONPATH=src` 只读复核。真实候选双跑均为 **exit 0、0 条阻塞、15 条告警，输出一致**；加 `--placeholder` 为 **exit 2 / `E_PLACEHOLDER_MISSING`**；按注册签字规则只读加载另得 `E_ARCH_CONFIRMATION_MISSING`。没写文件，没运行注册、重建或全量测试。签字和评审记录是另两项前置，不计入上述缺陷数。见 `src/codist/arch_register.py:249`、`src/codist/arch_register.py:395`、`dispatch/C4/run/03-arch-check-after.out:29`。

## A. 逐分句机器门
原文：`prd/PRD-0001.md:2937`、`prd/PRD-0001.md:2946`、`prd/PRD-0001.md:2955`、`prd/PRD-0001.md:2964`。表内源码路径相对 `src/codist/`；`02`、`05`、`06`、`07`、`08` 分别指 `dispatch/C4/run/` 下同号收据。**“函数码”不是 CLI 退出码**；`07` 是既有双入口收据，本次未运行注册。

| AC 分句 | 门（file:line） | 坏输入或对照 | 实测 exit／码 | 证据 | 判定 |
|---|---|---|---|---|---|
| 101 无 ARCH 不得确认里程碑 | `milestones.py:316` | 无 `arch` | 函数码 `E_MS_ARCH_MISSING` | 本次只读调用；`dispatch/A2-DRW-0008/audit.md:7` | 有门 |
| 101 无 ARCH 不得出图 | `drawing_arch_pin.py:295` | `drawing@6` 无 pin | 函数码 `E_ARCH_PIN_UNKNOWN` | 本次只读调用；`tests/test_drawing_arch_pin.py:119` | 有门；旧版不追溯 |
| 101 ARCH 钉版本 | `arch_schema.py:465`、`drawing_arch_pin.py:339` | PRD 钉错 hash；图纸钉错 ARCH hash | `E_ARCH_PRD_HASH`／`E_ARCH_PIN_HASH`，未冒报 CLI exit | `tests/test_arch_register.py:244`、`tests/test_drawing_arch_pin.py:177` | 有门 |
| 101 变更使受影响图纸失效 | `drawing_arch_pin.py:249`、`drawing_arch_pin.py:362` | 内容已变、图纸仍钉旧版 | `E_ARCH_STALE` | `tests/test_drawing_arch_pin.py:223`、`tests/test_drawing_arch_pin.py:384` | 有门，不是逢升版一律失效 |
| 101 minimal 缺记录／无豁免理由 | `arch_review.py:193`、`arch_review.py:234` | 已选 minimal，删理由；整项记录缺失 | 前者函数码 `E_DECISION_MISSING`；后者函数直接返回空 | `evaluate.py:240`、`dispatch/A2-DRW-0008/audit.md:10` | 记录内有门；推进入口未证，P1-1 |
| 101 minimal 组件超限 | `arch_review.py:195` | 4 个组件 | 函数码 `E_FIELD_OUT_OF_RANGE` | 本次只读调用；`tests/test_arch_novice.py:139` | 有规则；同一入口缺口 |
| 101 同输入双跑字节相同 | `arch.py:72` | 原样重跑真实 rev20 | `0/0`，输出相同 | 本次双跑；`tests/test_arch_cli_json.py:24` | 有复跑证据 |
| 102 缺证据拒 | `arch_evidence.py:20` | 留断言删 evidence；清空整个 `current_state` | 前者 `2/E_ARCH_EVIDENCE_MISSING`；后者实测 `0` | `02:7`、`arch_contract.py:58` | 逐断言有门，棕地现状可整体抹掉，P1-2 |
| 102 假路径／不存在文件拒 | `arch_evidence.py:37`、`arch_evidence.py:47` | 仓库外或指向不存在文件 | 不存在文件 `2/E_ARCH_EVIDENCE_UNKNOWN` | `02:10` | 有门 |
| 102 无差距拒 | `arch_contract.py:76` | `gaps=[]` | `2/E_ARCH_GAP_MISSING` | 本次入口；`02:15` | 有门，仅 `@4` |
| 102 无退役日期／非法日期拒 | `arch_contract.py:30`、`arch_contract.py:91` | 删 `retire_at`；填 `2026-02-30` | 两者均 `2/E_ARCH_GAP_INCOMPLETE` | 本次入口；`02:17`、`02:18` | 有门，仅 `@4` |
| 102 引用可复算／行号越界拒 | `arch_evidence.py:51`、`arch_evidence.py:61` | 指向真实行；改为 EOF 之后 | 合法 `0`；越界 `2/E_ARCH_EVIDENCE_LINE` | `02:1`、`02:11`；C.5 实读原行 | 文件和行有门；不证明内容语义 |
| 102 只读计划写出的现状拒 | `arch_contract.py:65`、`arch_evidence.py:43` | `kind=plan`；改用派工 prompt、声明 `code` | 前者 `2/E_ARCH_PLAN_ONLY_CLAIM`；后者实测 `0` | `02:9`；`dispatch/C4/prompt.md:1` | 可绕过，P1-2 |
| 103 固定时钟双跑字节一致 | `arch_drivers.py:51` | 固定同一 `today` 双跑 | `stable_view` 相等；候选 CLI 双跑 `0/0` | `tests/test_arch_drivers.py:43`、`02:24` | 两项均成立；不等于全链注入时钟 |
| 103 无优先级拒 | `arch_drivers.py:26`、`arch_register.py:228` | 从一个驱动删 `priority` | `2/E_ARCH_DRIVER`；两入口同码、零事件零快照 | `02:2`、`07:1` | 有门 |
| 103 无冲突规则拒 | `arch_drivers.py:19` | 留驱动删规则；再清空驱动 | 前者 `2/E_ARCH_CONFLICT_RULE`，两入口同码；后者实测 `0` | `07:2`、`prd/PRD-0001.md:1120` | 可整体绕过，P1-3 |
| 103 未校准预算只告警 | `arch_drivers.py:45`、`arch.py:76` | 有预算、`calibrated=false` | `0/W_ARCH_BUDGET_UNCALIBRATED`，仅在 `warnings`；文本也退 `0` | `08:2`、`dispatch/C4/run/03-arch-check-after.out:29` | 有门；空预算另拒 |
| 103 检查器读系统时钟拒 | `arch_clock.py:53`、`arch_clock.py:74` | 扫描内新增／过期调用；扫描外真实检查器 | 前两者 `2/E_ARCH_CLOCK_READ`；后者随候选退 `0` | `05:2`、`05:3`、`drawing_task.py:139` | 部分有门，P1-4 |
| 104 全部模块映射 | `arch_model.py:58` | 删有兄弟的映射；假 existing；planned 无目标；重复 | 均退 `2`：`E_ARCH_MODULE_UNMAPPED`／`MISSING_FILE`／`GHOST`／`DUPLICATE`（后三者同 `E_ARCH_MODULE_` 前缀） | `06:2`、`tests/test_arch_models_declared.py:27` | 正常根有门；空扫描见 P1-5 |
| 104 层闭集 | `arch_model.py:48`、`arch_layers.py:100` | 模块引用未声明层 | `2/E_ARCH_LAYER_UNKNOWN` | `02:22` | 有声明闭集门，不检查真实 import |
| 104 检查器拿 ctx | `drawing.py:220`、`check_context.py:8` | 实际调用仍传 `root`，上下文没有 `today` | 候选实测 `0`，无拒绝码 | `drawing.py:225`、`dispatch/C4/receipt.md:23` | 记一笔，P1-4 |
| 104 allowlist 外新增违反拒 | `arch_register.py:230`、`arch_register.py:232` | 自报 `violations`；不自报但源码新增越层读盘 | 自报 `2/E_ARCH_RATCHET_NEW`；真实新增读盘随候选退 `0` | `02:23`、`arch_model.py:60` | 自报门和行数门不等于架构违反门，P1-6、P1-7 |
| 104 缺反例拒 | `arch_contract.py:45`、`arch_layers.py:106` | 只删一个组件的反例，保留层反例 | `2/E_ARCH_BOUNDARY_MISSING` | `02:13` | 有门；判非空，不判反例语义 |

## B. 新门可绕过性
1. **P1-6：46 项是准确的测量，却不是独立的准入基线。** 按生产代码的 `splitlines()` 复算，当前 `>400` 的路径集合、46 个行数均完全相等。问题是对比点：`HEAD` 的 `arch_register.py` 为 **470** 行，候选 **488**；`arch_schema.py` 为 **482** 行，候选 **483**。新基线直接采用 488、483，两次本轮增长均未报。历史 `ownership.py` 登记 898 且已逾期，现在基线写 1207、due 20；保留旧正文不等于机器仍执行旧上限。`NEW` 是未列且 `>400`，`GROWTH` 是超过登记行数，`OVERDUE` 是仍超限且 `current_rev > due`；不是等于 due 就拒。本次注入 rev21 得 46 条逾期。见 `arch/ratchet.json:7`、`arch/ratchet.json:137`、`arch/ARCH-0001.rev19.md:534`、`src/codist/arch_review.py:281`。
2. **P1-4：时钟清单的三条是真的，范围不完整。** 六个 `CHECK_MODULES` 加 `portability`，不是所有运行中的检查器。三条分别是 `checklist.py:1209`、`checklist.py:1228`、`portability.py:119`；注入 rev21，三条均报 `E_ARCH_CLOCK_READ`。但 `drawing_checks.py:149` 真会调用 `drawing_task.py:105`，后者在 `drawing_task.py:61`、`drawing_task.py:379` 仍有墙钟回退；PRD 检查也有 `prd.py:187` → `prd.py:210`。扫描器对缺失文件还直接跳过。见 `src/codist/drawing.py:77`、`src/codist/arch_clock.py:67`、`arch/clock-allowlist.json:1`。
3. **P1-5：空目录／缺目录不是 fail-closed。** 对真实块给缺失源码根，得到 99 条 `E_ARCH_MODULE_MISSING_FILE`；同一根只留目标已背书的 planned 模块，实测 `check_completeness` 返回 `[]`。空目录和缺目录都被 `glob` 折成空集，没有“源码集合不可确认”判据。见 `src/codist/arch_model.py:60`、`src/codist/arch_model.py:78`。
4. **P1-2：证据门既误放又误拒。** `dispatch/C4/prompt.md:1` 标 `code` 实测退 `0`；在本 Windows 工作区把目录拼成 `DOCS/M2-INPUT-GAPS.md` 也退 `0`。反过来，把真实 `docs/plan.milestones.json:1` 作为“已物化计划”的 `artifact`，却退 `2/E_ARCH_PLAN_ONLY_CLAIM`。普通 ADR 引文不在 `current_state[].evidence[]`，不受此门误伤；误伤的是用合法产物证明现状。见 `src/codist/arch_evidence.py:20`、`src/codist/arch_evidence.py:43`、`src/codist/closure.py:52`。

## C. ARCH rev20 内容诚实性
1. **继承字段核对通过。** 去掉新增字段后，16 个组件、97 个旧模块及其顺序和归属、10 个旧驱动、层、technology、build_buy、ADR、conflict_rule、PRD pin 均与 rev19 相同。`forbidden_edges`、`ceilings` 在两版机器块中都**不存在**，不能写成“已继承两项机器规则”。见 `arch/ARCH-0001.rev19.md:1029`、`arch/ARCH-0001.md:1149`、`dispatch/C4/report.md:14`。
2. **P1-8：V1–V12 对得上，G-2 的期限却不能称为原样继承。** V1–V12 均沿用 `supervisor/M3`；V5 原有的 M2 逾期也应保留可见。rev19 总述提过 G-2/M3，但逐项表明确写 **G-2 = S2/A5**，另一行 **G-3 = CheckContext/S3/M3**。rev20 把剩余 ADR 接线与 ctx 合并成 G-2/M3，没有记录选择哪个期限、谁批准改期。见 `arch/ARCH-0001.rev19.md:345`、`arch/ARCH-0001.rev19.md:392`、`arch/ARCH-0001.rev19.md:630`、`arch/ARCH-0001.md:2405`。
3. **同属 P1-8：迁移形状对，来源不对。** `step=1…5` 连续，五个 `M3` 单调不减。但 §5 是三步提交顺序；T1–T5 是 §12.1 的**目标**，其中 T1 已达成、属 A4；真正的迁移切片是 §12.2 的 **S1–S6**。五行只有 ID、步号、owner、期限，不能证明迁哪条旧路径。见 `arch/ARCH-0001.rev19.md:413`、`arch/ARCH-0001.rev19.md:617`、`arch/ARCH-0001.rev19.md:637`、`arch/ARCH-0001.md:2411`。
4. **P1-7：文件映射齐全，层归属不全可信。** 实数是 **8 个旧漏项 + 2 个新模块**，不是 9 个旧漏项；现有 99、planned 8，八个均匹配 §2.3 的组件／层且有 M7 目标背书。新增的 `arch_clock` 归 io、`arch_contract` 归 domain 合理；旧漏项中 `code_registry` 却标 domain，而实际导入 `closure`、`milestones`、`plan`。更直接的是，原标 domain 的 `arch_model`、`arch_ratchet` 本轮新增扫盘／读 JSON，既不属于旧 V12 的唯一例外，也没被机器挡住。见 `arch/ARCH-0001.md:318`、`arch/ARCH-0001.md:1683`、`arch/ARCH-0001.md:2290`、`src/codist/code_registry.py:34`、`src/codist/arch_ratchet.py:27`、`src/codist/arch_model.py:60`。
5. **证据类型与抽样通过。** 12 个现状断言共 28 个引用，全部指向 `.py` 且标 `code`；没有 registry 文件引用，故没有可验证的 `artifact` 样本。五处原行分别是：`src/codist/arch_schema.py:29` 定义 `@4`、`src/codist/arch_register.py:450` 写快照、`src/codist/arch_register.py:467` 追加事件、`src/codist/milestones.py:435` 调影响面门、`src/codist/arch_register.py:231` 调时钟门。不是仅仅“行号未越界”。引用表始于 `arch/ARCH-0001.md:1942`。

## D. 既有判据是否被削弱
1. **未见删除旧行为断言或放宽 expected 集合。** `git diff -- tests/` 中，`arch_support` 仅重命名历史构造器；`design_chain_support`、e2e、register、schema 升夹具；版本测试把当前版从 `@3` 移到 `@4`，补了真实 rev19 只读和拒 `@5`，注册测试还新增快照内版号断言。但 e2e 的 planned-only 夹具不能证明空目录安全。见 `tests/arch_support.py:32`、`tests/design_chain_support.py:23`、`tests/test_arch_e2e.py:16`、`tests/test_arch_register.py:98`、`tests/test_arch_schema_versions.py:57`。
2. **版本分支正确。** 实测 `@3` 普通 `validate` 得 `E_ARCH_SCHEMA`、`validate_read` 得 `[]`；`@5` 两者都得 `E_ARCH_SCHEMA`。`check_v4` 仅在 `schema == SCHEMA` 触发；`DECLARED_SCHEMAS` 用于声明层和 PRD pin，不赋予注册资格。见 `src/codist/arch_schema.py:412`、`src/codist/arch_schema.py:430`、`src/codist/arch_register.py:76`。
3. **未发现生产调用方把 warning 当 block；有一个 P2 不对称。** CLI 用分栏的 `check_report`；`prd_revision`、`drawing_arch_pin` 不调用 `arch_register.check_file`。直接测试调用方按码、路径、severity 或特定负例断言。**P2-1：** `register_file` 不加 `budget_warnings`，故不会误拒 D8，但注册结果会漏掉同输入的预算告警。`07` 只证明两个驱动阻塞码一致，不证明所有结果一致。见 `src/codist/arch_register.py:242`、`src/codist/arch_register.py:252`、`src/codist/arch_register.py:398`、`tests/test_arch_v4_gates.py:102`、`tests/test_m5b_checks.py:1600`。
4. **P2-2：最终收据仍互相矛盾。** `receipt.md` 仍称生产 JSON 待授权、又称 `09` 退出 1；当前 `08` 已分栏，当前 `09` 是 **23 项通过、exit 0**。这是收据过期，不是测试失败。见 `dispatch/C4/receipt.md:11`、`dispatch/C4/receipt.md:16`、`dispatch/C4/run/09-target-tests.out:4`、`dispatch/C4/report-r3.md:6`。

## E. 两个设计选择
1. **事件封套 `@3`、快照内容 `@4`：接受。** 账本按封套标记强制要求 `snapshot`；重建和影响面消费者也用它识别带快照事件。实际内容版本从快照解析，并校验快照字节 hash 和机器块 hash。直接把 payload 标成 `@4` 反而违反现有 ledger 契约。见 `src/codist/ledger_core.py:679`、`src/codist/arch_snapshot.py:104`、`src/codist/arch_snapshot.py:140`、`src/codist/arch_impact.py:820`、`tests/test_arch_register.py:98`。
2. **CheckContext 列 gap：作为欠账属实，作为 AC-104.3 验收不成立。** PRD 允许存量违反按棘轮偿还，却明确要求**新增检查器违反即拒**。当前不仅旧入口还传 `root`，新时钟检查器也直接接收 `root` 并读盘。不能靠多写一条 `supervisor/M3` 把该分句算绿。见 `prd/PRD-0001.md:1131`、`src/codist/drawing.py:225`、`src/codist/arch_clock.py:40`、`dispatch/C4/receipt.md:23`。

## 建议的最小修复面
1. **P1-1 minimal：** 让推进门能核对“此项目已选 minimal”的权威记录，并用缺记录、缺理由、4 组件分别证明里程碑确认和出图都拒；保留 `evaluate.py:242` 的单元判据。
2. **P1-2 现状证据：** 在 `arch_evidence.py:37` 按规范化路径和可验证的证据来源判类型，允许可核验的已注册产物，并为棕地候选增加“删除全部现状仍通过”的反例。
3. **P1-3 驱动：** 在 `arch_drivers.py:15` 拒绝空驱动集，用“清空驱动并删冲突规则”补共享入口负例。
4. **P1-4 ctx／时钟：** 从真实检查调用链覆盖 `drawing_task` 等入口；对新增检查器强制消费注入的 ctx／today，只对已登记旧调用保留精确、有期限的例外。
5. **P1-5 完整性：** 在 `arch_model.py:58` 区分“成功获得文件集”和“源码根缺失／空／不可读”，用全 planned 块验证后者必拒。
6. **P1-6 规模棘轮：** 从变更前受控版本取基线，把 470→488、482→483 和旧逾期债逐项判定；需放行的由独立批准记录授权，不从候选重算上限。
7. **P1-7 层与违反：** 把扫盘放到 io 边界，修正 `code_registry` 的归属或依赖，并用真实源码和已确认 V 基线比新增违反，不依赖候选填写 `violations`。
8. **P1-8 迁移与期限：** 对照 `arch/ARCH-0001.rev19.md:625` 重建 G-2/G-3 与 S 切片的对应关系，保留原期限、逾期及改期批准，再提交 rev20 复评。