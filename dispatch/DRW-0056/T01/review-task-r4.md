# 只读代码复审（R4）：DRW-0056 / T01（抽取共享只读传输）

你是独立只读代码复审者。请对 `F:\codist` 工作区中 DRW-0056 / T01 针对 `dispatch/DRW-0056/T01/astra-r3.md` 全部 3 项 finding（P1×1、P2×2）所做的修复进行严格复核，确认关闭情况且无新引入缺陷。

## 硬约束（必须遵守）

1. **只读**：严禁修改任何文件、账本、图纸、ARCH 或执行任何 Git 写操作。
2. **禁止运行测试套件**：严禁运行 `unittest` / `pytest` / `codist.arch` 或任何会启动子进程跑测试的命令（评审环境运行测试会挂死）。仅可读取文件与运行只读 `git diff` / `git status` 检查改动。
3. **只审 T01 范围**：不要求 T02/T03 范围内容提前出现。

## 必读材料

1. 上轮评审：`dispatch/DRW-0056/T01/astra-r3.md`（参考 `astra-r1.md`、`astra-r2.md`）
2. 图纸与派工：`drawings/DRW-0056.md`（T01 块）、`dispatch/DRW-0056/T01/prompt.md`、`dispatch/DRW-0056/T01/prompt-continue.md`
3. 写集产物（已更新）：
   - `src/codist/review_transport.py`（359 行，≤400 硬顶）
   - `src/codist/review_channel.py`（1373 行，原 1402，净减 29 行，落在 1352–1377 目标区间；本轮未改动）
   - `tests/test_doc_review_run.py`（707 行）
4. 只读对照：`src/codist/review.py`（核对零改动）、`src/codist/channel_adapter.py`、`arch/ARCH-0001.md`

## R3 → R4 修复清单（请逐项静态核对源码与测试）

- **R3 P1-1（非模拟通道必须具备显式布尔成功状态与 `terminal == "succeeded"`）**：在 `src/codist/review_transport.py` 读取候选前新增显式校验：非模拟通道（`not is_simulated`）若 `exec_ok is not True or exec_term != "succeeded"`，立即记录 `ok=False`、`error="invalid_exec_result"`（保留真实退出码或 `None`）并回退，不调用 `decode`；成功尝试对非模拟通道固定写 `terminal="succeeded"`（不再把缺失终态默认补成 `"succeeded"`）。在 `tests/test_doc_review_run.py`（C-02）补 4 种反例（缺失 `ok`/`terminal`、非布尔 `ok=1`、矛盾 `ok=True/terminal="failed"`、空 `terminal`），均断言失败、`decode` 调用 0 次、`error == "invalid_exec_result"`、`exit_code is None`。
- **R3 P2-1（跳过零字节与纯空白候选正文）**：在 `src/codist/review_transport.py` 统一候选循环中先检查 `len(raw) > max_bytes`，再以 `if not raw.strip(): continue` 跳过空/纯空白候选，并用 `non_empty_candidate` 区分 `invalid_answer` 与 `empty_output`。在 `tests/test_doc_review_run.py`（C-02）补真实 `custom-cli` + 空（`b""`）/纯空白（`b"   \n\t  "`）备用文件 + 宽松解码器调用 0 次反例，并补非空有效备用文件正例。
- **R3 P2-2（返回型 `process_timeout` / `process_launch_failed` 不附 `stderr`）**：在 `src/codist/review_transport.py` 对 `exec_ok is False` 且 `err_code in ("process_timeout", "process_launch_failed") or term_str == "timed_out"` 的返回型失败，仅序列化固定分类与数值退出码（`terminal=... error=... exit=...`），不调用 `io.summarize_error` 拼接 `stderr`。在 `tests/test_doc_review_run.py`（C-04）补原生 `ChannelAdapter(runner=...)` 先向 `stderr` 写入敏感标记再超时/启动失败的反例，断言敏感标记不进入 `attempts`/`failures`/`summary`。

## 修复后现场已跑通的门禁摘要（供核对上下文，勿重跑）

- `py -X utf8 -m codist.arch check arch/ARCH-0001.md --root .` → 退出码 0
- `py -X utf8 -m codist.arch headroom --root .` → 退出码 0（`review.py: 2090 remaining: 0`、`review_channel.py: 1373 remaining: 0`、`review_transport.py: 359`）
- `git diff --check` → 退出码 0；`git diff --stat -- src/codist/review_channel.py src/codist/review.py` → `review_channel.py +31/-60`（净减 29），`review.py` 0 改动
- C-01…C-04（`tests.test_doc_review_run.DocReviewRun.*`）→ 4/4 退出码 0
- 回归 1（`tests.test_review_channel tests.test_review_run_path`）→ 48 项全过，退出码 0
- 回归 2（`tests.test_review_bridge`）→ 28 项全过，退出码 0
- 回归 3（`tests.test_m10_dispatch_wiring tests.test_review_debt_dispute_atomic`）→ 50 项全过，退出码 0

## 输出格式要求

1. 首行明确给出 `verdict: pass` 或 `verdict: fail`。
2. 逐条给出 R3 的 3 项 finding（P1-1、P2-1、P2-2）的复核结论（已关闭 / 仍未关闭及原因）。
3. 按 **P0 / P1 / P2 / P3** 列出本轮残余或新发现的 finding（精确 `file:line`、影响、最小修法；无则写「无」）。
4. 末尾给出计数汇总行：`P0=<n>, P1=<n>, P2=<n>, P3=<n>` 以及 `verdict: pass` 或 `verdict: fail`。
