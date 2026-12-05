# 只读独立复审任务（R8）：DRW-0058 / T01「门禁一致性 A1+A2：受理钉 basis + 收口两栏」

你是只读复审者（`gpt-6.2-astra`，read-only）。**严禁修改任何文件、严禁运行测试套件（会挂死）**；请逐条复核 R7 报告（`dispatch/DRW-0058/T01/astra-r7.md`）列出的 4 条 P2 是否已全部闭环，并确认七文件范围内是否无剩余 P0/P1/P2/P3。

## 评审范围（仅审查本任务写集 7 个文件）

请忽略并行任务的工作树改动：

1. `src/codist/closure_policy.py`（实测 388 行，≤400，纯 domain 层无盘 IO/无子进程）
2. `src/codist/ledger_shapes.py`（实测 605 行，≤605，+0）
3. `src/codist/ledger_core.py`（实测 1106 行，≤1106，+4）
4. `src/codist/submit.py`（实测 719 行，≤720 / ≤726，+7）
5. `src/codist/closure_model.py`（实测 918 行，≤933 / ≤936，-12）
6. `src/codist/closure.py`（实测 1512 行，≤1513，+12）
7. `tests/test_m10_gate_consistency.py`（C-01 / C-02 离线测试）

## R7 四条 P2 逐条修复清单（请逐条核验源码与测试）

1. **R7 P2-1（事后重收集 → 改为同一次运行内联记录，零二次进程）**：
   - 删除原 `_collect_unittest_ids` 与 `_run_evidence` 的事后重收集循环，改为在 `src/codist/closure.py:685-716`（`_run_command`）对 `_is_close_unittest` 命令使用 `closure_policy.UNITTEST_RUN_SCRIPT` 执行**同一次** `unittest.TestProgram` 运行：通过 `TextTestResult.addSuccess` 在产生退出码的同一次运行中直接记录真实通过的套件成员，输出到独立临时文件 `CODIST_UNITTEST_RECORD`（运行前已从 `os.environ.pop` 移出，不污染测试环境、不改 stdout/stderr 与摘要）。仅当 `wasSuccessful()`、`not bad`、`passed` 非空、无 `skipped`/`expectedFailures`/`unexpectedSuccesses` 且 `testLoader.errors` 为空时落盘；拿不到记录则保留缺口。
   - 回归测试 `tests/test_m10_gate_consistency.py:559-567, 598`（`stateful_load_tests_single_run`）：`test_stateful_lt.py` 首次运行只选 `test_smoke` 并创建 `.lt_marker`，若事后重收集才会选 `test_bug`；断言历史栏与当前栏均拒绝。
2. **R7 P2-2（来源文件相对路径 + 测试 ID 成对核对 `rel_file::test_id`，来源不明不配对）**：
   - `UNITTEST_RUN_SCRIPT` 在 `_tag(t)` 中解析 `inspect.getsourcefile(type(t))`（回退模块 `__file__`），按初始快照根 `root` 解析相对路径并要求文件存在且位于 `root` 内，生成 `f"{rel}::{t.id()}"`；来源不明或越出 `root` 时置 `bad = True`（整次不写记录）。
   - `closure_policy._valid_test_tag` / `_valid_collected_ids`（`src/codist/closure_policy.py:224-234`）严格校验每条记录都含合法相对 `.py` 路径前缀 `rel::tid`，拒绝裸 ID 或非法路径；`_legacy_broad_green_pair` 要求 `red_ids <= green_ids`。
   - 回归测试 `tests/test_m10_gate_consistency.py:589-599, 628-634` 覆盖 `suite_a/test_same.py` vs `suite_b/test_same.py`（端到端 `same_id_different_source_files`）以及无来源文件前缀的单元反例（`missing_source_file_prefix`、`different_source_file_same_id`）。
3. **R7 P2-3（接受无参数 `{python} -m unittest`，与 `discover` 等价）**：
   - `_is_close_unittest`（`src/codist/closure.py:662`）接受 `entry[:2] == ["-m", "unittest"]`（含 `entry[2:] == []` 空参数列表），删除原 `len(tokens) >= 4` 限制。
   - 回归测试 `tests/test_m10_gate_consistency.py:612`（`covering_bare_unittest`）验证 `{python} -m unittest` 与 `discover -s tests -t .` 等价，历史栏通过、当前栏拒绝。
4. **R7 P2-4（按字节读取记录文件，stderr 非 UTF-8 不中断收口）**：
   - `_run_command` 全程按二进制 `TemporaryFile` 捕获 stdout/stderr（不用 `text=True`），并按 `rec_file.read_bytes()` 读取记录文件交由 `closure_policy.parse_collected_test_ids` 解码（捕获 `UnicodeDecodeError`/`ValueError` 返回 `None`，`OSError` 亦捕获按无证据处理）。
   - 回归测试 `tests/test_m10_gate_consistency.py:568-573, 613, 628` 覆盖 `test_bad_bytes.py`（导入期向 `sys.stderr.buffer` 写入 `b"\xff\xfe\n"` 仍正常完成两栏判定）以及 `parse_collected_test_ids(b"\xff\xfe") is None`。

## 输出格式要求

请在答复开头给出清晰摘要块：
- `verdict: pass` 或 `verdict: fail`
- `counts: P0=<n>, P1=<n>, P2=<n>, P3=<n>`

请逐条确认 R7 四条 P2 的闭环状态，并报告七文件范围内是否仍有任何 P0/P1/P2/P3。
