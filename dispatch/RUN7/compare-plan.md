# RUN7 判读口径：逐条对照 RUN6 的 11 条问题

RUN7 与 RUN6 的差异只有两个自变量：`tool/src`（HEAD，含 PRE-M6 的 T01–T04 修复与 `@7`
的六条证据判据）与 `skills/codist-flow/SKILL.md`（HEAD，含 red/负例/case 写法）。
前缀、提示词、沙箱去污染规则相同（`dispatch/RUN7/build7.py`，冻结摘要
`E:\codist_run7\run\00-freeze-run7.txt`，`tool_src_tree_sha256 fb6e8a54…`）。

| # | RUN6 的问题 | RUN6 级别 | RUN7 要看什么 | 判「已修复」的信号 |
|---|---|---|---|---|
| 1 | `checklist.REF_TOKEN` 只认两位编号，图纸引用 `AC-101…164` 被判 `E_CHECKLIST_DANGLING` | P1 | RUN7 的 `gates.log` 里有没有 `E_CHECKLIST_DANGLING`；图纸 checklist 是否引了三位编号 | 一次都没出现，或只在**真悬空**时出现 |
| 2 | skill 称 `full` 会跑证据命令，冻结代码不跑 | P2 | 报告里 worker 是否仍被这句误导；skill 当前文案 | worker 不再把 `full` 当"跑测试"；报告无"我以为它会跑" |
| 3 | `@7` 的 red 步骤必须点名并走到真实 EP/W 边，写不出单元级 red | P1（合同缺口） | 有没有出现「诚实的 red 表达不了」的卡点，卡在哪条码 | 要么能写（skill 教会怎么写），要么卡点被明确记录（不是绕过去） |
| 4 | wiring 负例只靠命令文本，静态证明不了真的触达内部边 | P1（合同缺口） | `E_WIRING_NO_NEGATIVE_CODE` / `E_WIRING_NEGATIVE_CODE_UNKNOWN` / `W_WIRING_NEGATIVE_REUSED` 的命中与解决方式 | 负例都绑了**已登记**错误码，且没有"换个命令骗过判据"的痕迹 |
| 10 | 个别 wiring 负例的命令与它声称的失败条件不对应 | P2（图纸诚实性） | 同一现象在 RUN7 是否重现 | 不复现，或 worker 自己发现并如实记录 |
| 5 | 阶段 4 教程没讲 `resolution_by` 首次触达顺序、`tech` 子集、`triggers` 闭集 | P2 | worker 报告里还有没有"教程没讲、只能试错"的条目，具体是哪条 | 清单里这三项消失 |
| 6 | task 级 `scope.modules/path_prefix` 不在 `@7` 字段闭集 | P2（能力缺口） | worker 想用而用不了时怎么绕，绕法是否写进报告 | 明确记录"想声明模块边界但字段不在闭集" |
| 7 | `full` 不执行证据命令（设计如此，教程没讲清） | P2 | 报告里这条误解是否还在 | 与 #2 同一条 |
| 8 | 插件入口不写 `run/gates.log`；日志是出图后补录 | P2（可观测性） | `gates.log` 的时序是否仍是补录（对比 mtime 与图纸 mtime） | 仍是补录但**如实记录**（属基础设施议题，不要求本轮解决） |
| 9 | 派工提示写错（`drawing register` 不存在） | — | RUN7 的提示词已改；worker 是否仍去找那个子命令 | 不再出现该错误 |
| 11 | 报告里的门禁计数与日志、评审材料对不上 | P2（worker 自述） | `worker-report.md` 的"调用数/非零数"与 `gates.log` 条数是否一致 | 逐条可复算一致 |

## 另外两种"新问题"的信号（RUN7 的重点之一）

1. **新判据误报**：一张自然、诚实的图被 `E_STEP_RED_NOT_TEST` / `E_AC_CASE_UNPROVEN` /
   `E_CREATED_COVERAGE` 等挡在门外，而 worker 无法在不撒谎的前提下改绿。
2. **新判据被绕过**：出现"判据在、但只判到文本"的写法（例如把 `expect` 写成能退 0 的
   假命令、把 case 名写到不存在的测试上而判据不查存在性）。

## 督导的独立核验（不看 worker 自述）

- `E:\codist_run7` 里 `drawing check --stage list` 与 `full` 的退出码（沙箱自身落产物）。
- `drawings/REGISTRY.json` 与 `ledger/current.jsonl` 的注册事实（seq / rev / hash）。
- `run/gates.log` 的条数、错误码分布、以及与图纸 mtime 的先后。
- 图纸里被 `expect` 点名的 case 是否真的存在于步骤命令所指的测试目标（静态可判的部分）。
- 与 RUN6 的对照：RUN6 的图纸 `E:\codist_run6\drawings\DRW-0001.md` 与 RUN7 的图，
  用 `dispatch/RUN6/inspect.py` 的同一套统计（任务/步骤/交付物/AC/case/接线/入口）。
