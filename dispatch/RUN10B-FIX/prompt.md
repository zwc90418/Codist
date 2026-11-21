# RUN10B-FIX：补齐 RUN10 评审剩下的两条 skill 教学 P2（S-01 / S-02）

你是本仓施工 worker。只修**两片 skill 的教学缺口**与其锁定测试；不跑冷启动实验、
不改工具、不改码表、不写 Git。修完写 `dispatch/RUN10B-FIX/report.md` 与 `receipt.md`，停下等督导复审。

## 事实（可复核，不要凭记忆）

- RUN10 的两轮独立只读评审已把图纸残余修到 0/0/0，但保留两条 **skill 教学 P2**：
  - **S-01**：`skills/codist-drawing/SKILL.md` 没有集中指引当前 `@7` 的必读判据。
    负例码并集、case 点名、生产消费顺序、`e2e.covers` 精确出口分散在遗留
    `skills/codist-flow/SKILL.md` 与 `docs/DRAWING-CODES.md`；路由片又要求一次只加载一片。
  - **S-02**：`skills/codist-review/SKILL.md` 没有教“三轴必须由机器事实计算”。
    `review_model.axes(root, type, artifact)` 从制品与账本推导 `type/mode/stage`，
    报告只能被 `check_axes` 核对，不能覆盖。
- 评审原文：`dispatch/RUN10/codex-r1.md` 的 S-01/S-02，`dispatch/RUN10/codex-r2.md` 的
  “P2 / S-01 / S-02”。行号以**当前工作树**为准，评审里的 `plugins/codist/skills/...`
  在本仓对应 `skills/...`。
- 操作员 2026-11-21 决定：先修这两条，再跑 RUN10B（冷启动由 supervisor 代签）。
- 修复模型：`gpt-6.2-sol` / high；复审由督导另发 `gpt-6.2-astra`。

## 目标

让一个只加载 `codist-drawing` 的冷启动作者，不翻 flow 也能知道 `@7` 会拒什么、
写完前要逐条对照什么；让一个只加载 `codist-review` 的评审者知道三轴从哪来、
为什么报告不能自己写 `delta` / 某个 stage、以及 `input` / 形状 / 覆盖 / 放行依据四件事的区别。

**链接契约，不复制契约。** 码表、字段表、schema 仍只在 `docs/DRAWING-CODES.md`
与校验器里；skill 只写“去哪读、先查什么、怎么判”。

## 要改的文件（只许这些）

1. `skills/codist-drawing/SKILL.md`
2. `skills/codist-review/SKILL.md`
3. `tests/test_skills_inventory.py`
4. `dispatch/RUN10B-FIX/**`（题、证据、报告、收据）

## 合同

### 1. `codist-drawing`：新增“当前 `@7` 必读判据”小节

放在“写图顺序”之后、“交付物是边界”之前，标题用 `###`，正文**不超过 20 行**。
必须逐字包含下列锚点（工具测试会锁）：

- `docs/DRAWING-CODES.md` 的 §8.16、§8.21、§8.22（写章节号，不复制表格）；
- 码名：`E_STEP_RED_NOT_TEST`、`E_WIRING_NO_NEGATIVE_CODE`、`E_AC_CASE_UNPROVEN`、`E_E2E_MISMATCH`；
- “同一条命令”转绿；
- “全仓错误码并集”与“码在闭集里不等于这条边真会返回它”；
- `AC-xx/cN` 点名；
- `depends_on` 传递闭包 / `produces[].step` 严格早于消费；
- `e2e.target` / `e2e.cmd` / `e2e.covers` 三件套的精确形状，且 `covers` 只是声明。

写法要求：

- 先给 4–5 条**可执行对照项**（每条一句话 + 会报的码），再给一行“完整语义与反例见
  `docs/DRAWING-CODES.md` §8.16/§8.21/§8.22 与 `skills/codist-flow/SKILL.md` 的「写证据」节”。
- 明确“一次只加载一片”：本片够你写完并过 `--stage list`；要照抄样板才去 flow。
- 不新增 JSON 机器块、不新增码表行、不复制字段表（`doctor._contract_offenders` 必须为空）。
- 整片仍 ≤ **200 行**（`doctor.SLICE_MAX_LINES`）。

### 2. `codist-review`：新增“三轴是机器事实”小节

放在“M6 评审：能做什么 / 不能做什么”之后、“图纸四问”之前，标题用 `###`，正文不超过 18 行。
必须逐字包含：

- `axes(root, type, artifact)` 或 `review_model.axes`；
- `check_axes`；
- “不能覆盖”；
- `mode`：有已注册上一版才是 `delta`，否则 `baseline`；
- `stage`：来自账本事实，不是报告自述；
- 不一致的后果：缺 `mode/stage` 报 `E_FIELD_MISSING`，虚报 `delta` 或 stage 不符报
  `E_FIELD_OUT_OF_RANGE`（以 `review_model.check_axes` 为准）；
- 四件事分开：`input` 材料哈希清单与上游 pin、`validate_report` 的形状校验、
  `coverage` 四面与全部 AC、`check_release_basis` 的放行依据；`records=ok` 只说明扫到的
  文件形状没坏。

写法要求：只读获取方式写 `{python} -m codist.review ...` 的真实子命令（先跑
`py -m codist.review --help` 确认；没有 axes 子命令就写
`{python} -c "from codist.review_model import axes; ..."` 的只读探针，或指向
`review_model.py` 的函数签名）。不复制 `REPORT_FIELDS` 字段表。

### 3. 锁定测试（`tests/test_skills_inventory.py`）

在 `SkillInventory` 里新增两个测试，沿用现有 `ROOT` 与读取方式：

- `test_c11_drawing_skill_carries_at7_criteria`：断言 `skills/codist-drawing/SKILL.md`
  含 `E_STEP_RED_NOT_TEST`、`E_WIRING_NO_NEGATIVE_CODE`、`E_AC_CASE_UNPROVEN`、
  `E_E2E_MISMATCH`、`DRAWING-CODES.md`、`同一条命令`。
- `test_c12_review_skill_teaches_machine_axes`：断言 `skills/codist-review/SKILL.md`
  含 `axes(`（或 `review_model.axes`）、`check_axes`、`不能覆盖`、`E_FIELD_OUT_OF_RANGE`。

不要改现有测试的断言；不要放宽 `doctor.check_skills`。

## 验证（证据落到 `dispatch/RUN10B-FIX/run/`）

依次跑并把 stdout/stderr 写进带序号的文件：

1. `py -m codist.doctor --skills` → `01-doctor-skills.out`
2. `py -m unittest tests.test_skills_inventory -v` → `02-skills-inventory.out`
3. `py -m unittest tests.test_skill_tutorial_matches_tool -v` → `03-skill-tutorial.out`
4. `py -m unittest tests.test_worker_contract -v` → `04-worker-contract.out`（只需证明没碰坏）
5. 报告里贴每片的 `lines` 与 `doctor._contract_offenders` 为空的证据。

如果有红：只改上述三个文件，不删测试、不放宽断言；改不动就停并写清卡在哪条。

## 边界

- 不改 `src/`、`docs/`、`prd/`、`arch/`、`drawings/`、`ledger/`、`reviews/`、`run/`。
- 不改 `skills/codist-flow/SKILL.md`、`codist-router`、`codist-supervisor`、`codist-prd`。
- 不写 Git；不跑 RUN10B；不发起评审；不嵌套 codex。
- 不把“教学缺口”修成“复制码表”：新增行只许指向契约，不许出现码表行/字段表/`"schema"`。

## 报告与收据

- `dispatch/RUN10B-FIX/report.md`：首行 `STATUS: done`；≤1 屏；写清改了哪几段、
  新增测试名、5 条命令的退出码、两片行数、`_contract_offenders` 为空、未证明事项。
- `dispatch/RUN10B-FIX/receipt.md`：逐条命令 + 退出码 + 摘要；引用新增小节的行号范围。
- 写完就停，等督导复审。
