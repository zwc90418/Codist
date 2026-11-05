# A4 只读评审任务：DRW-0014 候选（M4，`codist/drawing@6`，pin ARCH rev4）

> 你是只读评审者（不得改文件、不得跑写命令、不得写账本）。仓库根 `F:\codist`，分支 `main`。
> 评审对象：`dispatch/M4/A4/DRW-0014.candidate.md`（候选，未注册）、
> `tests/test_artifact_review.py`（AC-91 的 verify 目标）、
> `dispatch/DRW-0014/dry-run.md`、`dispatch/M4/A4/blocked.md`、`dispatch/M4/A4/report.md`。
> 背景事实：A2 已交付 `src/codist/**` 与 16 个 AC 测试模块并已注册 ARCH rev4（seq 171）/
> plan rev10（seq 172）；本图是**后补的追溯合同**，任务以 `baseline` 复核既有实现。

## 1 必读输入（按序）

1. `dispatch/M4/A4/prompt.md`（本图工单，尤其 §3 任务切分与 §4 声明诚实性）。
2. `dispatch/M4/A4/DRW-0014.candidate.md` 的正文与 `codist-drawing` 机器块。
3. `prd/PRD-0001.md` 的 REQ-72、REQ-91…101 与 AC-91、AC-110…125。
4. `arch/ARCH-0001.md` 的 `modules[]` / `layers[]` / `components[]`（rev4）。
5. `src/codist/drawing_schema.py`、`drawing_selfproof.py`、`drawing_arch.py`、
   `drawing_relations.py`、`drawing_task.py`、`drawing_graph.py`、`drawing_checks.py`。
6. `src/codist/prd_revision.py` 的 `review_gate`、`prd_consistency.independent_extraction_issues`。
7. `tests/test_artifact_review.py`、`dispatch/DRW-0014/dry-run.md`、`dispatch/M4/A4/blocked.md`。

## 2 重点判（每条给 P0/P1/P2 + 证据路径/行号 + 可执行修法）

1. **17 条 AC 是否逐条真实认领**：`scope.ac_refs` 的 AC-91、110…125 是否每条都落在某个任务的
   `traces.ac_refs`，且该任务有一条步骤**逐字执行**它的 `verify.cmd`（不是“其他测试顺带”）。
   AC-91 必须由 `tests.test_artifact_review` 认领，且该文件真实存在、断言的是 AC-91 的四句，
   不是占位/空壳。
2. **12 条 REQ 全覆盖**：REQ-72、91…101 是否都在 `scope.req_refs` 与某个任务的
   `traces.req_refs` 里，且每个被认领的 REQ 都有交付物的 `req_refs` 回指
   （`E_DELIVERABLE_NO_REQ` 的反面）。
3. **baseline 声明是否诚实**：A2 已交付的文件是否都用 `declarations.materialized` 声明、
   `reason` 说明“A2 已交付，本任务以 baseline 复核”；有没有把既有文件伪造成本图 `created`；
   `created` 是否只落在 `dispatch/DRW-0014/T0x/receipt.md` 与 `tests/test_artifact_review.py`。
4. **`expected` 是否是内容断言**：每条 `expected[].kind=machine` 的 `run` 是否指向会断言内容的
   步骤（`unittest` 或 `codist.*` 子命令），有没有 `--help`/裸模块/`true` 之类的空断言；
   `done_when.evidence` 是否覆盖 machine 断言引用的全部 run。
5. **pin / 模块 / 层是否 ARCH rev4 子集**：`architecture.arch{ARCH-0001,4,hash}` 是否等于
   `arch.registered` rev4 事件的 `arch_hash`；22 个 `architecture.modules[].id` 是否都在
   ARCH rev4 的 `modules[]`；`layer` 是否都在 ARCH 声明的层集合；`drawing_arch_pin.py` 未声明
   是否是**如实登记的 ARCH 缺口**而不是遗漏。
6. **T08 的集成命令是否真跑**：T08 的每条 `steps[].run.cmd` 是否都是本仓真实存在的命令；
   4 个新入口的 e2e 是否在 T08 里逐字出现（`E_INTEGRATION_NOT_LAST` 的反面）；T08 有没有
   独占 AC（应只有 AC-125 的覆盖性复跑）。
7. **阻塞是否成立**：`dispatch/M4/A4/blocked.md` 说 `prd_revision.review_gate` 对 PRD rev19
   要求一份 `blind_extraction.at` 早于 rev19 注册时刻的评审记录，因而事后无法合规补出。
   请独立核这三条：`prd_revision.py` 的门是否这样判；rev19 的 `prd.registered` seq/at 与
   `arch_impact.adoption_seq` 的大小关系；是否存在 A4 权限内的合规解法。
8. **可有可无**：wiring 的 `negative` 是否真能证明断线（而不是用法错）；`handover` 是否
   过度收权；`ceilings` 是否与实际文件行数相符。

## 3 输出格式

先给一行结论：

```
P0=<n> P1=<n> P2=<n>
```

然后逐条列 `P0-1 / P1-1 / P2-1 …`，每条写：问题、证据（文件:行号或机器块路径）、修法。
最后一段写“是否可以进入注册”：
- 若 P0=0 且 P1=0，但阻塞成立 → 写 `blocked-confirmed` 并复述需要谁做什么决定；
- 若图纸本身还有 P0/P1 → 写 `needs-fix` 并列出必须改的字段。
