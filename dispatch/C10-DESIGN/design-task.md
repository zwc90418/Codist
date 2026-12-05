# C10 设计调查（astra，只读）：① 五模块读盘迁移 与 ③ ratchet 基线

你是 codist 的独立调查者（只读，不跑测试套件、不改任何文件）。仓库根 `F:\codist`。
本仓是施工链工具（Python 3.12 + JSONL 账本 + ARCH 机器块）。请读代码后给**可执行的设计意见**，
不要泛泛而谈；每条结论带 `文件:行`。

## 背景（已复核）

ARCH rev21 把 `checklist`、`drawing_relations`、`sources_model`、`review_model`、
`drawing_arch_pin` 归为 `service`，并在 §4 登记“仍欠的直接读盘”（`arch/ARCH-0001.md:409-412`），
到期写“M4 收口前”而 M4 已收口。实测 15 处 `read_text`/`read_bytes`：
- `src/codist/checklist.py`：L233（plan.milestones.json）、L334（capability-baseline）、
  L366/L394（src/codist/*.py 的 AST）、L624（drawings/DRW-*.md）、L653（prd/*.md）、
  L1150（dispatch/<M>/manual.jsonl）
- `src/codist/drawing_relations.py`：L321（drawings/<id>.md）、L341（dispatch/<id>/dry-run.md）
- `src/codist/sources_model.py`：L75（reqdiscuss md）、L118（coverage.json）
- `src/codist/review_model.py`：L166（评审制品文本）、L311（docs/plan.milestones.json）
- `src/codist/drawing_arch_pin.py`：L91（arch/ARCH-0001.md）、L613（归档/产物字节）

约束（很重要）：
- 既有 `io` 模块：`drawing_readers`、`plan_inputs`、`drawing_inputs`、`clock`、`arch_evidence`、
  `arch_snapshot`、`ledger_store`、`review_store`。`service → io` 已允许（rev21 层图）。
- `check_context.build()` 的 `root=None`（REQ-85）：检查器不应再拿 root 自己读盘。
- **行为不许变**：现有测试与真实图纸/PRD/ARCH 的判定结果必须逐字不变。
- 不得新增 REQ；不得改既有模块的层。若必须新增 `io` 模块，可以（ARCH rev22 会承载），
  但要说明为什么不能放进现有 io 模块（R3 归属 / R16 变更理由）。
- ③ 的登记在 `docs/TODO.md` 的 `D-C8-RATCHET-BASELINE`：`arch/ratchet.json` 由工作区直接读，
  候选可在同一次改动里抬 `lines` 并自造 `approval.capability_ref`，绕过增长门；删文件同名重建
  也能复用旧额度。当前 46 条基线里 5 条带 approval（operator 2026-11-18），`arch check` 报
  5 条 `W_ARCH_RATCHET_APPROVED`。相关代码：`src/codist/arch_ratchet.py` 全文、
  `src/codist/arch_review.py:275-295`、`src/codist/arch_register.py:315-381`。
- ③ 由 ARCH rev23 承载；不得新增 REQ。要考虑：ARCH 机器块能否加字段（schema 版本约束）、
  评审记录/账本能否当“不可变锚”、能力引用怎么核、失败方向必须 fail-closed、测试放哪。

## 要回答的问题

### A. ① 的最小可行分解（给到“哪个函数搬到哪个文件”）

对 5 个模块逐个给出：
1. 哪些读取应抽到 io（函数名、参数、返回类型、异常口径）；
2. 放到哪个现有 io 模块，还是新建 io 模块（新建则给模块名、组件、层、理由）；
3. service 侧改动后的调用形态（是否仍接收 `root`；检查器是否改收 `CheckContext`/数据）；
4. 行为保持的关键点（错误吞掉/回退、编码、路径解析、排序、缓存）；
5. 测试策略：现有测试里哪些会受影响（给文件:行），要补哪些回归；
6. 分两轮派工的边界（A：`checklist`+`review_model`；B：其余三个）是否合理，如何切。

### B. ③ 的修法比较与推荐

至少比较三条路线，按“能真正堵住绕过 / 改动面 / 与现有 schema 的冲突 / 测试成本”打分：
1. 基线绑不可变锚（锚放哪：ARCH 机器块新字段？账本事件？`arch/ratchet.json` 自哈希？）；
2. `approval.capability_ref` 必须能在账本/评审记录里复核（复核什么对象、怎么防自造）；
3. 换一种结构：把基线行数写进 ARCH `modules`/`current_state` 证据（是否可行）。
给出推荐路线、ARCH rev23 的机器块/正文改动清单、拒绝用例（伪造 capability_ref、同改动抬
`lines`、删文件重建）和最小测试集。

## 输出

写到 `dispatch/C10-DESIGN/astra-design.md`，结构：
```
# 设计意见
## A ① 分解
（逐模块表 + 分轮建议）
## B ③ 修法
（对比表 + 推荐 + 改动清单 + 测试）
## 风险与未决
```
只读：不要改仓库任何文件（除了这一个输出文件），不要跑 `unittest discover`，不要写 Git。
最后一行写 `DESIGN: done`。若信息不足，写 `DESIGN: blocked` + 缺什么。
