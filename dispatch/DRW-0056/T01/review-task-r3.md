# 只读代码复审（R3）：DRW-0056 / T01（抽取共享只读传输）

你是独立只读代码复审者。请对 `F:\codist` 工作区中 DRW-0056 / T01 针对 `dispatch/DRW-0056/T01/astra-r2.md` 全部 finding（P1×1、P2×5、P3×1）所做的修复进行严格复核，确认关闭情况且无新引入缺陷。

## 硬约束（必须遵守）

1. **只读**：严禁修改任何文件、账本、图纸、ARCH 或执行任何 Git 写操作。
2. **禁止运行测试套件**：严禁运行 `unittest` / `pytest` / `codist.arch` 或任何会启动子进程跑测试的命令（评审环境运行测试会挂死）。仅可读取文件与运行只读 `git diff` / `git status` 检查改动。
3. **只审 T01 范围**：不要求 T02/T03 范围内容提前出现。

## 必读材料

1. 上两轮评审：`dispatch/DRW-0056/T01/astra-r1.md`、`dispatch/DRW-0056/T01/astra-r2.md`
2. 图纸与派工：`drawings/DRW-0056.md`（T01 块）、`dispatch/DRW-0056/T01/prompt.md`、`dispatch/DRW-0056/T01/prompt-continue.md`
3. 写集产物（已更新）：
   - `src/codist/review_transport.py`（336 行，≤400 硬顶）
   - `src/codist/review_channel.py`（1373 行，原 1402，净减 29 行，落在 1352–1377 目标区间；结合 `git diff -- src/codist/review_channel.py` 查看）
   - `tests/test_doc_review_run.py`（607 行）
4. 只读对照：`src/codist/review.py`（核对零改动）、`src/codist/channel_adapter.py`、`arch/ARCH-0001.md`

## R2 → R3 修复清单（请逐项静态核对源码与测试）

- **R2 P1-1（非模拟通道 `exec_result is None` 不得凭 `answer_file` 记成功）**：在 `review_transport.run_readonly` 读取候选前新增 `if exec_result is None and not is_simulated:` 分支，记录 `terminal="failed"`、`error="missing_exec_result"`、`exit_code=None`、`ok=False` 并回退；仅为旧 `fake` 夹具保留兼容。在 `tests/test_doc_review_run.py`（C-02）补「非模拟 `custom-cli` 写有效 `answer_file` 但 `execute` 返回 `None`」反例，断言 `ok is False`、`decode` 调用 0 次、`error == "missing_exec_result"`、`exit_code is None`。
- **R2 P2-1（Windows 全量保留设备名校验）**：在 `review_transport.py` 用 `_is_windows_reserved`（Python 3.13+ 用 `ntpath.isreserved`，Python 3.12 用 `PureWindowsPath(name).is_reserved()`）跨平台一致校验，拒绝 `CONOUT$`、`CONIN$`、`COM¹.txt`、`CON .json` 等所有 Windows 保留设备名。在 C-01 补反例并断言题面回调调用 0 次。
- **R2 P2-2（请求构造移出 `execute` 异常捕获）**：先执行 `req = io.request(...)`，仅围住 `io.execute(group, req)` 捕获 `TimeoutExpired`/`OSError`；在 C-04 补请求工厂抛 `OSError`、执行器调用 0 次反例。
- **R2 P2-3（畸形 `actual_group` 保持 `LensError` 契约）**：新增 `_chosen_kind` 先校验 `isinstance(actual, dict)`，非字典不再触发 `AttributeError`，交回 `review_lenses.readonly_group` 返回 `LensError(..., "/reviewer/channel", ...)`；在 C-01 补 `review_once` 畸形探针反例。
- **R2 P2-4（适配器诊断与正文分离）**：在 `review_channel._split_outputs` / `_transport_io` 以正文来源白名单 `_ANSWER_SOURCES` 区分正文与诊断；诊断直接进入 `diags` 失败原因、绝不传给 `decode`；同时保留非 `codex`/`agy` 通道的 `answer_file` 备份读取（确保 `test_m10_dispatch_wiring` `backup=True` 兼容）。在 C-01 补原生 `ChannelAdapter` `custom-cli` 输出超限（`output_file_too_large`）+ 宽松解码器调用 0 次反例。
- **R2 P2-5（超时/启动异常不泄命令参数）**：`TimeoutExpired` 只记录稳定错误类与数值 `timeout`（不拼接 `exc.cmd` 或 `str(exc)`）；`OSError` 只记录稳定错误类与异常类型名；在 C-04 补带敏感标记参数的超时/启动异常反例并断言标记不进入 `attempts`/`failures`/`summary`。
- **R2 P3-1（AST 防环检查覆盖 `ImportFrom.module`）**：在 `tests/test_doc_review_run.py` 新增 `_imported_modules` 同时收集 `ast.Import`、`ast.ImportFrom.module` 与 `alias.name`，并在 C-01 对 `from . import channel_adapter` 与 `from .channel_adapter import ExecRequest` 两种写法做自校验。

## 修复后现场已跑通的门禁摘要（供核对上下文，勿重跑）

- `py -X utf8 -m codist.arch check arch/ARCH-0001.md --root .` → 退出码 0
- `py -X utf8 -m codist.arch headroom --root .` → 退出码 0（`review.py: 2090 remaining: 0`、`review_channel.py: 1373 remaining: 0`、`review_transport.py: 336`）
- `git diff --check` → 退出码 0；`git diff --stat -- src/codist/review_channel.py src/codist/review.py` → `review_channel.py +31/-60`（净减 29），`review.py` 0 改动
- C-01…C-04（`tests.test_doc_review_run.DocReviewRun.*`）→ 4/4 退出码 0
- 回归 1（`tests.test_review_channel tests.test_review_run_path`）→ 48 项全过，退出码 0
- 回归 2（`tests.test_review_bridge`）→ 28 项全过，退出码 0
- 回归 3（`tests.test_m10_dispatch_wiring tests.test_review_debt_dispute_atomic`）→ 50 项全过，退出码 0

## 输出格式要求

1. 首行明确给出 `verdict: pass` 或 `verdict: fail`。
2. 逐条给出 R2 的 7 项 finding（P1-1、P2-1..5、P3-1）的复核结论（已关闭 / 仍未关闭及原因）。
3. 按 **P0 / P1 / P2 / P3** 列出本轮残余或新发现的 finding（精确 `file:line`、影响、最小修法；无则写「无」）。
4. 末尾给出计数汇总行：`P0=<n>, P1=<n>, P2=<n>, P3=<n>` 以及 `verdict: pass` 或 `verdict: fail`。
