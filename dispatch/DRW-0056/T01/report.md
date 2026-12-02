STATUS: done

# DRW-0056 / T01 施工回执：抽取共享只读传输

## ① 结论

已完成 DRW-0056 / T01「抽取共享只读传输」的全部实现、离线接缝测试、架构门禁核验与 6 轮 `gpt-6.2-astra` 只读自评审，最终评审结论 **`verdict: pass`（`P0=0, P1=0, P2=0, P3=0`）**：

- 既有 code 路径（`review_channel.review_once`）与中性文档传输入口（`review_channel.readonly_transport`）已收敛到 `src/codist/review_transport.py` 的同一套只读执行/回退/候选限量循环。
- `review_transport.py` 归属 `io` 层，仅依赖标准库、`channel_probe` 与 `review_lenses`，不反向导入 `review_channel` 或 `channel_adapter`（无环）。
- 写集严格受控；`src/codist/review.py` 零改动；未改账本、图纸、ARCH、`reviews/**`、`prd/**`、`.codist/**`、`tests/test_review_channel.py`；未执行任何 Git 写操作；未开宿主 Goal。

## ② 改动文件与实测行数

| 文件 | 操作 | 实测行数（`splitlines()`） | 变更量与说明 |
| --- | --- | ---: | --- |
| `src/codist/review_transport.py` | 新建 | **391**（≤400 硬顶） | 共享只读选组（`plan_readonly`、`readonly_proof`、`is_pure_fixture`）、`TransportIO` 注入协议、`run_readonly` 执行/回退循环、候选字节预算与 Unicode/ASCII 纯空白过滤（`_is_blank_bytes`）、Windows 全量保留设备名校验（`_is_windows_reserved`）、真实尝试记录（`TransportAttempt`/`TransportResult`：无退出码记 `None`/`null` 不补 0、`answer_sha256` 固定绑定 `raw`、模拟通道 `fake` 分离至 `simulated_attempts` 且强制 `exit_code=None`、超时/启动失败固定映射不泄命令或 `stderr`、非模拟通道要求显式布尔 `ok is True` 与 `terminal == "succeeded"` 且失败结果缺字段/非 `int` 退出码记 `invalid_exec_result` 继续回退）。 |
| `src/codist/review_channel.py` | 修改 | **1373**（原 1402，目标 1352–1377） | `+31 / -60`，**迁出 60 行、净减 29 行**。迁出执行/回退/限量循环；保留 `_readonly_proof` 导出与 `review_once`（code 三栏语义不变）；提供适配器绑定入口 `_split_outputs`（白名单 `_ANSWER_SOURCES` 区分正文与适配器诊断）、`_transport_io` 及中性共享入口 `readonly_transport`（`declarations.authority_of: review_channel#readonly_transport`）。 |
| `tests/test_doc_review_run.py` | 新建 | **782** | `DocReviewRun` 四条传输前置用例（C-01…C-04），离线禁 socket，走原生 `ChannelAdapter(runner=...)` 接缝；覆盖四类文档中性题面、code 包装等价、无只读凭据反例、Windows 保留设备名、畸形探针、适配器诊断不进 `decode`、`fake` 不写模拟退出码、`exec_result` 缺失/不完整/非法类型退出码、空/全角空格备用文件、超时/启动异常脱敏、AST 防环检查等；明确标注「传输前置，端到端由 T03 验证」。 |
| `src/codist/review.py` | 未改动 | **2090** | `git diff --stat -- src/codist/review.py` 为空（0 行改动）；继续经既有 `review_once` 调用共享传输。 |

## ③ C-01…C-04、三组回归与格式门禁退出码

> 注：本机 `py` 默认未带 `src` 进 `sys.path`，以下测试与门禁均在 `PYTHONPATH=src` 下实测。

| 项 | 命令 | 退出码 | 实测结果 |
| --- | --- | ---: | --- |
| C-01 | `py -X utf8 -m unittest tests.test_doc_review_run.DocReviewRun.test_four_document_types_execute_then_register` | **0** | `Ran 1 test in 0.147s - OK` |
| C-02 | `py -X utf8 -m unittest tests.test_doc_review_run.DocReviewRun.test_probe_only_or_empty_answer_fails` | **0** | `Ran 1 test in 0.216s - OK` |
| C-03 | `py -X utf8 -m unittest tests.test_doc_review_run.DocReviewRun.test_fallback_records_actual_exits` | **0** | `Ran 1 test in 0.062s - OK` |
| C-04 | `py -X utf8 -m unittest tests.test_doc_review_run.DocReviewRun.test_fallback_exhaustion_fails_without_fake_exit` | **0** | `Ran 1 test in 0.128s - OK` |
| 回归 1 | `py -X utf8 -m unittest tests.test_review_channel tests.test_review_run_path` | **0** | `Ran 48 tests in 2.327s - OK` |
| 回归 2 | `py -X utf8 -m unittest tests.test_review_bridge` | **0** | `Ran 28 tests in 36.685s - OK` |
| 回归 3 | `py -X utf8 -m unittest tests.test_m10_dispatch_wiring tests.test_review_debt_dispute_atomic` | **0** | `Ran 50 tests in 52.103s - OK` |
| diff check | `git diff --check -- src/codist/review_channel.py src/codist/review_transport.py tests/test_doc_review_run.py` | **0** | 无空白/冲突标记错误（仅既有 CRLF 提示） |

## ④ `arch check` 与 `headroom` 实测输出

- `py -X utf8 -m codist.arch check arch/ARCH-0001.md --root .` → 退出码 **0**

```text
arch.line_limit: 400
W_ARCH_BUDGET_UNCALIBRATED /drivers/7/calibrated: 预算尚未校准
```

- `py -X utf8 -m codist.arch headroom --root .` → 退出码 **0**（写集内无负剩余，相关行节选）

```text
arch.line_limit: 400
src/codist/review.py: 2090 (remaining: 0, default_remaining: 200)
src/codist/review_channel.py: 1373 (remaining: 0, default_remaining: 200)
src/codist/review_transport.py: 391
```

## 自评审记录（`gpt-6.2-astra`，共 6 轮，全部落盘）

| 轮次 | 评审单 | 落盘报告 | P0 | P1 | P2 | P3 | 结论 |
| --- | --- | --- | ---: | ---: | ---: | ---: | --- |
| R1 | `dispatch/DRW-0056/T01/review-task-r1.md` | `dispatch/DRW-0056/T01/astra-r1.md` | 0 | 3 | 4 | 1 | `fail` |
| R2 | `dispatch/DRW-0056/T01/review-task-r2.md` | `dispatch/DRW-0056/T01/astra-r2.md` | 0 | 1 | 5 | 1 | `fail` |
| R3 | `dispatch/DRW-0056/T01/review-task-r3.md` | `dispatch/DRW-0056/T01/astra-r3.md` | 0 | 1 | 2 | 0 | `fail` |
| R4 | `dispatch/DRW-0056/T01/review-task-r4.md` | `dispatch/DRW-0056/T01/astra-r4.md` | 0 | 0 | 3 | 0 | `fail` |
| R5 | `dispatch/DRW-0056/T01/review-task-r5.md` | `dispatch/DRW-0056/T01/astra-r5.md` | 0 | 0 | 1 | 0 | `fail` |
| R6 | `dispatch/DRW-0056/T01/review-task-r6.md` | `dispatch/DRW-0056/T01/astra-r6.md` | 0 | 0 | 0 | 0 | **`pass`** |

## ⑤ 剩余风险与边界说明

1. **传输前置边界**：本轮仅证明共享只读传输接缝与 code 路径无回归；四类文档（`prd`/`arch`/`drawing`/`milestones`）的文档执行、逐项证据、真实 CLI 入口及共享注册门验收分别归属 **T02** 与 **T03**，本轮不以 T01 绿灯冒充四类文档已审。
2. **行数余量**：`src/codist/review_transport.py` 经 6 轮评审边界加固后实测 391 行（在 400 行硬顶内，剩余 9 行余量），T02/T03 应通过消费 `review_channel.readonly_transport` 复用，不宜继续向 `review_transport.py` 堆积业务逻辑。
3. **两层字节预算边界**：`max_bytes` 严格控制传给 `decode` 回调的候选答卷字节上限；底层流/记录扫描预算（`_MAX_STDOUT_SCAN_BYTES` / `_MAX_RECORD_BYTES`）由 `channel_adapter` 控制，未在 T01 改适配器。
4. **环境注意**：本机运行 `py -X utf8 -m codist.*` 与 `unittest` 时需带 `PYTHONPATH=src`；`dispatch/DRW-0056/T01/blocked.md` 为上一轮 ARCH rev67 阻塞时留存的历史记录，本轮未删除。
