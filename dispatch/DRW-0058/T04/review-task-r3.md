# 三轮复审：DRW-0058 rev2 / T04「收口豁免输入清单、红证绑定与配对权威 repair」

你是独立只读评审者（`gpt-6.2-astra`，read-only，**不要运行测试套件、不要写盘**）。只读代码、图纸、调查、前两轮评审与测试。

## 权威与上轮基线

- `drawings/DRW-0058.md` 的 T04 块：D-15…D-31、C-09…C-11、`must_not`、`done_when`。
- `dispatch/M10/investigation-0058-t02-scope-result.md`：逐项裁决。
- `dispatch/DRW-0058/T04/astra-r1.md` 与 `dispatch/DRW-0058/T04/astra-r2.md`（R2 剩余写集内 5×P1、4×P2、1×P3：F01、F03a/b/c、F04、F05、F06、F07、N01、N02；以及外部非写集 2×P2：F08、X01）。
- 写集与行数上限见图纸 T04 `declarations`；`review*.py`、`worker.py`、`channel_adapter.py`、`process_tree.py`、`supervisor*.py`、`drawing*.py`、`arch/**`、`ledger/**`、`tests/test_m10_waiver.py` 禁改。

## 本轮已改范围（逐项关闭 R2 全部写集内 10 项）

1. **F01（P1）**：`closure_red_receipt._verify_code_report` 核验正式 `schema == "codist/review@2"`、`type == "code"`、`input.artifact`（`kind="code"`, `id=target`, `rev=1`, `sha256`）与 `rubric.lenses.dispatch_id` 并返回报告绑定的 `art_sha`；`_load_bound_receipt` 强制要求 `receipt.review` 为映射且 `report_sha256 == evidence.report`（拒绝缺失/`None`/`"pending"`），并交叉核对 `receipt.artifact.hash == rep_art_sha`。`tests/test_m10_gate_consistency.py` 改用真实 `worker_receipt.code_receipt` + `"codist/review@2"` 生成正例，补齐缺 `review`、`"pending"`、同任务同派发但报告制品摘要不符三个反例。
2. **F03a（P1）**：`closure_model.py` 新增 `is_narrow_green` 并统一 `command_passed(..., cmd=..., strict_narrow=True)`；`case_results` 的 `setup` 与 `case` 的 `ok` 与 L1 finding 共用同一判定；`closure._run_cases` 改为按 `command_passed(result, 0, None, cmd=cmd)` 判定 setup 停止条件，`_ac_passed` 同步传入 `cmd=`；`_ac_findings`（`kind="command"`）与 `_task_findings` 均对精确窄绿强制要求 `runner_passed is True`。`tests/test_m10_gate_hardening.py` 增补正式 `verify.kind="cases"`（含 `setup` 跳过阻断后续 case）的真通过/skip/空输出测试，并断言前两者 `confirm` 退出 2 且账本零追加。
3. **F03b（P2）**：`closure_model.three_column_report` 新增可选参数 `full_entries`，`closure.py` 传入完整 `entries` 计算 `verified` 后再投影到 `summary` 行（不往公开摘要泄 `runner_passed`，保留历史摘要与 `evidence_digest` 兼容）。`test_m10_gate_hardening.py` 经 `closure.check(..., as_json=True)` 断言 `columns.verified` 排除 skip/空输出窄绿且不含 `runner_passed`。
4. **F03c（P1）**：`waiver_receipt_model.py`（净增仍 0 行，189/189）仅对声明的精确窄绿（`expect_exit==0`、无 `expect_code`、非 `intent=="red"`、`narrow_assertion_key` 非空）强制要求 `runner_passed is True`，合法非零负控制与普通命令不受误杀。`test_m10_gate_hardening.py` 覆盖窄绿缺字段/False 拒、合法非零负控制 `runner_passed=False` 放行、普通非测试命令放行。
5. **F04（P1）**：`gate_pairing_core.py` 统一归一化 `\r\n`，移除 `_PT_BAD_FAIL_RE` 对异常名的全文关键词禁令，改由 `_pytest_final_is_assertion` 绑定最终失败异常（跳过 `Captured` 输出段、按异常链分隔取最后一段、核对 `<file>:<line>: <Exc>` / 最后一段 `E ` 块，同时兼顾 80 列截断与无 traceback 的 `--tb=no` 汇总一致性）。`test_m10_gate_hardening.py` 增补原生 pytest 真断言消息含 `ImportError`（`-q` 与 `-q --tb=short -rN` 均过）及 `AssertionError -> RuntimeError` 异常链（`-q`/`-rN`/`--tb=short -rN` 均拒）。
6. **F05（P1）**：`gate_pairing_core.verify_red_receipt` 保留派发级 `("gate", did, rec_sha, gidx)`，并将路径与物理文件身份消费键改为本批独立的 `("file", path, out_sha)` 与 `("inode", fid, out_sha)`。`test_m10_gate_consistency.py` 增补两任务、两份独立正式派发与收据硬链接同一物理红输出时最多成功一对的反例。
7. **F06（P2）**：`drawing_checks._repo_fold_case(root)` 在验证边界以只读 `samefile` 探测仓库路径大小写语义并传入 `gate_pairing.check_authoring_negatives(..., fold_case=...)` 与 `gate_pairing_core` 纯内核；`test_m10_gate_consistency.py` 显式分别覆盖 `fold_case=True` 与 `fold_case=False`（两种口径均保留节点名大小写）以及宿主边界验证。
8. **F07（P2）**：`closure_red_receipt._bundle_impl_mtimes` 从已核摘要的同一份 bundle 字节验证完整 `codist/code-bundle@1` 结构不变量（`is_offset_time(at)`、`code_facts.diff_path`、`diff_hash`、`undeclared`、`files` 精确集合等于 `{*changed, diff_path}` 且 `diff_path` 摘要匹配、无自引用与大小写冲突）。`test_m10_gate_consistency.py` 增补近似合法伪造对象反例（同步更新报告/收据/信封摘要）与正式空 `changed=[]` `code_bundle.build_bundle` 正例。
9. **N01（P2）**：`ledger_store._waiver_tree`（422/423 行）改为 64 KiB 分块流式计算 SHA-256 并边读边复制，消除 `child.read_bytes()` 整文件入内存。`test_m10_gate_hardening.py` 经正式 `closure._collect` 覆盖超 16 MiB 红输出任务拒且相邻正常任务通过。
10. **N02（P3）**：`test_m10_gate_consistency.py` 将红/绿畸形 `run.id` 断言钉准为 `code == "E_STEP_NO_RUN"` 且 `path == f"/tasks/0/steps/{step_idx}/run"`。

## 已知外部非写集项（worker 禁改）

- **F08（P2，外部非写集）**：`arch/ARCH-0001.md`（rev69）尚未登记 `gate_pairing_core`（domain）与 `closure_red_receipt`（service）；本次仅新增 `waiver_receipt_model`（domain）→ `gate_pairing_core`（domain）一条同层无环边，待督导登记后全树无 T04 架构报错。
- **X01（P2，外部非写集）**：`tests/test_m10_waiver.py:906` 历史 M10A 夹具把未注册 `@7` 候选的 wiring 负例写成模块级 `unittest tests.test_demo`，被 A4（`AC-221/c4`）按规矩阻断 `E_STEP_INTENT`，该测试文件不在 T04 写集内。

## 必须核查

1. 逐项核查 R2 写集内 10 项（F01、F03a、F03b、F03c、F04、F05、F06、F07、N01、N02）是否全部关闭且无新回归。
2. 复核 `waiver_receipt_model -> gate_pairing_core` 及全部新增依赖边是否满足 ARCH 层规则且无环。
3. 核查写集边界、17 个文件物理行数上限（含 `waiver_receipt_model.py` 净增 0 行、`ledger_store.py` ≤423、`gate_pairing_core.py` ≤360、`closure_model.py` ≤925、`test_m10_gate_consistency.py` ≤2150）、禁改文件未动、T01/T02 原断言与 `M9.json` 字节未损。
4. 明确区分：**worker 写集内 P0/P1/P2/P3 计数** vs **外部非写集前置项（F08/X01）**。

## 输出

1. 首行 `verdict: pass` 或 `verdict: fail`；有 P0/P1/P2 即 fail。
2. `P0=N P1=N P2=N P3=N`（并注明其中写集内数量与外部非写集数量）。
3. Findings：`id | severity | file:line | 问题 | 可执行修法`。
4. R2 全部 12 项（F01、F03a/b/c、F04–F08、N01–N02、X01）闭环状态表。
5. 静态不可证处明确写「静态不可证」。
