# 独立调查：DRW-0056/T02 第 32 轮仍 fail 的结构性原因

你是独立调查者。只读，不改文件，**不要运行测试套件**（会挂死）；用读码、AST、`git diff` 与推理。

## 背景（不要重复已解决的问题）

这个任务已经修了 32 轮，每轮都 fail。上一轮（R32）按 `dispatch/M10/T02-ROOT-CAUSE-AND-PLAN.md` 的方案 A 做了架构重构：拆出 `doc_snapshot.py`（单读会话）、`doc_delta.py`（S4 跨跳证明），给 `doc-review-exec@1` 加了 `upstream_materials` 整件字节绑定。测试 29/29 绿，但独立评审仍是 5 P1 + 5 P2 + 1 P3（`dispatch/DRW-0056/T02/astra-r32.md`）。

**关键观察：这 5 个 P1 全都落在方案自己写明的五条不变量里**——「所有机器事实从会话派生」「读 `.raw` 前先核身份」「同版多源先归并」「I/O 三态不得被压成缺件」「一次操作一次读取」。也就是说：设计没被推翻，是执行面反复漏。请找出**为什么它会反复漏**，以及怎么让这类错误在结构上不可能发生。

## 输入

- `dispatch/DRW-0056/T02/astra-r32.md`（本轮 11 条，带 file:line）
- `dispatch/DRW-0056/T02/report-r32.md`（施工方自述的结构偏差，§6）
- `dispatch/M10/T02-ROOT-CAUSE-AND-PLAN.md`（原根治方案，§4.1 模块图）
- `dispatch/M10/T02-decision-a.md`（督导裁定）
- `drawings/DRW-0056.md` rev2 机器块（写集与上限）
- 代码：`src/codist/doc_snapshot.py`(400)、`doc_delta.py`(392)、`doc_review.py`(364)、`review_checks.py`(1549)、`review_store.py`(1219)、`review_model.py`(607)

## 硬约束（方案必须落在这个盒子内）

- `arch` 全局 `line_limit = 400`，新增文件也 ≤400；**不能靠放宽到 500 解决**。
- 既有文件不得越原锚：`review_checks ≤1817`、`review_store ≤1293`（图纸还写了「实测 1202、净增 ≤0」，评审据此判 P2）、`review_model ≤616`。
- 不得改 REQ/AC/PRD（四禁区），不得改层/层间边/ADR。
- 可以建议 `DRW-0056` 升 rev3 增加一个**新** service 模块（写集扩充），但必须说明为什么两个模块不够、新模块装什么、旧文件因此降到多少行。

## 必答问题

1. **为什么两条不变量反复漏？** 从 `review_checks.py` 仍保留 `_latest_drawings` / `prd_delta_impact` / `_arch_block` 这类机器事实函数这一点出发：是不是「会话」只是一个可选参数，调用点可以绕过？给出你判断的结构性原因（不是"worker 粗心"这种结论）。
2. **模块图**：在 400 行硬顶下，把「读盘」与「派生事实」完全关进一处的模块划分是什么？给出表：模块、职责、上限、允许的 I/O、被谁调用。若需要第三个模块（例如 `doc_facts.py`），说明装什么、`review_checks` 因此降到多少行、依赖方向如何不闭环。
3. **依赖环**：评审给出 `review_checks → doc_review → doc_delta → milestones → review_record_gate → review_checks`。逐边判断哪些是延迟导入造成的假边、哪些是真环；给出**反转**方案（把事实/回调从外层注入，而不是在底层 import 上层），并说明每处签名怎么变。
4. **机械强制**：哪些 AST/词法测试能把本轮 5 个 P1 一次性变成红灯？给具体规则（禁止哪些调用、在哪些文件、允许的唯一出口是谁），以及会不会误伤（例如 `Path.exists()` 在测试里合法）。
5. **逐项最小结构修法**：对 astra-r32 的 P1-1/2/4/9/10 与 P2-5/7/12/13/14，各给一句「结构修法」（不是补丁）；特别回答：`upstream_excerpts` 的提前返回分支该不该保留？`read_once` 的三态要不要改成异常？`prior_chain` 的合并在哪一层做？
6. **收敛判断**：按你的方案，一轮能不能清到 P0/P1=0？如果仍要两轮，说明第二轮的触发条件，并给出**会在 R34 爆的已知点**（宁可现在说）。

## 输出

- 第一行：`verdict: <structure-move | enforce-tests | rewrite-module-map | other>`，并一句话说为什么。
- 然后按问题编号作答，每条给 `file:line` 证据。
- 最后给「R33 施工清单」：按顺序排列的 8–12 步，每步一句可执行动作 + 验收命令（不要写代码）。
