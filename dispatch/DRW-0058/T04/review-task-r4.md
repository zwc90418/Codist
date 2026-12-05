# 四轮复审：DRW-0058 rev2 / T04「收口豁免输入清单、红证绑定与配对权威 repair」

你是独立只读评审者（`gpt-6.2-astra`，read-only，**不要运行测试套件、不要写盘**）。只读代码、图纸、前轮评审与测试。

## 权威与上轮基线

- `drawings/DRW-0058.md` 的 T04 块：D-15…D-31、C-09…C-11、`must_not`、`done_when`。
- `dispatch/DRW-0058/T04/astra-r3.md`：三轮结论为 **worker 写集内 `P0=0 P1=3 P2=5 P3=0`**（R3-01、F01、F05、F04、F06、F07、N01、R3-02）；**外部非写集 `P0=0 P1=0 P2=2 P3=0`**（仅 F08、X01）。
- 写集与行数上限见图纸 T04 `declarations`；`review*.py`、`worker.py`、`channel_adapter.py`、`process_tree.py`、`supervisor*.py`、`drawing*.py`（除授权 D-27 `drawing_checks.py`）、`arch/**`、`ledger/**`、`tests/test_m10_waiver.py` 禁改。

## 本轮已改范围（逐项关闭 R3 写集内全部 8 项）

1. **R3-01（P1）**：`gate_pairing_core._narrow_pytest_key` 改为结构化选项解析，识别不改变测试选择范围的展示选项（`--no-summary`、`-r<val>`/`-r <val>`、`--tb`/`--color`/`--capture` 及其 `=` 形式），仍拦截 `-k`/`-m`/`--ignore` 等选择参数。`tests/test_m10_gate_hardening.py` 改为由同一份 `argv` 列表同时生成子进程执行参数与 `runner_output_failed` 判定命令，并增补带 `-rN` 的 skip 精确 pytest 绿门走正式 `closure.confirm` 返回 2 且账本零追加。
2. **F01（P1）**：`closure_red_receipt._load_bound_receipt` 在无 basis 分支对已核摘要收据调用 `worker_receipt.check_receipt(dict(parsed))` 校验完整正式收据合同（继续要求完成态 `review` 映射及 `report_sha256` 相等）；`_verify_code_report` 改为 `gate_pairing_core._is_int` 拦截布尔 `rev=True`，并核对正式 `review_schema.ARTIFACT_FIELDS` 全字段（`kind`/`id`/`rev==1`/`label`/`path`/`sha256`/`bytes_len` 且 `bytes_len == len(braw)`）。`tests/test_m10_gate_consistency.py` 补全正例 `label`/`bytes_len`，并增补残缺 `review` 映射与布尔 `rev=True` 两个同步摘要反例。
3. **F05（P1）**：`closure_red_receipt.collect_red_evidence` 将单柄采集的 `file_id` 写入 `timing[subject]`；`verify_red_timing` 锁内单柄 `fstat` 复核 `live_fid == row["file_id"]` 及批内 `seen_fids` 唯一性。`tests/test_m10_gate_hardening.py` 增补两任务、两份同字节同 mtime 独立红输出在进锁前被替换成硬链接的锁竞争用例，断言 `confirm` 返回 2 且零追加。
4. **F04（P2）**：`gate_pairing_core.runner_output_failed` 先以 `_PT_CAP_BLOCK_RE` 剔除 `Captured` 输出段，仅在 pytest 结果统计行（`_PT_STAT_LINE_RE`）核查多例与混合状态（`_PT_BAD_FAIL_STAT_RE`）。`tests/test_m10_gate_hardening.py` 增补捕获 stdout 含 `1 passed` 的真实单例断言失败（`-q` 与 `-q -s` 均过）并保留 `1 failed, 1 passed` 混合结果拒绝用例。
5. **F06（P2）**：`tests/test_m10_gate_consistency.py` 改为在传给 `drawing.validate_machine` 的同一临时仓内创建 `tests/test_demo.py`，不复用 `drawing_checks._repo_fold_case`，独立用 `os.path.samefile` 建立预期并验证 `list/full`。
6. **F07（P2）**：`closure_red_receipt._bundle_impl_mtimes` 改为在归一化前直接调用 `code_bundle._relative` 校验 `changed`/`declared`/`files`/`diff_path` 原始路径合同。`tests/test_m10_gate_consistency.py` 增补只改 `code_facts.diff_path` 为 `./...` 拼写的同步摘要反例，保留正式空 `changed` 正例。
7. **N01（P2）**：`tests/test_m10_gate_hardening.py` 建立完整可通过的正式红证链（`drawing.validated` + `dispatch.*` + `DoneEnvelope` + `codist/review@2` + `worker_receipt.code_receipt` + `code_bundle.build_bundle`），断言限内红输出时 `(T01, T02) == (True, True)`，换超 16 MiB 并同步摘要后仅 T01 翻为 `False` 且 spy 证明 `_read_bounded_with_stat` 实际抵达 `C-01-red.out`。
8. **R3-02（P2）**：C-05（`test_m10_gate_consistency.py`）、C-09（`test_m10_waiver_archive.py`）、C-10（`test_m10_gate_hardening.py`）的归档零读取探针均改为拦截 `Path.open`（覆盖 `open("rb")` 与 `read_bytes`/`read_text`），访问 `replay-basis` 即刻抛出 `AssertionError`，保留三种归档状态摘要断言。

## 必须核查

1. 逐项核查 R3 写集内 8 项（R3-01、F01、F05、F04、F06、F07、N01、R3-02）是否全部彻底关闭，是否存在新回归或遗漏。
2. 核查 17 个文件物理行数上限（当前 `ledger_store` 422/423、`gate_pairing_core` 353/360、`closure_red_receipt` 229/240、`waiver_receipt_model` 189/189 净增 0、`test_m10_gate_consistency` 2137/2150、`test_m10_waiver_archive` 272/300、`test_m10_gate_hardening` 391/400）、写集边界与禁改约束。
3. 明确给出 **worker 写集内 P0/P1/P2/P3 计数** 与 **外部非写集前置项（F08、X01）计数**。

## 输出

1. 首行 `verdict: pass` 或 `verdict: fail`。
2. `P0=N P1=N P2=N P3=N`（分别标明 worker 写集内计数与外部非写集计数）。
3. Findings：`id | severity | file:line | 问题 | 可执行修法`。
4. R3 全部 10 项（8 写集内 + 2 外部）闭环状态表。
5. 静态不可证处明确写「静态不可证」。
