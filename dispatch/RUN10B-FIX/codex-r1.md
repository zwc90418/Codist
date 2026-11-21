**fail — P0：0，P1：0，P2：2，P3：2。** S-02 可以关闭。S-01 已补齐负例码、case 点名和 `e2e.covers` 的核心指引，但红灯退出码的归因有误，同任务交付物级消费还缺一条会阻断 `list` 的规则。

**1. S-01：单片写图**
- **红灯：写法够，拒绝码归因错。** `skills/codist-drawing/SKILL.md:105` 要求真测试、点名断言、非零退出、同一命令转绿，这个写法受支持。但反例是：保留第 92 行示例的测试命令和断言，只把 `expect_exit` 改为 `0`。此时 `@7` 报 `E_STEP_INTENT`，另有 `E_RED_EXPECT_ZERO`，**不会仅因零退出报** `E_STEP_RED_NOT_TEST`。见 `src/codist/drawing_checks.py:500`、`src/codist/drawing_checks.py:1781`、`src/codist/drawing_checks.py:1826`。
- **负例码并集：够。** `skills/codist-drawing/SKILL.md:106` 正确区分缺码、闭集外的码和实际返回的码。校验器接收 `KNOWN_REJECT_CODES`，并不执行负例证明这条边返回该码。见 `src/codist/drawing.py:207`、`src/codist/drawing_checks.py:1595`、`docs/DRAWING-CODES.md:495`。
- **case 点名：够。** `skills/codist-drawing/SKILL.md:107` 给出受支持的 `AC-xx/cN` 写法，明确是**本任务**的 `expect` 覆盖认领的每个 case，而非全图点名一次。漏项报 `E_AC_CASE_UNPROVEN`；反向点到不存在或不属本任务的 case 报 `E_STEP_CASE_UNKNOWN`。两者都不是运行时执行证明。见 `src/codist/drawing_checks.py:1725`、`docs/DRAWING-CODES.md:503`。
- **生产消费：跨任务够，同任务不够。** `skills/codist-drawing/SKILL.md:108` 正确写了“一个合规生产者即可”、跨任务看 `depends_on` 传递闭包、同任务**步骤消费**看严格先后。但同任务**显式交付物级 `consumes`** 没有消费步号，仍须有显式 `produces[].step`；仅声明产物、不填 `step`，不能自证。`step` 填本任务的 `run.id`，不是数字 `n`。见 `src/codist/drawing_artifact.py:157`、`src/codist/drawing_artifact.py:375`、`src/codist/drawing_artifact.py:390`。这一分支在 `skills/codist-flow/SKILL.md:207` 写清了，drawing 片没有。
- **`e2e` 三件套：够。** `skills/codist-drawing/SKILL.md:109` 区分同签名直通与 covers 出口。后者要求单个 `tests.` 点分目标、无空段或尾点；`cmd.strip()` 精确等于 `{python} -m unittest <target>`，不能加 `-v`；`covers.strip()` 等于入口模块或以 `模块.` 开头。符合时只是声明并产生 warning，不证明实际覆盖。见 `src/codist/drawing_selfproof.py:328`、`src/codist/drawing_selfproof.py:342`、`src/codist/drawing_selfproof.py:385`。未发现新增小节教了不受支持的 covers 命令。
- **契约边界：够。** 两片新增的是对照项、码名和权威出处，没有新增码表行、字段表或机器块。与 `src/codist/doctor.py:397` 的模式及 `src/codist/doctor.py:715` 的逐行检测一致。**单片不等于不读契约**；而 `skills/codist-drawing/SKILL.md:113` 的“足够过 list”不能作为实跑结论，`dispatch/RUN10B-FIX/report.md:8` 也明确未证明冷启动。

**2. S-02：三轴准确**
- `skills/codist-review/SKILL.md:46` 与 `src/codist/review_model.py:476` 一致：调用者按制品选择 `type`，`axes(root, type, artifact)` 不接收报告。`mode` 取决于是否存在**低于本次目标修订号**的已注册版本；`stage` 来自经校验的账本事件。见 `src/codist/review_model.py:520`、`src/codist/review_model.py:293`、`src/codist/review_model.py:396`。
- `skills/codist-review/SKILL.md:48` 所列拒绝码正确。`check_axes(root, type, artifact, declared)` 重算再比较：缺 `mode` 或 `stage` 是 `E_FIELD_MISSING`，虚报 `delta` 或阶段不符是 `E_FIELD_OUT_OF_RANGE`。没有把报告说成可以自证。见 `src/codist/review_model.py:548`。
- `skills/codist-review/SKILL.md:52` 正确区分四件事：`input` 标识材料哈希与上游 pin；`validate_report` 校形状；`coverage` 要对外部 scope 逐项核，图纸还要对全部 scope AC 给 verdict；`check_release_basis` 判报告是否具备放行依据。尤其不能反推“release basis 通过就已逐项核全”：它对 coverage 只拒四面全空，逐项核对另在 `bind_inputs`。见 `src/codist/review_schema.py:830`、`src/codist/review_schema.py:944`、`src/codist/review_checks.py:501`、`src/codist/review_rubric.py:1517`。

**3. 锁定测试**
`tests/test_skills_inventory.py:126`、`tests/test_skills_inventory.py:139` 都是对整片文本做 `assertIn`。有意义，但只锁定**指定教学词仍在**，不锁定它们在新小节内，更不证明码与条件配对正确。即使保留关键词并写错红灯归因，测试也能通过。相对 HEAD 只有新增断言，没有放宽旧断言；两项接在本类 C10 后，命名、读取方式及位置与 `SkillInventory` 一致，也符合 `dispatch/RUN10B-FIX/prompt.md:81` 的测试合同。

**4. 修改边界**
`git diff HEAD --name-status` 只列出指定两片和 `tests/test_skills_inventory.py`。没有 `docs/DRAWING-CODES.md`、`src/`、其它 skill、`prd/`、`arch/`、`drawings/` 或 `ledger/` 的已跟踪差异。独立按当前文件计数，drawing **165 行**、review **137 行**，均 ≤200，与 `dispatch/RUN10B-FIX/run/05-slice-contract.out:1` 一致。工作区另有未跟踪的 `dispatch/` 证据及其他任务目录；不能把“三文件 diff”说成“整棵工作树只有三项变化”。

**5. 残余与修法**
- **P2-1｜红灯拒绝码。** `skills/codist-drawing/SKILL.md:105`：把括号拆开，明确“命令不是真测试或非空 `expect` 未点名断言 → `E_STEP_RED_NOT_TEST`；`expect_exit=0` → `E_STEP_INTENT`，另报 `E_RED_EXPECT_ZERO`”。依据：`src/codist/drawing_checks.py:500`、`src/codist/drawing_checks.py:1840`。
- **P2-2｜同任务显式消费。** `skills/codist-drawing/SKILL.md:108`：补一句“同任务自证时，`produces[].step` 填生产步的 `run.id`；步骤消费按 `n` 严格早于，交付物级消费无步号但仍须任一有效生产步”。依据：`src/codist/drawing_artifact.py:201`、`src/codist/drawing_artifact.py:375`。
- **P3-1｜其它 `@7` 自查入口。** `skills/codist-drawing/SKILL.md:112` 已链接权威章节，不必复制表。可给 §8.21 加几个查阅关键词：交付物归宿、`created` 覆盖、技术选型、接线可达、`touches` 闭集；给 §8.22 标明“错点 case 是拒绝，复用负例命令是 warning”。依据：`docs/DRAWING-CODES.md:483`、`docs/DRAWING-CODES.md:502`。
- **P3-2｜三轴异常排查。** `skills/codist-review/SKILL.md:48` 的摘要正确但非穷举。可加一句排查指路：先看 `revision_source` / `previous_revisions`；图纸进度看事件归属及最后一次收口或重开；报告 `type` 冲突是 `E_TYPE_MISMATCH`，机器读取失败应保留原拒绝，不能手填 `baseline`。依据：`src/codist/review_model.py:269`、`src/codist/review_model.py:437`、`src/codist/review_model.py:562`。

**6. 证据与只读声明**
已只读核对 `report.md`、`receipt.md` 和 `run/01`–`05` 原文：01 记录 32 条 CLI 引用可解析；02 记录 65 项通过，含 C11/C12；03 记录 26 项通过；04 记录 178 项、1 个符号链接子测试跳过；05 记录两片行数及空 offenders。**我没有跑测试套件、RUN10B 或会写盘的 codist 命令，没有改文件、写账本或发起第二轮评审。** 没有把 `records=ok`、关键词命中或空 offenders 当作语义放行。

**不建议督导按现状提交；先修 drawing 片的两条 P2，review 片和现有测试不必返工。**