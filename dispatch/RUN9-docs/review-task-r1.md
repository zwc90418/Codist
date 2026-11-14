# RUN9-docs 只读评审（r1）

你是评审者。本轮**只改文档**，不改任何判定代码。请**只读**审查：不要跑测试套件、不要跑
`drawing check`、不要写文件、不要改代码、不要做 Git 提交。可以读文件、读源码、用
`git diff` / `git status` 核对改动范围。

## 背景

RUN9 冷启动沙箱（工具=当前 HEAD）没能把图画进注册：`drawing check` 终态 6 条 finding
（`E_MODULE_UNREACHABLE`×1、`E_WIRING_UNREACHABLE`×1、`E_STEP_INTENT`×4），另有 4 条
`covers` warning；`review check` 只回 `records=ok`，冷启动 agent 拿不到语义评审结论。
督导已判定：六条 finding 里没有一条是“检查器错了”，是文档没教会。

本轮只补四处教学缺口，**不许改判定代码、不许放宽任何门**：
1. `docs/DRAWING-CODES.md` §8.15 表后新增「包初始化不是模块」；
2. `docs/DRAWING-CODES.md` §8.21 表前新增「怎么让 run.cmd 走到点名的边」；
3. `skills/codist-review/SKILL.md` 新增「M6 评审：能做什么 / 不能做什么」；
4. `skills/codist-drawing/SKILL.md` 第 7 步下新增两条指路（只指路，不复制判定细节）。

## 要读的文件（全部只读）

- `docs/DRAWING-CODES.md`：新增的两个 `###` 小节；同时确认原有码表行没有被改动。
- `skills/codist-review/SKILL.md`、`skills/codist-drawing/SKILL.md`：新增段落。
- `src/codist/drawing_checks.py`：`_step_runs_edge`、`_command_prefix`、
  `_endpoint_commands`、`_command_code`、`_mentions`、`_check_step_intent`、
  `_check_red_is_test`、`check_wiring_reachable`。
- `src/codist/drawing_relations.py`：`_check_modules`。
- `src/codist/review.py` 的 `command_check` / `_record_findings`，以及
  `src/codist/review_schema.py` 的 `REPORT_FIELDS` / `validate_report` /
  `check_release_basis`，核对 review skill 的说法。
- `git diff --stat` / `git diff`（只读）：确认本轮只改了上述三个文件，且没有改
  `src/`、`tests/`、`prd/`、`arch/`、`drawings/`、`ledger/`、`reviews/` 或其它 skill。

## 必查四条

### ① 新增内容与真实判定是否逐条一致

重点核对下面两段，不要凭印象：

- **入口边**：`_step_runs_edge` 先对 `invoke` 与 `e2e.cmd` 做 `command_key` 全等比较；
  不等时取候选命令的 `_command_prefix`（去掉 `{python}`、跳过开头旗标、收集到旗标/可选段
  之前的前两个 token），要求这两个 token 都在**去注释后的命令**里按 `_mentions` 匹配。
  检查码表是否准确写成“与 `invoke` 或 `e2e.cmd` 命令前缀一致”“两个 token 作为独立词出现”
  “整条命令相同也算”，有没有漏掉 `e2e.cmd` 这条路。
- **wiring 节点**：代码要求 `_mentions(code, module) and _mentions(code, symbol)`，即模块名
  与符号名都出现；`_mentions` 对不带 `#`/`:` 的名字用词边界匹配。检查码表是否写成
  “必须同时出现模块名与符号名”，是否误写成“必须逐字写 `module#symbol`”。
- **反例**：`{python} -m unittest tests.test_ledger_main` 不算走到 `ledger#main`；
  `'{python} -c "…" # codist.demo run'` 也不算（注释不执行）。检查码表是否逐字写清，
  并确认下划线粘连导致 `ledger`/`main` 不被当成独立 token 的解释与代码一致。
- **样板**：两段 JSON 样板是否真能同时通过 `_check_step_intent` 与 `_check_red_is_test`。
  只读推理即可（例如入口样板是否与某入口的 `e2e.cmd` 逐字相同；wiring 样板的测试模块路径
  是否同时带出模块名与符号名），不要运行测试。
- 另外核对：码表是否误把 `E_STEP_INTENT` 说成只约束 red（它也判 green 的 expect/exit）；
  本轮新增文字有没有把“检查器会做”写成“检查器不会做”或反过来的地方。

### ② 有没有把判定细节复制进 skill（应只在码表里）

- `skills/codist-drawing/SKILL.md` 只应新增 2–4 行指路：red 步怎么表达、包初始化不要单列
  模块，并指向 `docs/DRAWING-CODES.md` 的对应小节；不应出现码表、字段表、判定算法或
  反例清单。
- `skills/codist-review/SKILL.md` 按任务要求列出报告的最低义务（`input` / `coverage` /
  `findings` / `conclusion` / `brief` / `ac_verdicts` 等），但不应出现字段表、JSON schema、
  码表或逐字段枚举；精确形状应留给 `review_schema.py`。请判断当前写法是“最低义务说明”
  还是“复制判定细节”，并给出具体行号。
- 检查两个 skill 是否仍满足：每片 ≤200 行；`codist-review` 不重复码表，`codist-drawing`
  不重复 `E_STEP_INTENT` 的判定细节。

### ③ 有没有顺手放宽任何门或改代码

- 用 `git diff` / `git status` 确认改动只落在允许的三个文件；`src/`、`tests/`、`prd/`、
  `arch/`、`drawings/`、`ledger/`、`reviews/` 与其它 `skills/*/SKILL.md` 必须零改动。
- 码表原有 `| 码 | 组 | fix | 归属任务 |` 行必须逐字不变（本轮只加 prose 与示例）。
- 检查新增文字有没有“放宽”口径：例如把 `E_MODULE_UNREACHABLE` 的接线要求说成可选、
  把 `E_STEP_INTENT` 的边匹配说成“名字像就行”、把 `check` 的 `records=ok` 说成可放行、
  或建议为过门补假 wiring/假模块声明。
- 本轮不允许任何判定代码或测试改动；若发现，按 P0 报。

### ④ `E_MODULE_UNREACHABLE` 段落是否说清“包初始化不占 module id”

- 是否明确：`architecture.modules[].id` 必须能被 wiring 的 `module#attr` 端点触达；
- 是否明确：`__init__` 是包初始化、没有可接的 `module#attr` 端点，单列 `id=__init__`
  会同时触发 `E_MODULE_UNREACHABLE` 与 `E_WIRING_UNREACHABLE`；
- 是否明确：包的实际能力按**文件级模块 id** 声明（如 `ledger`、`review_checks`）；
- 是否明确：包初始化只体现在 `modules[].path_prefix`，不要单独占一条 `id=__init__`；
- 检查“不给它编造 `__init__#...` 假边时”这一限定是否与 `drawing_checks.py` /
  `drawing_relations.py` 的真实行为一致，有没有把“必然”说成绝对而代码存在反例，或反过来
  把门说松。

## 不要做

- 不跑 `unittest` / `pytest` / `codist.drawing check`（会挂死，也不属于只读评审）。
- 不修改任何文件；不把“建议改检查器”当作本轮修复。
- 不因为文档没提到某个边角就要求扩写整张码表；只报本轮四处改动范围内的 P0/P1/P2。

## 输出

逐条给证据（`文件:行号` + 原文/代码引用），按 P0/P1/P2 分级；最后一行写计数：

```text
P0=0 P1=0 P2=0
```

没有 finding 就明确写 `0/0/0`，不要用“基本没问题”代替计数。
