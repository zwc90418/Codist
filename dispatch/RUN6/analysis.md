# RUN6 督导判定：@7 冷启动在修正后的规则与 skill 下走通

**结论：AC-151 的 RUN6 收据成立。** 同一前缀、同一提示词，只把工具（T01–T03）与 skill 换成
HEAD 之后，一个只在沙箱里看得到 PRD/ARCH/里程碑的 agent，从零写出 `codist/drawing@7` 图纸、
`--stage list` 与 `full` 均 exit 0，并完成注册（`ledger` seq5–seq8 四次 `drawing.validated`，
当前 rev4）。RUN5 时代挡死冷启动的 `E_CREATED_COVERAGE 79` + `E_TECH_SUBSET 143` 已归零。

## 1 实验变量（只有这两个）

| 项 | RUN5 | RUN6 |
|---|---|---|
| 前缀 | run4 seq1–4（PRD rev1 / ARCH rev1 / 里程碑已确认） | 与 RUN5 字节一致（同一份 prd/ arch/ reqdiscuss/ plan，ledger seq1–4，`last_hash 214263b9…`） |
| 提示词 | `run/04-drawing.prompt.md` + @7 增补段 | 同一份，仅把工作目录 `run5` 改成 `run6` |
| 工具 `tool/src` | run4 快照（86 文件，`0e77f0cf…`） | HEAD，含 T01–T03（86 文件，`3a8e0456…`） |
| skill | @7 之前版本 + 手改三行 | HEAD `skills/codist-flow/SKILL.md` |
| 码表 | HEAD 快照 | HEAD（含 T03 两行 fix 文案） |
| 污染清理 | 删了 05 段产物 | 额外删掉 RUN5 自己留下的阶段 4 失败叙述（`blocked.md`、`progress.md` 末段、04 日志、`drawing-run5-*`），让前缀回到「04 开工前」 |

沙箱构建脚本：`dispatch/RUN6/build6.py`（复跑命令 `py dispatch/RUN6/build6.py`），冻结摘要
`run/00-freeze-run6.txt`。

## 2 结果对照

| 项 | RUN5 | RUN6 |
|---|---|---|
| 图纸规模 | 8 任务 / 89 步 / 43 交付物 | 7 任务 / 30 步 / 25 交付物（19 `produces` + 6 `infrastructure`；未执行任何 steps） |
| 范围 | 10 REQ / 13 AC | 10 REQ / 13 AC / 26 case，每条 AC 恰一个认领任务 |
| 结构声明 | 17 接线 / 5 入口 | 14 接线（`architecture.wiring`）/ 4 入口（`architecture.entrypoints`） |
| `--stage list` | exit 2（79 + 143 条） | 首轮 exit 2（6 类结构码：`E_CHECKLIST_DANGLING`、`E_TRACE_*_UNCOVERED`、`E_WIRING_DANGLING`、`E_CONSUME_OUTSIDE_DEPENDENCY`、`E_AC_UNREACHABLE`），修后 0 |
| `full` | exit 2 | exit 0 |
| 注册 | 未注册 | rev1–rev4 全部注册，当前 rev4 `6306d928…`，`ledger` seq8 |
| 新规则误报 | `E_CREATED_COVERAGE` / `E_TECH_SUBSET` 必中 | 0（只剩 `W_ORDER_DECLARED_ONLY` 类警告，补 `consumes` 后消失） |

门禁调用 11 次、非零 2（rev1 list、rev3 list 的 `E_DECISION_REOPENED`）；`codist next` 已指向
`dispatch` 阶段。

**这一轮不改任何仓库代码**：工具、skill、码表都是被测对象，沙箱里的 `tool/src` 是 HEAD 的副本。
唯一检查的是「用 HEAD 的工具与 skill，冷启动能不能过」。

## 3 RUN6 暴露的问题与处置

| # | 问题 | 级别 | 处置 |
|---|---|---|---|
| 1 | `checklist.REF_TOKEN` 只认两位编号（`AC-\d{2}`），而 `prd_schema` 早已是 `AC-\d{2,3}`；图纸引用 `AC-101…AC-164` 被判 `E_CHECKLIST_DANGLING` | **P1** | 本轮 PRE-M6 A2 修（复用 `prd_schema.AC_ID_PATTERN`，加三位正例/超长反例） |
| 2 | skill 第 143 行称 `full` 会跑证据命令，冻结代码不跑 | P2 | 本轮 PRE-M6 A3 改文案 |
| 3 | `@7` 的 red 步骤必须点名并走到真实 EP/W 边，写不出「测试先失败」的单元级 red | P1（合同缺口） | 记录给 M6：M6 定 red 的表达力（是否允许 `intent:red` + 非 0 退出码而不要求边），本仓 M5C 不动合同 |
| 4 | wiring 负例只靠命令文本，静态证明不了「确实触达内部边」 | P1（合同缺口） | 记录给 M6（与 #3 同一处裁决） |
| 5 | 阶段 4 教程没讲 `resolution_by` 首次触达顺序、`tech` 子集、`triggers` 闭集 | P2 | 记录给 M6 skill 修订批次（与 #2 同批） |
| 6 | task 级 `scope.modules/path_prefix` 不在 `@7` 字段闭集 | P2（能力缺口） | 记录：M6 决定要不要加字段，不在 M5C 加 |
| 7 | `full` 不执行证据命令（设计如此，但教程没讲清） | P2 | 与 #2 同一次文档修订 |
| 8 | 插件入口 `plugins/codist/bin/codist.cmd` 不写 `run/gates.log`；日志行是出图后补录 | P2（可观测性） | 记录：属 M6 门禁基础设施议题（R8/R14 的成本与收益另行裁决） |
| 9 | 派工提示里的 `codist drawing register` 子命令不存在（skill 本身正确，只列 `check`） | — | 派工提示写错，登记为督导侧更正；注册由 `drawing check`（`full`）落产物 |
| 10 | 个别 wiring 负例的命令与它声称的失败条件不对应（W-05 声称「段目录缺失」却传 `event_bad_hash.json`，W-11 同理） | P2（图纸诚实性） | 记录给 M6：@7 的负例只判「退出码非 0」，判不出「失败发生在声明的那条边上」——与 #4 同一处裁决 |
| 11 | 报告里「门禁 8 次 / 非零 1」「修复总结过满」与日志、评审材料对不上 | P2（worker 自述） | 记录：本轮门禁数与原始 stdout 未完整留存；验收以 `drawing check` 实测（list/full 均 exit 0）与 `ledger` seq5–seq8 为准，不采信自述计数 |

## 4 这一轮**不能**证明的

- 沙箱没有 `src/`、`tests/`：30 个步骤一条都没执行，green 只是计划收据，不声称测试通过。
- 没有 operator 亲签、没有独立无上下文干跑、没有正式 `review.json`（占位是债）。
- 首轮 list 的原始 stdout 未留存，条数靠错误码注释，不能逐条复算。
- 只跑了一次（一个 agent、一次生成）；不是统计意义上的「新规则不误报率」。

## 5 收据

- `dispatch/RUN6/worker-report.md`（worker 自述，`STATUS: done`）
- `dispatch/RUN6/receipt.md`（逐条命令 + 退出码 + 改动清单 + 未证明事项）
- `dispatch/RUN6/codex-r1.md`、`codex-r2.md`、`codex-r3.md`（作者发起的只读自评审）
- 沙箱冻结摘要：`E:\codist_run6\run\00-freeze-run6.txt`；注册事实：`E:\codist_run6\drawings\REGISTRY.json`、
  `E:\codist_run6\ledger\current.jsonl`
