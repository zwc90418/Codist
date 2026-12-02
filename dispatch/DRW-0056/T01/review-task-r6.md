# 只读代码复审（R6）：DRW-0056 / T01（抽取共享只读传输）

你是独立只读代码复审者。请对 `F:\codist` 工作区中 DRW-0056 / T01 针对 `dispatch/DRW-0056/T01/astra-r5.md` 唯一剩余 1 项 P2（当时 P0=0、P1=0、P2=1、P3=0）所做的修复进行复核，确认关闭情况且无新引入缺陷。

## 硬约束（必须遵守）

1. **只读**：严禁修改任何文件、账本、图纸、ARCH 或执行任何 Git 写操作。
2. **禁止运行测试套件**：严禁运行 `unittest` / `pytest` / `codist.arch` 或任何会启动子进程跑测试的命令（评审环境运行测试会挂死）。仅可读取文件与运行只读 `git diff` / `git status` 检查改动。
3. **只审 T01 范围**：不要求 T02/T03 范围内容提前出现。

## 必读材料

1. 上轮评审：`dispatch/DRW-0056/T01/astra-r5.md`（参考 `astra-r1..r4.md`）
2. 图纸与派工：`drawings/DRW-0056.md`（T01 块）、`dispatch/DRW-0056/T01/prompt.md`、`dispatch/DRW-0056/T01/prompt-continue.md`
3. 写集产物（已更新）：
   - `src/codist/review_transport.py`（391 行，≤400 硬顶）
   - `src/codist/review_channel.py`（1373 行，原 1402，净减 29 行，落在 1352–1377 目标区间；本轮未改动）
   - `tests/test_doc_review_run.py`（782 行）
4. 只读对照：`src/codist/review.py`（核对零改动）、`src/codist/channel_adapter.py`、`arch/ARCH-0001.md`

## R5 → R6 修复清单（请静态核对源码与测试）

- **R5 P2-1（普通失败调用摘要前校验 `exit_code` 类型）**：在 `src/codist/review_transport.py` 调用 `io.summarize_error` 前增加 `or not (raw_exit is None or type(raw_exit) is int)` 条件，任何非 `None` 且非严格 `int` 的 `exit_code`（如字符串或布尔值）均走 `invalid_exec_result` 分支、不拼入摘要且继续回退；同时合并了重复的超时/启动失败固定映射代码块（文件从 394 行收敛至 391 行）。在 `tests/test_doc_review_run.py`（C-04）补 `str_exit_code`（带标记 `"BAD_EXIT_MARKER_666"`）与 `bool_exit_code`（`True`）反例，断言标记不进入 `attempts`/`failures`/`summary`、首组记 `invalid_exec_result`（`exit_code=None`）且次组成功。

## 修复后现场已跑通的门禁摘要（供核对上下文，勿重跑）

- `py -X utf8 -m codist.arch check arch/ARCH-0001.md --root .` → 退出码 0
- `py -X utf8 -m codist.arch headroom --root .` → 退出码 0（`review.py: 2090 remaining: 0`、`review_channel.py: 1373 remaining: 0`、`review_transport.py: 391`）
- `git diff --check` → 退出码 0；`git diff --stat -- src/codist/review_channel.py src/codist/review.py` → `review_channel.py +31/-60`（净减 29），`review.py` 0 改动
- C-01…C-04（`tests.test_doc_review_run.DocReviewRun.*`）→ 4/4 退出码 0
- 回归 1（`tests.test_review_channel tests.test_review_run_path`）→ 48 项全过，退出码 0
- 回归 2（`tests.test_review_bridge`）→ 28 项全过，退出码 0
- 回归 3（`tests.test_m10_dispatch_wiring tests.test_review_debt_dispute_atomic`）→ 50 项全过，退出码 0

## 输出格式要求

1. 首行明确给出 `verdict: pass` 或 `verdict: fail`。
2. 给出 R5 P2-1 的复核结论（已关闭 / 仍未关闭及原因）。
3. 按 **P0 / P1 / P2 / P3** 列出本轮残余或新发现的 finding（无则写「无」）。
4. 末尾给出计数汇总行：`P0=<n>, P1=<n>, P2=<n>, P3=<n>` 以及 `verdict: pass` 或 `verdict: fail`。
