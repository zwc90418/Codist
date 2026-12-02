# 只读代码复审（R5）：DRW-0056 / T01（抽取共享只读传输）

你是独立只读代码复审者。请对 `F:\codist` 工作区中 DRW-0056 / T01 针对 `dispatch/DRW-0056/T01/astra-r4.md` 全部 3 项 P2（当时 P0=0、P1=0、P3=0）所做的修复进行严格复核，确认关闭情况且无新引入缺陷。

## 硬约束（必须遵守）

1. **只读**：严禁修改任何文件、账本、图纸、ARCH 或执行任何 Git 写操作。
2. **禁止运行测试套件**：严禁运行 `unittest` / `pytest` / `codist.arch` 或任何会启动子进程跑测试的命令（评审环境运行测试会挂死）。仅可读取文件与运行只读 `git diff` / `git status` 检查改动。
3. **只审 T01 范围**：不要求 T02/T03 范围内容提前出现。

## 必读材料

1. 上轮评审：`dispatch/DRW-0056/T01/astra-r4.md`（参考 `astra-r1..r3.md`）
2. 图纸与派工：`drawings/DRW-0056.md`（T01 块）、`dispatch/DRW-0056/T01/prompt.md`、`dispatch/DRW-0056/T01/prompt-continue.md`
3. 写集产物（已更新）：
   - `src/codist/review_transport.py`（394 行，≤400 硬顶）
   - `src/codist/review_channel.py`（1373 行，原 1402，净减 29 行，落在 1352–1377 目标区间；本轮未改动）
   - `tests/test_doc_review_run.py`（771 行）
4. 只读对照：`src/codist/review.py`（核对零改动）、`src/codist/channel_adapter.py`、`arch/ARCH-0001.md`

## R4 → R5 修复清单（请逐项静态核对源码与测试）

- **R4 P2-1（Unicode 纯空白候选过滤）**：在 `src/codist/review_transport.py` 新增 `_is_blank_bytes(raw)`，在 `len(raw) > max_bytes` 检查之后先判 `not raw.strip()`，再对可解为 `utf-8-sig` 的限内正文判 `not raw.decode("utf-8-sig").strip()`（无法解码的二进制字节不误判为空白）。在 `tests/test_doc_review_run.py`（C-02）将全角空格 `"\u3000".encode("utf-8")` 加入备用文件反例，断言失败、`empty_output` 且宽松解码器调用 0 次。
- **R4 P2-2（超时/启动失败仅写固定分类值）**：在 `src/codist/review_transport.py` 将 `err_code == "process_timeout" or term_str == "timed_out"` 固定映射为 `("timed_out", "process_timeout")`，将 `err_code == "process_launch_failed"` 固定映射为 `("failed", "process_launch_failed")`，`TransportAttempt`、`failures` 和 `summary` 均共用固定映射值且只取整数退出码，绝不拼入另一字段原始文本。在 `tests/test_doc_review_run.py`（C-04）补另一字段带敏感标记的反例，断言标记不进入 `attempts`/`failures`/`summary`。
- **R4 P2-3（不完整失败结果不中断回退）**：在 `src/codist/review_transport.py` 调用 `io.summarize_error` 前检查 `("terminal", "error", "exit_code", "stderr")` 属性齐备且类型合法（`term_str` 非空 `str`、`exec_err` 为 `str`、`stderr` 为 `Path | None`）；否则记录 `invalid_exec_result`（不抛 `AttributeError`）并继续回退。在 `tests/test_doc_review_run.py`（C-04）补「首组返回 `SimpleNamespace(ok=False, terminal="failed")`、次组成功」用例。

## 修复后现场已跑通的门禁摘要（供核对上下文，勿重跑）

- `py -X utf8 -m codist.arch check arch/ARCH-0001.md --root .` → 退出码 0
- `py -X utf8 -m codist.arch headroom --root .` → 退出码 0（`review.py: 2090 remaining: 0`、`review_channel.py: 1373 remaining: 0`、`review_transport.py: 394`）
- `git diff --check` → 退出码 0；`git diff --stat -- src/codist/review_channel.py src/codist/review.py` → `review_channel.py +31/-60`（净减 29），`review.py` 0 改动
- C-01…C-04（`tests.test_doc_review_run.DocReviewRun.*`）→ 4/4 退出码 0
- 回归 1（`tests.test_review_channel tests.test_review_run_path`）→ 48 项全过，退出码 0
- 回归 2（`tests.test_review_bridge`）→ 28 项全过，退出码 0
- 回归 3（`tests.test_m10_dispatch_wiring tests.test_review_debt_dispute_atomic`）→ 50 项全过，退出码 0

## 输出格式要求

1. 首行明确给出 `verdict: pass` 或 `verdict: fail`。
2. 逐条给出 R4 的 3 项 P2 finding 的复核结论（已关闭 / 仍未关闭及原因）。
3. 按 **P0 / P1 / P2 / P3** 列出本轮残余或新发现的 finding（精确 `file:line`、影响、最小修法；无则写「无」）。
4. 末尾给出计数汇总行：`P0=<n>, P1=<n>, P2=<n>, P3=<n>` 以及 `verdict: pass` 或 `verdict: fail`。
