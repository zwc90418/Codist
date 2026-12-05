# RUN7 判定：上一轮修复方案「方向对、两处选错了判据的落点」

**结论**：RUN6 的 11 条问题里，**4 条修好**（#1 checklist 三位编号、#2/#7 `full` 语义文案、
#9 派工提示、#11 报告计数可复算），**2 条 P1 合同缺口没修**（#3 red 表达力、#4 负例只证文本），
其中 #4 **被新判据硬化成新问题**；#5/#6/#8 三条 P2 仍在。同时 RUN7 暴露 **2 条新问题**，
两条都属于「判据可过、语义退化」，正是"按过门反推"的信号。

## 1 实验变量（与 RUN6 只差两个）

| 项 | RUN6 | RUN7 |
|---|---|---|
| 前缀 | run5 的 04 开工态（ledger seq1-4，`last_hash 214263b9…`） | 同一份（`build7.py` 从 run5 派生） |
| 提示词 | `run/04-drawing.prompt.md`（工作目录 run6） | 同一份（工作目录 run7） |
| `tool/src` | HEAD@RUN6，86 文件，`3a8e0456…` | HEAD@RUN7，86 文件，`fb6e8a54…` |
| skill / 码表 | HEAD@RUN6 | HEAD@RUN7（含 PRE-M6 的 red/负例/case 教学与 `@7` 六条证据判据） |
| 去污染 | 删 run5 阶段 4 叙述 | 同上，另删 run5 `gates.log` 里 12 行阶段 4 记录（否则冷启动会读到"别人做过 04"） |

## 2 结果（督导独立核验过的，不是自述）

| 项 | RUN6 | RUN7 |
|---|---|---|
| 注册 | rev1–rev4（seq5–8） | rev1–rev3（seq5–7），当前 rev3 `fcf90ee7…` |
| 规模 | 7 任务 / 30 步 / 25 交付物 | 7 任务 / **64 步** / 22 交付物 |
| 范围 | 10 REQ / 13 AC / 26 case | 10 REQ / 13 AC / 26 case（codex 复核原命令与退出码未变） |
| 接线 / 入口 | 14 / 4 | 13 / **13** |
| 首轮 `--stage list` | exit 2（6 类结构码） | exit 2（**4 类 39 条**：`E_STEP_INTENT 6`、`E_DONE_WHEN_NO_FAIL 7`、`E_STEP_CONSUMES_BEFORE_PRODUCE 26`、`W_ARTIFACT_UNUSED_EXEMPT 1`） |
| 终态 | list/full exit 0 | list/full exit 0，只剩 1 条 `W_ARTIFACT_UNUSED_EXEMPT`（督导复跑确认） |
| 门禁调用 / 非零 | 11 / 2 | 7 / 1（`gates.log` 7 行，逐行可复算） |
| 新证据判据误报 | — | 六条 `@7` 证据码**一条都没有误报**（red 全 `-m unittest` + AssertionError，26 case 全被步骤点名） |

## 3 逐条判定（RUN6 → RUN7）

| # | RUN6 问题 | 判定 | 依据 |
|---|---|---|---|
| 1 | checklist 只认两位 AC 编号 | **修好** | RUN7 首轮 list 无 `E_CHECKLIST_DANGLING`；失败码换成 intent/done_when/consumes |
| 2 | skill 称 `full` 会跑证据命令 | 未复现 | 报告与门禁行为一致，无误解痕迹 |
| 3 | red 必须走到真实 EP/W 边，写不出单元级 red | **没修，形态变了** | red 全改成 `-m unittest`（合法），代价见新问题 N2 |
| 4 | 负例只靠命令文本，静态证不了内部边 | **恶化成 N1** | 新判据强制 `negative.error_code ∈ DRAWING_CODES`，而账本码不在该闭集 |
| 5 | 教程缺 `resolution_by`/`tech`/`triggers` | 未触发，无法判定 | 本图 0 处 `resolution_by`/`triggers`、1 处 `tech` |
| 6 | task 级 `scope.modules/path_prefix` 不在闭集 | 仍在 | codex r3 P2：`SKILL.md:251` 要 `scope`，`drawing_schema.py:33` 不允许 |
| 7 | `full` 不跑证据命令、教程没讲清 | 未复现 | 同 #2 |
| 8 | 插件入口不写 `gates.log` | **仍在** | `plugins/codist/bin/codist.cmd` 仍直接退出；日志行标 `ANNOTATION (not an invocation)` |
| 9 | 派工提示写错 `drawing register` | 修好 | 本轮提示词已改，未复现 |
| 10 | 负例命令与声称的失败条件不对应 | 部分改善 | codex 复核「未发现新的声明层面无关命令」；但真实返回码仍不可证（N1） |
| 11 | 报告计数与日志对不上 | **修好** | 7/1 可复算；并主动披露 rev1 首败原始输出被同名重定向覆盖 |

## 4 新问题

| # | 级别 | 问题 | 责任 | 证据 |
|---|---|---|---|---|
| N1 | **P1** | `negative.error_code` 的闭集是 `DRAWING_CODES`，不含 `ledger_codes` 的 `E_SEGMENT_TAMPERED`/`E_HEAD_MISMATCH`/`E_CAPABILITY`；账本类负例只能统一填 `E_FIELD_MISSING`。判据从"真实返回码"退化成"闭集允许" | 工具维护者 | `drawing_checks.py:1615`、`ledger_codes.py:7-9`；RUN7 图里 `E_FIELD_MISSING` 29 处、`E_CAPABILITY` 0 处 |
| N2 | **P1** | `e2e` 必须等于 `invoke` + red 必须是 unittest，两条合起来让真实 CLI 入口无法表达：13 个 EP 全是 `-m unittest tests.test_contract_*`，`invoke == e2e` | 合同裁决 | 督导逐条读了 13 个 EP；RUN6 只有 4 个 EP |
| N3 | P2 | 首轮 39 条结构码说明教程没教「`intent`/`done_when`/`consumes` 必须先于 `produce`」 | skill 维护者 | `E_STEP_CONSUMES_BEFORE_PRODUCE 26`、`E_STEP_INTENT 6`、`E_DONE_WHEN_NO_FAIL 7` |
| N4 | P2 | skill 字段示例与 schema 冲突（`arch.id` vs `architecture.arch.arch_id`；`task.scope` 不在闭集） | skill 维护者 | codex r3；`SKILL.md:136,251` |
| N5 | P2 | 码表说方法必须按 AST 存在，实现允许 `created` 文件冷启动 | 合同文档 | `drawing_codes.py:476` vs `drawing_checks.py:1132` |

## 5 判定与建议

上一轮的修复**方向是对的**：把「负例必须绑码」「red 必须点名测试」「每条 AC 的 case 必须被步骤认领」
从建议变成机器判据，RUN7 里这三类误报确实为 0。但两处**落点选错了**：

1. 绑的码表用了**图纸码表**而不是**全仓错误码**（N1）——判据变成"闭集允许"而不是"真实返回"，
   等于把 RUN6 #4 的"证不了"换成了"证错方向"。
2. `e2e == invoke` 与「red 必须是测试」叠加（N2）——把入口挤成离线测试套件，图过门但入口不再描述产品入口。

选项：

- **A（建议）**：修三处——① 负例码闭集改为 `ledger_codes ∪ drawing_codes`（或"声明 + 运行时收据"两段式）；
  ② `invoke` 允许真实 CLI、`e2e` 允许测试证据，二者用"同一条边"约束而非字符串相等；
  ③ 教程补 `intent`/`done_when`/`consumes` 顺序。然后跑 RUN8 复验（只换工具与 skill，前缀不动）。
- **B**：只修 N1（P1），接受入口退化并在 M6 施工里显式登记——快，但入口证据仍不可信。
- **C**：三处都记成"设计取舍"，不修——最省，但 M6 的负例与入口证据都只能说"闭集允许"。

## 6 这份判定不能证明什么

- 一次生成、一个 agent、一次实验，不是"新判据误报率"的统计。
- 沙箱没有 `src/`、`tests/`：64 个步骤一个都没执行，green 只是计划收据；13 条 negative 的真实返回码
  在 RUN7 里**无法被验证**（N1）。
- 没有 operator 亲签、没有独立无上下文干跑；rev1 首败的原始 stdout 已被覆盖（作者如实披露）。
