# M7B T5：全码扫描与可执行跃迁证明

仓库 `F:\codist`，`HEAD = 9052ecb`（T4 已提交）。先读 `docs/M7B-IMPACT-ALIGNMENT-DESIGN.md` §3 任务 `T5`（215–238 行）与 §2.3 规模余量表；再读 T4 落地的 `src/codist/alignment.py`、`impact_points.py`、`slice_digest.py`、`impact_cone.py`、`impact_cone_inputs.py`、`debt_due.py`，以及 `docs/TODO.md` L96–113（六处 AC 收紧）。

## 写集与禁区

写集：`tests/gate_remedies.py`（**新建**）、`tests/fixtures/emitted-codes.json`（**新建**）、`tests/test_gate_liveness.py`（**新建**）、`tests/test_six_ac_tightening_e2e.py`（**新建**）、`tests/test_code_capability_trace.py`、`docs/capability-baseline.json`（仅在新增测试侧能力被计入时）、`dispatch/M7B/T5/**`。

允许为修复真实自锁做最小改动的生产文件：`slice_digest.py`、`impact_points.py`、`alignment.py`、`impact_cone.py`、`impact_cone_inputs.py`、`debt_due.py`、`closure.py`、`arch_evidence.py`、`drawing_prd.py`。这些文件**不得放宽既有校验**；零余量/低余量按 §2.3（净增 ≤ 0，先整块抽取到有余量模块再调用）：`alignment.py` 333/340、`impact_points.py` 398/400、`arch_impact.py` 1511/1567、`closure.py` 1325/1440。

禁区：`prd/**`、`arch/**`（含 `arch/ARCH-0001*.md`、`arch/impacts/**`、`arch/ratchet.json`）、`drawings/**`、`ledger/**`、`reviews/**`、`docs/TODO.md`、`drawings/DRW-0016.md`、`dispatch/M7B/OPS-LOG.md`、其他 `dispatch/**`。

## 过度工程红线

只做设计原文要求的三件事，不加抽象层：

- 不新增产品侧 `remedy_registry`，不给码表加运行期元数据，不为「未来可能的新码」预留分类钩子。分类表放测试侧 `tests/gate_remedies.py` 是设计要求，照做。
- 评审提出的低概率加固（无真实仓内反例、只为防御假想输入而增加分支/配置/兼容层）一律记 `rejected-overengineering` 并在回执写明理由与 owner/到期，**不实现**；若评审坚持，引用本节驳回。
- 真实反例优先：任何一条 remedy 必须能在隔离根里真跑通；跑不通就诚实归到 `EDIT_CANDIDATE` 或 `CORRUPT_ENV` 并写原因，**不许**为凑覆盖写假 remedy。

## 交付

1. **AST 全码扫描（唯一权威）**：`tests/test_gate_liveness.py` 用 `ast` 遍历 `src/codist/*.py` 的全部字符串常量，匹配 `^(E|W)_[A-Z0-9_]+$` 或 `^BLOCK_[A-Z0-9_]+$`（宁多勿漏，含条件表达式与 `finding()` 实参）。不以 `KNOWN_REJECT_CODES` 为全集；总数由扫描给出，文档与断言里不写死数字（断言用集合运算）。
2. **三分类，每个码恰好一类**：
   - `STATE_GATES`（`tests/gate_remedies.py`）：解除需改变另一制品注册状态、账本事实，或需时间/里程碑推进。每条写 `scenario`（场景族 ID）、`remedy`（真实 CLI 序列，逐条 argv）、`human_decision_only`（`BLOCK_*` 预算封顶类为真）。
   - `CORRUPT_ENV`：账本或环境损坏，`remedy` 为 `ledger recover` / `arch rebuild` / `doctor`。
   - `EDIT_CANDIDATE`：`tests/fixtures/emitted-codes.json` 冻结的有序清单，只改当前提交的候选输入即可通过。
   - 断言：扫描集合 = 三类并集且两两不相交（集合运算）。
3. **可执行跃迁证明**（`tests/test_gate_liveness.py`）：按族在临时根构造状态（复制/生成最小已注册仓，**绝不写真实账本**），至少 F1–F8 八族，逐族断言：
   (a) 该族声明的每个 `STATE_GATES` 码被真实触发，触发入口记为 `blocked_points`（运行生成，不手填）；
   (b) `remedy` 每条命令 exit 0；
   (c) 每步之后活跃状态码集合不增，序列结束为空；
   (d) 全程账本 `operator.override` 计数为 0。
   覆盖断言：`STATE_GATES` 中每个非 `human_decision_only` 的码至少被一个族真实触发。
4. **六处 AC 收紧实证**（`tests/test_six_ac_tightening_e2e.py`）：隔离根中演练 AC-08 / 48 / 69 / 70 / 81 / 111：升版收紧 → 已收口老图不追溯 → `align` 任务落实现 → 收口全绿。
5. `test_gate_liveness` 自身运行时间控制在 **120s 内**；超时先查是否在子进程反复跑全量。

## 验收（实跑，贴退出码）

`F:\codist`，`$env:PYTHONPATH='src'`，解释器 `C:\Users\cui\AppData\Local\Programs\Python\Python312\python.exe`（`py -3.12` 在 worker 沙箱里不可用）：

- `python -m unittest tests.test_gate_liveness tests.test_six_ac_tightening_e2e tests.test_code_capability_trace` → 0
- `python -m codist.arch check arch/ARCH-0001.md` → 0
- `python -m codist.impact_cone check --pair PRD-0001.rev36__ARCH-0001.rev27` → 0
- `python -m unittest discover -s tests -t .`

**两条已知红，必须原样接受、不得修**（都是 T6 的活，且不在你的写集）：

1. 全量里 `tests/test_t12fix2_write_isolation.py` 的 `test_m6_check_adds_no_prd_resigned_to_copy_ledger` 会红，原因 `arch/ARCH-0001.md` 仍把 `src/codist/alignment.py` 标 `planned`（T6 转正）。必须贴汇总行并证明**没有第二个失败**。
2. `python -m codist.impact_cone check`（不带 `--pair`）退 2，历史记录 `arch/impacts/PRD-0001.rev35__ARCH-0001.rev26.json` 的 `cone.sha256` 不符；已在 `e672b80` 上复现，非本轮引入。T6 重生成时收口。**不要**为了让它绿去改 `arch/**` 或放宽 `check`。

## 独立评审（自己发起，有界）

```
codex exec -m gpt-6.2-astra -c model_reasoning_effort="high" -s read-only -C F:\codist -o dispatch/M7B/T5/review/codex-rN.md - < dispatch/M7B/T5/review-task-rN.md
```

- **提示词有界**：只内联本轮新增/改动的关键片段（扫描器实现、分类表条目、某族断言、`git diff` 相关 hunk）与验收要求；**不要内联全量源码**。整份 ≤ 40KB。
- 评审任务书要求：核对扫描是否真覆盖全码、三分类是否互斥且语义正确、跃迁证明是否真跑而不是断言常量、`operator.override` 是否为 0、是否有假 remedy；给 `P0=n P1=n P2=n P3=n` 与 `CONCLUSION:`。
- **pass 判据**：`P0=0` 且 `P1=0`（针对上述交付项）。最多 3 轮；每轮 15 分钟超时，超时杀进程并改用 `gpt-6.2-sol` 重发，不允许无限等待。
- 新发现必须有可复现输入才计入 P1；无复现的低概率加固记 P2 advisory 或 `rejected-overengineering`，不阻断本轮，但要在回执逐条列出。

## 提交（达到 pass 后必须提交）

只 `git add` 写集内实际改动文件 + `dispatch/M7B/T5/**`（逐文件确认，禁用 `git add -A`；`*.log` 被 .gitignore 忽略，不用管）。单个提交：

`M7B T5：全码 AST 扫描、三分类与八族跃迁证明（astra rN P0=0 P1=0）`

提交后贴 `git log -1 --stat` 与 `git status`；工作树只应剩他人文件（`docs/TODO.md`、`drawings/DRW-0016.md` 等）。

## 回执 `dispatch/M7B/T5/report.md`（先评审落盘再写）

`STATUS: pass|partial`；扫描出的码总数与三类计数（均由测试输出给出，不手填）；八族逐族「触发的码 / remedy 序列 / 结束活跃码集 / override 计数」；六 AC 逐条证据；`rejected-overengineering` 清单；自审逐轮表（轮次/模型/任务文件/评审文件/计数/结论）；门禁命令退出码表（含全量汇总行与唯一已知红说明）；行数改前/改后；提交哈希；未决项。

## 硬约束

- 不新增产品模块（六个模块已定），不改 PRD/ARCH/图纸/账本/评审目录。
- 不做与设计 T5 无关的重构、不改格式、不动无关注释。
- 遇必须越界才能完成的情况：停下，在回执写「卡在哪个对象哪条规则」，不要自行扩权。
- 结论先行、中文、表格不超过两屏。
