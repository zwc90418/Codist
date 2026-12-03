# 六轮复审：DRW-0058 rev2 / T04「收口豁免输入清单、红证绑定与配对权威 repair」

你是独立只读评审者（`gpt-6.2-astra`，read-only，**不要运行测试套件、不要写盘**）。只读代码、图纸、前轮评审与测试。

## 权威与上轮基线

- `drawings/DRW-0058.md` 的 T04 块：D-15…D-31、C-09…C-11、`must_not`、`done_when`。
- `dispatch/DRW-0058/T04/astra-r5.md`：五轮结论为 **worker 写集内 `P0=0 P1=2 P2=3 P3=0`**（R3-01、R5-01、F04、F07、R5-02）；**外部非写集 `P0=0 P1=0 P2=2 P3=0`**（仅 F08、X01）。
- 写集与行数上限见图纸 T04 `declarations`；`review*.py`、`worker.py`、`channel_adapter.py`、`process_tree.py`、`supervisor*.py`、`drawing*.py`（除授权 D-27 `drawing_checks.py`）、`arch/**`、`ledger/**`、`tests/test_m10_waiver.py` 禁改。

## 本轮已改范围（逐项关闭 R5 写集内全部 5 项）

1. **R3-01（P1）**：对照锁定版本 `pytest 8.3.5` 的全部 `Reporting` 与 `pytest-warnings` 展示选项，`gate_pairing_core._PT_SAFE` 与 `_PT_VAL_FLAGS` 完整纳入 `--no-fold-skipped`、`--no-showlocals`、`--xfail-tb`、`--strict-config`、`--strict-markers`、`--strict`、`--verbosity`、`--pythonwarnings` 等全部展示/告警选项（继续拦截 `-k`/`-m`/`--ignore`/`-o`/`-c`/`-p` 等会改变选择或配置的选项），`_PT_EQ_PREFIXES` 从 `_PT_VAL_FLAGS` 派生。`tests/test_m10_gate_hardening.py` 扩展正式 `closure.confirm` 参数表覆盖 `--verbosity=0` 真通过落账、`--verbosity=0` skip 退出 2 零追加、`--no-fold-skipped --no-showlocals` skip 退出 2 零追加。
2. **R5-01（P1）**：`closure_red_receipt._verify_code_report` 返回已核报告的 `input.materials` 映射，经 `_load_bound_receipt` 传入 `_bundle_impl_mtimes(..., expected_materials=...)`，按 `CodeBundle.materials()` 口径（`{"diff": diff_hash, "file:<path>": sha256}`）与同一份已核 bundle manifest 严格比较。`tests/test_m10_gate_consistency.py` 增补仅改 `input.materials["diff"]` 并同步外层摘要的正式消费反例。
3. **F04（P2）**：`gate_pairing_core.runner_output_failed` 改为先剥离 `Captured` 输出段（`pre_cap = _PT_CAPTURED_RE.split(head, maxsplit=1)[0]`），再在 `pre_cap` 上切分外层 `short test summary info`，确保捕获日志内的嵌套短摘要标题与 `FAILED ... - RuntimeError` 永不影响外层判定。`tests/test_m10_gate_hardening.py` 增补 `-q -rN` 下捕获嵌套短摘要、外层真实单例断言失败的原生 pytest 用例，保留混合结果拒绝断言。
4. **F07（P2）**：`tests/test_m10_gate_consistency.py` 改为使用仓库根级 `" sp.py"`（真首字符空格，旧 `normalize_rel.strip()` 会误改）与 `"sp.py"`：先令 `" sp.py"` 晚于红输出、`"sp.py"` 早于红输出，断言采集保留 `" sp.py"` 且锁内 `verify_red_timing` 返回 `True`；再仅翻转 `" sp.py"` 的 mtime 到早于红输出，断言 `verify_red_timing` 返回 `False`。
5. **R5-02（P2）**：`closure_red_receipt._verify_code_report` 改用单句柄 `_read_bounded_with_stat(root, rep_path, review_schema.MAX_REPORT_BYTES)` 按 64 KiB 上限读取报告，并用同一 `fstat` 核验 `rep_st.st_nlink == 1`。`tests/test_m10_gate_consistency.py` 增补尾随空白填充至 65,537 字节（同步摘要）与多硬链接两个正式消费反例。

## 必须核查

1. 逐项核查 R5 写集内 5 项（R3-01、R5-01、F04、F07、R5-02）是否全部彻底关闭，是否存在新回归。
2. 核查 17 个文件物理行数上限（`ledger_store` 422/423、`gate_pairing_core` 360/360、`closure_red_receipt` 240/240、`evidence_waiver` 300/310、`waiver_receipt_model` 189/189 净增 0、`test_m10_gate_consistency` 2147/2150、`test_m10_waiver_archive` 277/300、`test_m10_gate_hardening` 397/400）、写集边界与禁改约束。
3. 明确给出 **worker 写集内 P0/P1/P2/P3 计数** 与 **外部非写集前置项（F08、X01）计数**。

## 输出

1. 首行 `verdict: pass` 或 `verdict: fail`。
2. `P0=N P1=N P2=N P3=N`（分别标明 worker 写集内计数与外部非写集计数）。
3. Findings：`id | severity | file:line | 问题 | 可执行修法`。
4. R5 全部 7 项（5 写集内 + 2 外部）闭环状态表。
5. 静态不可证处明确写「静态不可证」。
