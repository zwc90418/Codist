# 代码自评审任务（L1-BUDGET Round 2 — 复审）

你是只读代码评审员（不要跑完整测试套件，不要修改任何文件）。请针对 Round 1（`dispatch/M9/L1-BUDGET/review-r1.md`）列出的全部 6 条发现逐条复审当前代码、测试与证据。

## Round 1 发现的逐项修复说明

1. **[P1-1] `L1.deferred` 压缩保留任务身份（REQ-165 / AC-191 c1 / R12）**：
   - `src/codist/ledger_view.py` 已把 `deferred` 的三级压缩改为 `{"sha256": content_hash(items), "tasks": [f"{h['drawing_id']}/{h['task_id']}" for h in items]}`，既满足 ≤ 1024 字节，又在 L1 显式高亮每一个待恢复原任务 ID，并与 L2 完整列表 sha256 绑定。
   - `tests/test_worker_contract.py` 已断言 `l1["deferred"] == {"sha256": content_hash(l2["deferred"]), "tasks": ["DRW-0099/T02", ..., "DRW-0099/T06"]}` 且 `len(l1) <= 1024`，同时补充 L1/L2 deferred 摘要篡改被拒测试。
2. **[P2-4] 严格收敛写集（撤销 `src/codist/worker_prompt.py` 全部修改）**：
   - `src/codist/worker_prompt.py` 已恢复为 0 diff（未修改）。
   - 生产代码改动严格收敛在合同允许的写集内：`src/codist/ledger_view.py`（397/400 行）与 `src/codist/worker.py`（396/400 行），外加测试 `tests/test_worker_contract.py`。
3. **[P2-1] `forbidden` 摘要严格类型校验（R5）**：
   - `src/codist/worker.py` 的 `_code_context` 已改为严格校验：`isinstance(value, list) and all(type(item) is str for item in value) and value == forbidden`，或 `bool(forbidden) and isinstance(value, dict) and set(value) == {"count", "sha256"} and type(value["count"]) is int and value["count"] == len(forbidden) and value["sha256"] == content_hash(forbidden)`。
   - `tests/test_worker_contract.py` 已补充「保持正确 sha256、仅篡改 `count` 为 `float(N)` 或 `True`（单条 forbidden）或附加多余键」的负例测试，均被 `BLOCK_WORKER_CONTEXT` 拒绝。
4. **[P2-2] L1/L2 同快照一致性校验（R18 / R15）**：
   - 既有测试 `tests/test_worker_entry.py:215` 硬性断言 `worker._prepare` 分别调用 `ledger_view.build_tier(root, 1, now=stamp)` 与 `ledger_view.build_tier(root, 2, now=stamp)`（既有测试不许放宽）。
   - `src/codist/worker.py` 的 `_prepare` 保持上述两次调用与 1024 字节硬门不变，同时在读完 L2 后复核 `next_tool._events(root)` 长度与尾哈希相对初始 `events` 未漂移（防并发写撕裂），并严格核对 `L1.deferred` 与 `L2.deferred` 一致（完整一致或 `{sha256, tasks}` 严格匹配），否则 fail-closed 抛 `BLOCK_WORKER_CONTEXT`。
   - `tests/test_worker_contract.py` 已补充「在 `build_tier(1)` 与 `build_tier(2)` 之间并发追加 `at <= stamp` 事件」与「`L1.deferred` 摘要失配」两个负例。
5. **[P2-3] 16 任务测试与 C-01 探针使用图纸钉住的 PRD 快照 + 结构化字段精确断言（R15 / R22）**：
   - `tests/test_worker_contract.py` 与 `dispatch/M9/L1-BUDGET/run/c01_probe.py` 均改为直接加载 `prd/{id}.rev{rev}.json` 并核验 `prd_hash == drawing["prd"]["hash"]`，并解析实际 `L1:` / `Authority:` JSON 段逐字段精确比对 `active_drawing`、`milestone`、`pins`、`current_task`（id/state/title）与完整 `forbidden` 列表。
6. **[P1-2] 关于 C-04 `10-plan`（`E_PROGRESS_STALE`）与 C-05**：
   - 核实：`git diff ledger/current.jsonl` 证实本班开工前机器督导已将 `DRW-0027/T01` 受理并激活 `T02`（seq 490–497），但尚未重生成 `docs/PROGRESS.md`；而 `docs/**` 属本任务硬禁改路径，worker 不得越权修改 `docs/PROGRESS.md`。C-04 其余 12 条门禁（含 `05-arch`、`08-doctor`、`09-closure --milestone M8`）全部 `exit=0`。
   - C-05 全套测试（约 25 分钟）将紧接本轮代码复审通过后执行并落盘 `dispatch/M9/L1-BUDGET/run/c05.out`，再写 `report.md`（报告中会如实列明 C-04 的 `10-plan` 既有阻断原因，不谎称 `ALL GREEN`）。

## 请重点核查（本次复审聚焦代码、测试、写集与约束，不含待跑的 C-05）

请检查：
1. `src/codist/ledger_view.py`、`src/codist/worker.py`、`src/codist/worker_prompt.py`（确认 0 diff）、`tests/test_worker_contract.py`、`dispatch/M9/L1-BUDGET/run/c01.out`、`c02.out`、`c03.out`、`c04.out`。
2. Round 1 的 P1-1、P2-1、P2-2、P2-3、P2-4 是否全部彻底修复且无新引入缺陷（含文件句柄关闭、行数 ≤ 400、错误码优先级、分层、确定性）？

## 输出格式

- **VERDICT**: `PASS`（代码/测试/写集维度 P0=0, P1=0, P2=0）或 `NEEDS_FIX`
- **COUNTS**: `P0=<n>, P1=<n>, P2=<n>, Note=<n>`
- **FINDINGS**: 若有残余或新问题请逐条列出 `[P0|P1|P2|Note]`、文件与行号、规则与修复建议。
