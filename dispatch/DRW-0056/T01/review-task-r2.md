# 只读代码复审（R2）：DRW-0056 / T01（抽取共享只读传输）

你是独立只读代码复审者。请对 `F:\codist` 工作区中 DRW-0056 / T01 针对 `dispatch/DRW-0056/T01/astra-r1.md` 全部 finding（P1×3、P2×4、P3×1）所做的修复进行严格复核，同时检查修复是否引入新的边界缺陷或回归。

## 硬约束（必须遵守）

1. **只读**：严禁修改任何文件、账本、图纸、ARCH 或执行任何 Git 写操作。
2. **禁止运行测试套件**：严禁运行 `unittest` / `pytest` / `codist.arch` 或任何会启动子进程跑测试的命令（评审环境运行测试会挂死）。仅可读取文件与运行只读 `git diff` / `git status` 检查改动。
3. **只审 T01 范围**：不要求 T02/T03 范围内容提前出现。

## 必读材料

1. 上轮评审：`dispatch/DRW-0056/T01/astra-r1.md`
2. 图纸与派工：`drawings/DRW-0056.md`（T01 块）、`dispatch/DRW-0056/T01/prompt.md`、`dispatch/DRW-0056/T01/prompt-continue.md`
3. 写集产物（已更新）：
   - `src/codist/review_transport.py`（319 行，≤400 硬顶）
   - `src/codist/review_channel.py`（1368 行，原 1402，净减 34 行，落在 1352–1377 目标区间；请结合 `git diff -- src/codist/review_channel.py` 查看）
   - `tests/test_doc_review_run.py`（507 行）
4. 只读对照：`src/codist/review.py`（核对零改动）、`src/codist/channel_adapter.py`、`arch/ARCH-0001.md`

## R1 → R2 修复清单（请逐项静态核对源码与测试）

- **R1 P1-1（公开入口去 `plan` 注入）**：已从 `review_transport.run_readonly` 与 `review_channel.readonly_transport` 移除 `plan` 参数，强制走内部 `plan_readonly` + `readonly_proof`；新增 `review_transport.is_pure_fixture` 供 `review_once` 判定 `strict_shape`；在 `tests/test_doc_review_run.py`（C-01）补了 `inspect.signature` 断言及无只读凭据 `custom-cli` 的反例（`runner_calls == 0`）。
- **R1 P1-2（模拟 `fake` 通道不写入真实退出码）**：`review_transport.py` 将 `_SIMULATED_CHANNELS = frozenset({"fake"})` 与真实尝试分离——`fake` 仅记入 `TransportResult.simulated_attempts` 且强制 `exit_code=None`，绝不写入真实执行证据 `TransportResult.attempts`（更不写模拟 `exit_code=0`）；同时保留 `review_once` 旧 code 夹具行为。在 `tests/test_doc_review_run.py`（C-02）补测 `fake` 经 `ChannelAdapter(runner=forbidden_runner).execute`：`execute_calls == 0`、`attempts == ()`、`simulated_attempts[0].exit_code is None`。
- **R1 P1-3（消除 `review_channel → review_transport → channel_adapter → review_channel` 环）**：引入 `TransportIO` 注入协议，将适配器绑定放在既有 `review_channel._transport_io` / `review_channel.readonly_transport`，彻底移除 `review_transport.py` 对 `channel_adapter` 的导入（仅依赖 stdlib + `channel_probe` + `review_lenses`）；在 C-01 补 AST 导入断言。
- **R1 P2-1（注入 `execute` 直接抛启动/超时异常）**：`review_transport.run_readonly` 在执行边界仅捕获 `subprocess.TimeoutExpired` 与 `OSError`，记录 `exit_code=None` 与分类 `terminal`/`error`/`reason` 后继续回退，不吞编程错误；在 C-04 补直接抛 `OSError`/`TimeoutExpired` 与 `RuntimeError` 透传测试。
- **R1 P2-2（`answer_sha256` 固定字节表示）**：固定为 `hashlib.sha256(raw).hexdigest()`（与 `TransportResult.raw` 一致，不随解码器返回类型或规范化变化）；在 C-01/C-03 补精确摘要断言及规范化文本解码器对照用例。
- **R1 P2-3（区分适配器扫描预算与候选答卷预算）**：在 `review_transport.py` 模块文档与 C-01 测试注释中明确区分「适配器流/记录扫描预算（`channel_adapter`）」与「候选答卷预算（`max_bytes`，在进 `decode` 前强制截断拒绝）」，不把前者混同为已由 64B 反例证明。
- **R1 P2-4（加固 `answer_file` 校验）**：新增 `_validate_answer_file` 拒绝盘符、冒号、`NUL`、`/`、`\`、尾随空格/点、Windows 保留设备名（`CON/PRN/AUX/NUL/COM1-9/LPT1-9`），并在构造题面前核对 `path.parent == log_dir and path.name == fname`；在 C-01 补反例。
- **R1 P3-1（恢复 `isinstance(probe_result, dict)` 判定）**：`plan_readonly` 与 `is_pure_fixture` 均恢复 `isinstance(probe_result, dict)`，并在 C-01 补 `MappingProxyType` 反例。

## 修复后现场已跑通的门禁摘要（供核对上下文，勿重跑）

- `py -X utf8 -m codist.arch check arch/ARCH-0001.md --root .` → 退出码 0
- `py -X utf8 -m codist.arch headroom --root .` → 退出码 0（`review.py: 2090 remaining: 0`、`review_channel.py: 1368 remaining: 0`、`review_transport.py: 319`）
- `git diff --check` → 退出码 0；`git diff --stat -- src/codist/review_channel.py src/codist/review.py` → `review_channel.py +26/-60`（净减 34），`review.py` 0 改动
- C-01…C-04（`tests.test_doc_review_run.DocReviewRun.*`）→ 4/4 退出码 0
- 回归 1（`tests.test_review_channel tests.test_review_run_path`）→ 48 项全过，退出码 0
- 回归 2（`tests.test_review_bridge`）→ 28 项全过，退出码 0
- 回归 3（`tests.test_m10_dispatch_wiring tests.test_review_debt_dispute_atomic`）→ 50 项全过，退出码 0

## 输出格式要求

1. 首行明确给出 `verdict: pass` 或 `verdict: fail`。
2. 逐条给出 R1 的 8 项 finding（P1-1..3、P2-1..4、P3-1）的复核结论（已关闭 / 仍未关闭及原因）。
3. 按 **P0 / P1 / P2 / P3** 列出本轮残余或新发现的 finding（精确 `file:line`、影响、最小修法；无则写「无」）。
4. 末尾给出计数汇总行：`P0=<n>, P1=<n>, P2=<n>, P3=<n>` 以及 `verdict: pass` 或 `verdict: fail`。
