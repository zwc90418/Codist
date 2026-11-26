# 代码自评审任务（L1-BUDGET Round 1）

你是只读代码评审员（不要跑完整测试套件，不要修改任何文件）。请严格按本仓 `AGENTS.md` 架构纪律（M1 + R1–R22）与任务合同 `dispatch/M9/L1-BUDGET/prompt.md` 评审当前改动。

## 背景与任务合同

请先阅读：
- `dispatch/M9/L1-BUDGET/prompt.md`
- `src/codist/ledger_view.py`（检查行数 ≤ 400 与分层）
- `src/codist/worker.py`（检查行数 ≤ 400 与 1024 硬门未放宽）
- `src/codist/worker_prompt.py`（检查行数 ≤ 400、Authority 段与一致性核验）
- `tests/test_worker_contract.py`（末尾新增的 `L1BudgetContract` 测试类）
- `tests/test_ledger_view.py`（确认既有测试零放宽，特别是 AC-190 c1 的 L1 字段断言）
- `tests/test_delegation_anchor.py`（确认 worker.prepare 提示词结构与 `_context` 一致）
- `dispatch/M9/L1-BUDGET/run/c01.out`、`c02.out`、`c04.out`

## 请重点核查（按 P0 / P1 / P2 / Note 分级）

1. **契约与不放宽**：
   - `worker._prepare` 里 `if len(l1) > 1024: raise WorkerError(_CONTEXT, ...)` 是否保持原样、未改阈值未降级？
   - 既有测试（`tests/test_ledger_view.py` AC-190 c1/c2/c3、`tests/test_worker_entry.py`、`tests/test_delegation_anchor.py`）是否零改动、零放宽？
2. **一个事实一个权威 & 漂移防线**：
   - L1 在 ≤ 1024 时保留原字段，超 1024 时按固定顺序压缩 `forbidden`（→ `{"count": N, "sha256": content_hash(items)}`）→ `current_task.goal` → `deferred`（→ `{"count": N, "sha256": content_hash(items)}`），且不会把短列表膨胀成更长的 hash 对象。
   - `worker_prompt._code_context` 在 Authority 注入 `"forbidden": sorted(set(block.get("forbidden", ())))`，并校验 `l1.get("forbidden")` 必须严格等于完整列表或其 `{count, sha256}` 摘要，否则抛 `BLOCK_WORKER_CONTEXT`。
   - 是否有任何边界漏洞、类型歧义（R5）、静默漂移、非确定性（R22）、或与 `worker._prepare` / `supervisor_wake` / `ledger_view` 其他消费方的不兼容？
   - `worker_prompt.py` 是否属于合法既有模块（ARCH-0001 已登记、`worker._code_context` 的真实实现所在）？是否触碰任何禁改路径？
3. **规模与分层**：
   - `src/codist/ledger_view.py`（396/400）、`src/codist/worker.py`（400/400）、`src/codist/worker_prompt.py`（157/400）是否均 ≤ 400 行且无分层违规？
4. **测试覆盖与真实性**：
   - 新增测试是否覆盖：超限压缩 + 删 `HEAD.json` 无缓存逐字节重放 + Authority 完整保留 + 篡改摘要被拒 + 1025 字节硬门仍生效 + 短 forbidden 不被膨胀 + `goal`/`deferred` 二/三级压缩 + 真实 `DRW-0027`..`DRW-0030` 全 16 任务？
   - 是否存在弱断言、假绿、遗漏边界？

## 输出格式

请给出结构化结论：
- **VERDICT**: `PASS`（P0=0, P1=0, P2=0）或 `NEEDS_FIX`
- **COUNTS**: `P0=<n>, P1=<n>, P2=<n>, Note=<n>`
- **FINDINGS**: 每条写明 `[P0|P1|P2|Note]`、文件与行号、对应规则（如 R5/R12/R22/合同条款）、具体问题与可执行修复建议。
