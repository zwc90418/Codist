STATUS: blocked

# DRW-0056 / T01 阻塞回执：抽取共享只读传输

## ① 结论（阻塞原因与停止线）

T01 写集内的全部实现与测试已就位并通过（C-01…C-04 全部退出 0、既有 3 组回归与额外 2 组 `review_once` 调用方回归全部退出 0、`review_channel.py` 1402→1361 净减 41 行、`review_transport.py` 244 行 ≤400、`headroom` 与 `git diff --check` 退出 0、`review.py` 零改动）。

**阻塞点**：必检门禁 `py -X utf8 -m codist.arch check arch/ARCH-0001.md --root .` 退出 **2**（5 条阻断 finding），**卡在 `arch/ARCH-0001.md`（rev67）的 `E_ARCH_MODULE_UNMAPPED` 与 `E_ARCH_LAYER_IMPORT_INPUT` 规则**：

- 账本 seq 1616 已合法记录 `arch.module.provisional`（`module: "review_transport", layer: "io"`），实测 `ledger_core.provisional_module_layers(evs, reg)` 正确投影 `{'review_transport': 'io'}`（`ARCH-0001 rev67, seq=1612`）。
- **但 `codist.arch check` 未消费 `arch.module.provisional` 事件**：
  - `src/codist/arch_register.py:219` 调用 `arch_model.check_completeness(block, root, ...)`（`src/codist/arch_model.py:58-99`），仅核对 `block["modules"]`，报 `E_ARCH_MODULE_UNMAPPED`。
  - `src/codist/arch_register.py:239` 调用 `arch_layers.check_imports(block, root, ...)`（`src/codist/arch_layers.py:367-397`），`known` 仅取 `block["modules"]`，报 4 条 `E_ARCH_LAYER_IMPORT_INPUT`。
- 只读核验已证明：将 seq 1616 投影的 `{'review_transport': 'io'}` 并入 `block["modules"]` 后，`arch_model.check_completeness` 与 `arch_layers.check_imports` 均返回 `[]`（零越层、零未映射）。
- **触发停止线（写集外文件 → 停手）**：修复 `arch_register.py` / `arch_model.py` / `arch_layers.py` 或修改 `arch/ARCH-0001.md` 均超出 T01 写集。按规则停手，不改写集外文件、不提前写 `report.md`、未发起 `astra-r1` 自评审。

## ② 写集内已完成的改动与实测行数

| 文件 | 操作 | 实测行数 | 变化说明 |
| --- | --- | ---: | --- |
| `src/codist/review_transport.py` | 新建 | 244（≤400） | 共享只读选组（`plan_readonly`/`readonly_proof`）、只读执行与回退循环（`run_readonly`）、限量读取（`max_bytes` 进解码回调前强制截断拒绝）、逐次真实执行记录（`TransportAttempt`/`TransportResult`，无退出码记 `None`/`null` 不补 0）。分层 `io`，不反向 import `review_channel`，不 import `service`/`cli`/`adapter`/`agent`。 |
| `src/codist/review_channel.py` | 修改 | 1361（原 1402，目标 1352–1377） | `+19 / -60`，**净减 41 行**。迁出执行/回退/限量读取循环；保留 `review_once`（code 三栏包装，语义不变）与 `_readonly_proof` 导出；新增中性共享入口 `readonly_transport = review_transport.run_readonly`。 |
| `tests/test_doc_review_run.py` | 新建 | 388 | `DocReviewRun` 四条传输前置用例（C-01…C-04），走原生 `ChannelAdapter(runner=...)` 接缝，离线禁 socket；docstring 明确标注「传输前置，端到端由 T03 验证」。 |
| `src/codist/review.py` | 未改动 | 2090 | `git diff` 0 行改动；继续经既有 `review_once` 调用。 |

未改动任何 `arch/**`、`prd/**`、`drawings/**`、`ledger/**`、`reviews/**`、`.codist/**`、`tests/test_review_channel.py` 或其他 `src/**` 文件；未执行任何 Git 写操作；未开宿主 Goal。

## ③ 自证命令、退出码与实测输出

> 注：本机 `py` 默认未带 `src` 进 `sys.path`，以下命令均在 `PYTHONPATH=src` 下运行。

| 项 | 命令 | 退出码 | 实测摘要 |
| --- | --- | ---: | --- |
| C-01 | `py -X utf8 -m unittest tests.test_doc_review_run.DocReviewRun.test_four_document_types_execute_then_register` | 0 | `Ran 1 test in 0.093s - OK` |
| C-02 | `py -X utf8 -m unittest tests.test_doc_review_run.DocReviewRun.test_probe_only_or_empty_answer_fails` | 0 | `Ran 1 test in 0.105s - OK` |
| C-03 | `py -X utf8 -m unittest tests.test_doc_review_run.DocReviewRun.test_fallback_records_actual_exits` | 0 | `Ran 1 test in 0.027s - OK` |
| C-04 | `py -X utf8 -m unittest tests.test_doc_review_run.DocReviewRun.test_fallback_exhaustion_fails_without_fake_exit` | 0 | `Ran 1 test in 0.028s - OK` |
| 回归 1 | `py -X utf8 -m unittest tests.test_review_channel tests.test_review_run_path` | 0 | `Ran 48 tests in 1.663s - OK` |
| 回归 2 | `py -X utf8 -m unittest tests.test_review_bridge` | 0 | `Ran 28 tests in 36.210s - OK` |
| 额外回归 | `py -X utf8 -m unittest tests.test_m10_dispatch_wiring tests.test_review_debt_dispute_atomic` | 0 | `Ran 50 tests in 47.917s - OK` |
| headroom | `py -X utf8 -m codist.arch headroom --root .` | 0 | `review.py: 2090 (remaining: 0)`、`review_channel.py: 1361 (remaining: 0)`、`review_transport.py: 244`，写集内无负剩余 |
| diff check | `git diff --check` | 0 | 无空白/冲突标记错误（仅既有 CRLF 提示） |
| **arch check（阻塞）** | `py -X utf8 -m codist.arch check arch/ARCH-0001.md --root .` | **2** | 5 条 finding（均因 `arch check` 未消费 `arch.module.provisional` seq 1616） |

`codist.arch check arch/ARCH-0001.md --root .` 原始输出：

```text
E_ARCH_MODULE_UNMAPPED /modules: src/codist/review_transport.py 未映射为 existing
E_ARCH_LAYER_IMPORT_INPUT review_channel → review_transport: src/codist/review_channel.py:10：模块未在 ARCH 归层：review_transport
E_ARCH_LAYER_IMPORT_INPUT review_transport → channel_adapter: src/codist/review_transport.py:146：模块未在 ARCH 归层：review_transport
E_ARCH_LAYER_IMPORT_INPUT review_transport → channel_probe: src/codist/review_transport.py:12：模块未在 ARCH 归层：review_transport
E_ARCH_LAYER_IMPORT_INPUT review_transport → review_lenses: src/codist/review_transport.py:12：模块未在 ARCH 归层：review_transport
arch.line_limit: 400
W_ARCH_BUDGET_UNCALIBRATED /drivers/7/calibrated: 预算尚未校准
```

只读对照（将账本 seq 1616 投影的 `provisional_module_layers` 并入 `block["modules"]`）：

```text
provisional from ledger: {'review_transport': 'io'}
completeness with provisional: []
imports with provisional: []
```

## ④ 可执行的下一步（需督导决策）

二选一解除阻塞后，即可原地续跑 `codist.arch check`（预期 0）与 `scripts/review.py`（`astra-r1.md`）收口 T01（T02 创建 `doc_review.py` 也会遇到同一阻塞）：

1. **方案 A（修工具链，推荐，一并解 T01 + T02）**：另立修复把 `ledger_core.provisional_module_layers` 接入 `arch_register.check_block` → `arch_model.check_completeness` 与 `arch_layers.check_imports`，使 `codist.arch check` 真正认可已登记的 `arch.module.provisional`（同时在 `arch register` 阶段仍拒绝未转正的临时模块）。
2. **方案 B（登记 ARCH rev68）**：按既有 ARCH 流程把 `review_transport`（`io`、`existing`）与 `doc_review`（`service`、`planned`）正式登记进 `arch/ARCH-0001.md` rev68。

## ⑤ 剩余风险

- `review_transport.py` 实测 244 行（远低于硬顶 400，高于图纸前期估算 70–100 行，系保留完整类型定义 `TransportAttempt`/`TransportResult`、入参防呆与无压行 PEP 8 格式所致；如评审偏好更精简，可在不降可读性前提下收敛至 ~150 行）。
- 尚未运行 `astra-r1` 自评审（因 `codist.arch check` 未过，按停止线提前阻断）。
