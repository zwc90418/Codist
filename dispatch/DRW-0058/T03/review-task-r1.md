# DRW-0058 / T03 独立评审（R1）

你是只读代码评审者（`gpt-6.2-astra`，`high`，只读沙箱，不要运行测试套件或写文件）。评 `drawings/DRW-0058.md` rev2 的 T03（REQ-202 / AC-228）是否按图交付、无绕过。

## 交付与写集

- 新建 `src/codist/cross_dispatch_prior.py`（388/≤400，service）：只读扫描同任务已验证派发历史与已落盘正式报告，按 `(dispatch_seq, round)` 确定性裁定最近报告；显式更早报告 `E_FIELD_OUT_OF_RANGE`；跳过中间轮次 `E_REVIEW_RECORD_STALE`；同轮冲突拒绝。
- `src/codist/dispatch.py`（796/≤799）：`select_cross_dispatch_prior` 薄入口委托新模块，不改事件形状与 `request()`。
- `src/codist/submit.py`（725/≤726）：`verify_cross_dispatch_prior` 薄入口，`accept_code` 调用；不改 code 三栏与 `exits[]` 语义。
- `tests/test_m10_cross_dispatch.py`（407 行，新建）。
- 未改：`review*.py`（0056 并行 WIP）、`supervisor_*.py`、`closure*`、`arch/**`、`drawings/**`、`ledger/**`、`reviews/**`、`prd/**`。

## 已跑证据（督导/worker，供核对，不需重跑）

- `tests.test_m10_cross_dispatch`：8/8，exit 0（含 C-06/C-07/C-08 精确用例名）。
- `tests.test_dispatch_events tests.test_submit_review_report`：53/53，exit 0。
- `tests.test_code_bundle tests.test_m10_gate_consistency`：10/10，exit 0。
- `git diff --check`（四文件）：exit 0。
- `arch check`：exit 1，红项为既有 `gate_pairing_core`/`closure_red_receipt` 未归层 + `dispatch.py 791→796` 待补额度（操作员已批 50% 棘轮，督导补），非本任务逻辑缺陷。

## 请重点追问（给文件行号与反例）

1. **AC-228/c1**：最近报告裁定是否真的只依赖已验证派发序与轮次？同任务、同受审束但报告文件被改名/复制/软链、或存在未绑定派发的同名报告时，能否被选中？报告字节与 sha256 全程只读吗？
2. **AC-228/c2**：显式更早报告被拒时，是否可能通过相对路径、大小写别名、绝对路径或 `..` 绕过「更早」判定？拒绝是否发生在任何写入之前？
3. **AC-228/c3**：跳过中间轮次的判定是否覆盖「同派发漏轮」与「跨派发跳过已落盘中间派发」两种；中间派发存在但报告缺失、或报告存在但派发未验证时，是拒绝还是静默放行？
4. **submit 接缝**：`accept_code` 是否所有受理路径都经过该核验（含 dry-run、重放、异常路径）？有没有调用方可以跳过？
5. **只读与幂等**：重复调用是否稳定同一结果；并发/TOCTOU（扫描后报告被替换）是否影响绑定摘要？
6. **范围**：有否越写集、改 `exits[]`/code 三栏语义、或把跨派发前报能力扩散到 M10A/首图。

## 输出

首行或末行 `verdict: pass` / `verdict: fail`；按 P0/P1/P2/P3 列问题（文件行号、反例、最小修法），并给 AC-228/c1–c3 逐条对照表。
