# 独立调查：DRW-0058/T02 R2 不收敛的写集/行限裁决

你是独立只读调查者（`gpt-6.2-astra`，read-only，**不写盘、不跑测试、不改代码**）。只读 `dispatch/DRW-0058/T02/astra-r2.md`、`blocked.md`、`drawings/DRW-0058.md`、`dispatch/M10/investigation-gate-consistency.md`、`src/codist/{gate_pairing,closure,closure_model,drawing_checks,plan_inputs,closure_policy,ledger_store,evidence_waiver}.py`、相关测试，回答下面的裁决问题。

## 事实

- R2：P0=0 / P1=10 / P2=6。worker 声称 75 条本地测试、三张图 full、行数/净额全绿，但 R2 仍有 10 条 P1。
- 4 处硬冲突：① R2-02 要求拒未受理 `@2`，会打红 `test_closure_idempotent`/`test_gate_decoupling` 的既有夹具（两文件不在 T02 写集）；② R2-10 要求豁免签发/收口使用一致归档清单，需改 `ledger_store.py`/`evidence_waiver.py`（DRW-0060 写集）；③ R2-12 公开 `closure_policy.evaluate_red_flip` 仍走旧口径，需改 `closure_policy.py`（不在 T02 写集）；④ `gate_pairing.py` 400/400、`closure.py` 1502/1502、`closure_model.py` 924/925，余下 R2 修复无行数空间。
- 用户优先级：0058/T02 先于 0056/T02、0060/T01；但不得用“收窄范围/豁免 P1”掩盖。

## 请回答（结论先行，给可执行方案）

1. **逐条裁决** R2-01…R2-16：哪些是 T02 必须本轮关闭的真缺陷；哪些可以移到后续任务（给出承接任务/文件/验收），哪些是 reviewer 越界或误判（给代码事实）。特别判断 R2-02、R2-10、R2-12 是否真的必须本轮做。
2. **最小正确路线**：在“不伪造、不豁免 P1、不无限扩写集”的前提下，给出 1–2 个方案（按副作用/工作量排序）：
   - 方案 A：`DRW-0058` 升 rev2，精确列出 T02 新增写集（文件）、新增/拆分的 repair 任务（任务号、写集、行数上限、承接哪些 R2 项）、哪些文件仍留给 DRW-0060/后续；
   - 方案 B：不动图纸，是否可能通过现有写集内的结构性调整（拆 `gate_pairing` 子模块？移动 `closure` 逻辑？）关闭全部必须项；若不可能，明确说不可能及卡点。
3. **对 DRW-0060 的影响**：若 T02 需要 `ledger_store.py`/`evidence_waiver.py`，0060/T01 的写集与顺序应怎么改？是否应让 0060 先做、0058 后做，或把 R2-10 移到 0060 验收？
4. **对 0056/T02 的影响**：`review_checks.py`/`doc_review.py` 的 WIP 是否与 0058 的 closure 改动冲突；并行是否安全。
5. **给督导的最终建议**：是 amend、拆分、重派，还是必须先做 0060；以及一份可直接写进 `drawing amend` 的变更清单（任务号/字段/行数/写集/理由）。不要替督导签字，只给事实和方案。

输出用中文，结论先行，表格不超过两屏；不要输出 `verdict: pass/fail` 这种评审格式。
