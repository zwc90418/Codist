# toolfix-b9 · 独立评审（注册端生效点与收据门）

只读评审。**不改文件、不跑整包、不写 Git、不碰账本**。允许 `git diff`、读文件、纯内存输入调函数。

## 对象

当前工作树（`git diff -- src/codist tests`，11 文件 / +217 −114）：
`arch.py`、`arch_register.py`、`codes.py`、`doctor.py`、`drawing_arch_pin.py`、`prd.py`、`review_inputs.py`、
`review_record_gate.py`、`tests/fixtures/emitted-codes.json`、`tests/test_arch_register.py`、`tests/test_prd_register_review_gate.py`。
任务书 `dispatch/M10/toolfix-b9/prompt.md`；施工报告 `dispatch/M10/toolfix-b9/report.md`。

**要判的三条正是外审 T03 时打回的那三条**（`dispatch/DRW-0056/T03/carbon-r1.md` 的 P0、P1-1、P1-2）：

- P0：`arch register --no-placeholder` 曾能整条跳过收据门（`arch.py:163` → `require_review_record=False` →
  `arch_register.py` 把 `review_snapshot` 置空）。
- P1-1：`prd.py` / `drawing_arch_pin.py` 的文档收据门曾绑在「已有 `codist/arch@3` 注册事件」上，导致有生效事件也短路。
- P1-2：PRD 判门用 `--now`、入账不复用同一时点。

**督导自查**：`tests.test_arch_register + test_prd_register_review_gate + test_drawing_arch_pin + test_prd_registration
+ test_prd_register + test_arch_impact_gate` **80 OK**；`test_doc_review_run` **82 OK**；
`test_m6_review + test_m8_review_formal_guard + test_review_channel + test_review_model + test_review_run_path
+ test_milestones + test_milestones_confirm` **162 OK**；`arch check` 0；`drawing check --stage full` pass；
行数 `prd.py` 804/816、`arch_register.py` 488/489、`drawing_arch_pin.py` 702/713、`review_record_gate.py` 396/400、
`review_inputs.py` 382/400、`doctor.py` 1380/1380。
**已知不算本轮问题**：`tests.test_m10_dispatch_wiring` 的 49 个失败是 B14 长期债（HEAD 即红）；
施工报告里说“`tests.test_prd` 模块缺失”是题面模块名写错，`tests/` 下没有这个模块。

## 判据闭集（L1–L4）

**L1 P0 是否真关**：① 账本有生效事件、注册 ARCH 新版本时带 `--no-placeholder` → **必须拒绝**且不写 `arch.registered`；
② 生效点**之前**同一调用 → 仍可用（合法夹具路径），但必须留下“生效前夹具通道”的**可复核标记**（不许静默）；
③ 确认判定发生在**注册事务内、拿锁之后**，且开关无法关闭它（读代码确认没有第二条可复用旁路）。

**L2 P1-1 是否真关**：账本有 `doc_review_effective@1`、但**没有** `codist/arch@3` 注册事件时，
`prd register` 与图纸注册缺收据 → 必须拒。**反误杀**：生效前的同两条路径仍放行；`code` 类型不受影响。

**L3 P1-2 是否真关**：写路径判门与 append 用**同一个锁内时点**；`--now` 只用于只读重放。
反例：`--now` 早于生效点、入账时点晚于生效点 → 必须拒。
**另需你判定**：施工报告自己承认「图纸写入口（`drawing.py`）仍接收调用方时钟」——这算不算 L3 未闭合？
若算，请给出最小修法与影响面（这决定它进下一轮还是算债）。

**L4 无新漏 + 复用 + 预算 + 禁写集**：生效点解析是否**复用** `review_inputs` 的
`_document_overrides` / `EffectivePolicy`（T03 刚落的单一真值），有没有另写一份时间比较；新增 `codes.py` 两条码
是否在 `tests/fixtures/emitted-codes.json` 同步、`fix` 文案可执行；有没有 `try/except` 吞掉拒绝；
行数是否在上限内（含 `review_record_gate ≤400`）；禁写集（`ledger/**`、`**/REGISTRY.json`、`drawings/**`、
`arch/ARCH-*`、`prd/**`、`reviews/**`、`OWNERS.json`、`.codist/agents.json`）未动。

## 输出

首行 `pass` / `fail`；`P0/P1/P2` 清单（`file:line` + 触发路径 + 影响 + 最小修法）；末尾 `L1`–`L4` 打勾表。
判 `pass` 时明确写：“P0 旁路关闭（生效后无条件核收据、开关不可绕过）；PRD/图纸收据门不再依赖 arch@3；
判门与入账同一锁内时点；生效点复用 review_inputs 单一实现；预算与禁写集无问题”。
