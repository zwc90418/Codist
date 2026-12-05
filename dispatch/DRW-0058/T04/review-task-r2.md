# 二轮复审：DRW-0058 rev2 / T04「收口豁免输入清单、红证绑定与配对权威 repair」

你是独立只读评审者（`gpt-6.2-astra`，read-only，**不要运行测试套件、不要写盘**）。只读代码、图纸、调查、PRD、一轮评审与测试。

## 权威与上轮基线

- `drawings/DRW-0058.md` 的 T04 块：D-15…D-31、C-09…C-11、`must_not`、`done_when`。
- `dispatch/M10/investigation-0058-t02-scope-result.md`：逐项裁决。
- `dispatch/DRW-0058/T02/astra-r2.md`：R2-01…R2-16 原文。
- `dispatch/DRW-0058/T04/astra-r1.md`：一轮评审结论（`P1=6 P2=4`，F01–F10）。
- 写集与行数上限见图纸 T04 `declarations`；`review*.py`、`worker.py`、`channel_adapter.py`、`process_tree.py`、`supervisor*.py`、`drawing*.py`、`arch/**`、`ledger/**`、`tests/test_m10_waiver.py` 禁改。

## 本轮已改范围（逐项对照 F01–F10）

1. **F01（P1，正式 `DoneEnvelope` 合同）**：`closure_red_receipt.py` 改为按真实 worker 生产合同核验 `report_path`（`reviews/*.json`）、`evidence.report` 摘要、评审原件归属（`type=code`、`input.artifact.id == target`、`rubric.lenses.dispatch_id == dispatch_id`）及 `receipt.review.report_sha256 == evidence.report`，并独立读取任务目录 `report.md` 核验红步行；`tests/test_m10_gate_consistency.py` 改为真实 producer 形状并覆写正常报告、`-r2` 报告与换报告反例。
2. **F02（P1，消除配对内核循环导入）**：`gate_pairing_core.py` 移除对 `supervisor_reconcile` 的导入及 `parse_bound_envelope`；将信封解析下沉至 `closure_red_receipt.py` 并从 `gate_pairing.py` 移除重导出；C-11 增补新解释器分别先导入 `codist.gate_pairing_core` 与 `codist.closure_policy` 的冷导入断言。
3. **F03（P1，精确窄绿门强制 `runner_passed`）**：`closure_model.py`（`_task_findings`/`_ac_findings`/`command_passed`/`evidence_entries`）与 `waiver_receipt_model.py`（净增 0 行，仍 189 行）对精确单例测试绿门强制消费 `runner_passed is True` 并保留字段；C-10 断言 `c05_entry["runner_passed"] is True`，并在正式 `_collect` 下分别测试真通过、unittest `@unittest.skip`、空输出退出 0（`os._exit(0)`）与豁免复跑拒绝。
4. **F04（P1，pytest 断言失败确认）**：`gate_pairing_core.py` 的 `runner_output_failed` 修复多行 `\s+` 跨行误判为 `[ \t]+`，拦截 `ModuleNotFoundError/ImportError/SyntaxError/IndentationError` 与非断言 `FAILED ... - <OtherError>` 汇总行，并要求明确断言失败标记（`_PT_ASSERT_FAIL_RE`）；原生 pytest 探针增补真实 `assert` 失败 vs 方法内延迟导入错、非断言运行时错（`ZeroDivisionError`）、`--tb=no -rN` 无类型摘要与收集错成对反例。
5. **F05（P1，物理文件身份防硬链接复用）与 F10（P2，单柄有界读取）**：`closure_red_receipt.py` 改为单句柄 `_read_bounded_with_stat`（`os.fstat(fh.fileno())` + `fh.read(limit + 1)`），提取 `st_dev:st_ino` 作为 `file_id`（`st_ino == 0 and st_nlink > 1` 闭环拒绝）并传入 `gate_pairing_core.verify_red_receipt` 的消费键；增补两 gate 指向两硬链接最多消费一对与超限读取拒绝用例。
6. **F06（P1，pytest 路径大小写语义）**：`gate_pairing_core._normalize_pytest_target` 与文件消费键对 Windows/macOS 文件路径部分做 `casefold()`（保留节点名大小写）；增补 `tests/TEST_DEMO.py::test_bug` 大小写别名在 `list/full` 均阻断 `E_STEP_INTENT` 的回归。
7. **F07（P2，完整 `codist/code-bundle@1` 合同校验）**：`closure_red_receipt._bundle_impl_mtimes` 校验 `schema`、任务坐标、`changed` 显式列表、`declared`/`code_facts`/`at`、`files` 项字段及 `changed ⊆ files`；测试正例改用真实 `code_bundle.build_bundle` + `verify_bundle`，并增补摘要匹配的 `{}` 反例。
8. **F09（P2，`@3/@4` 固定黄金摘要与归档污染精准断言）**：`tests/test_m10_waiver_archive.py` 锁定独立固定的 `@3`/`@4` 黄金摘要，合法 `@3` 样本补跑 `closure.confirm`；归档污染 `@3` 反例配备完全一致的历史评审、授权与账本事件，断言 `decide` 停在「断言被跳过或删改」且正式 `_collect` 保留 `E_RUN_DEBT_EXPIRED`。
9. **附加补齐**：`test_m10_gate_hardening.py` 补齐红输出与实现文件双侧 mtime 翻转竞争子用例；`test_m10_gate_consistency.py` 将畸形 `run.id` 断言钉到确切错误码与 JSON path。
10. **已知非写集外部项（worker 禁改，需督导侧承接）**：
    - **F08**：`arch/ARCH-0001.md`（rev69）尚未登记新增模块 `gate_pairing_core`（domain）与 `closure_red_receipt`（service），`arch check` 仍报两者 `E_ARCH_MODULE_UNMAPPED` 及未归层 `E_ARCH_LAYER_IMPORT_INPUT`（除既知 `review_checks.py` 外无任何真实层方向违例）。
    - **`tests/test_m10_waiver.py:903-922`**：历史 M10A 夹具使用未注册 `@7` + `wiring[].negative = unittest tests.test_demo`（被 DRW-0058 A4 `AC-221/c4` 正确阻断 `E_STEP_INTENT`），该文件不在 T04 写集内。

## 必须核查

1. 逐项核查 **F01–F07、F09–F10** 是否彻底关闭，是否存在新引入回归、假绿、绕过或循环依赖。
2. 复核 `gate_pairing_core`（domain）与 `closure_red_receipt`（service）的全部生产依赖边在登记 ARCH 后是否严格满足层规则且无环。
3. 核查写集边界、17 个文件物理行数上限、禁改文件未动、T01/T02 原断言与 `M9.json` 字节未损。
4. 对 **F08** 及非写集项，请明确区分：**worker 写集内是否已无 P0/P1/P2**，以及外部督导前置项对总验收的影响。

## 输出

1. 首行 `verdict: pass` 或 `verdict: fail`；有 P0/P1/P2 即 fail。
2. `P0=N P1=N P2=N P3=N`。
3. Findings：`id | severity | file:line | 问题 | 可执行修法`。
4. 逐项列出 F01–F10 闭环状态表（已关 / 仍开 / 外部非写集）。
5. 静态不可证处明确写「静态不可证」。
