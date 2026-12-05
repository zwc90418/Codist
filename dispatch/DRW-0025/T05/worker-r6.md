root agent idle; waiting up to 1h30m0s for 1 background task(s)
正在运行 R6 验证用例、回归测试与架构检查并落盘 `run/39..41-*.out`，等待执行完成。
已完成裁定 R6（T05）对 P1-1 最后两个缺口的修复，两条验收命令均退出 `0`，证据 `run/39..41-*.out` 与 `gates.log`（前缀 `t05-r6`）已落盘，回执已追加至 [report.md](file:///F:/codist/dispatch/DRW-0025/T05/report.md#L92-L103)；未发起自评审，未写 Git。

### 改动摘要

| 缺口 | 实现位置 | 改动要点 |
|---|---|---|
| 1. 四方各自存在且逐一对齐 | [supervisor_wake.py](file:///F:/codist/src/codist/supervisor_wake.py#L60-L102) | `_parse_red_records` 分开返回 `report_recs` 与 `log_recs`（忽略 `gates.log` 中 `ANNOTATION` 与空前缀行）；`_verify_red_evidence` 要求 `.out`、`report.md` 对应行、`gates.log` 调用行、worker 收据条目（禁止 `None` 跳过，校验 `cmd`/`exit_code`/`output_sha256`）四方全部存在且一致，任一缺失或不等均返回 `red_evidence_missing`。全文件 400 行（≤400 上限）。 |
| 2. `actual_exit` 唯一性 | [supervisor_wake.py](file:///F:/codist/src/codist/supervisor_wake.py#L18) · [supervisor_wake.py](file:///F:/codist/src/codist/supervisor_wake.py#L54-L59) | `_out_actual_exit` 对 `.out` 头部（空行前）每一处匹配 `actual_exit\s*:`（不区分大小写）的行均计数，解析失败记 `None` 同样算一处；出现次数 ≠ 1 一律返回 `None` 拒收。 |
| 负例补齐 | [test_supervisor_wake.py](file:///F:/codist/tests/test_supervisor_wake.py#L95-L133) · [test_supervisor_wake.py](file:///F:/codist/tests/test_supervisor_wake.py#L331-L347) | `test_red_step_missing_or_invalid_evidence_wakes` 新增 `no_gates_log_line`、`no_report_row`、`no_receipt_gate`、`dup_actual_exit_invalid`（`actual_exit: 1` + `actual_exit: invalid`）四条负例，均断言唤醒 `red_evidence_missing` 且不产生 `task.completed` / `task.accepted`。 |

### 验收证据

| 编号 | 命令 | 退出 | 证据文件 | SHA-256 |
|---|---|---:|---|---|
| 39 | `py -X utf8 -m unittest -v ...test_red_and_green... ...test_red_step_missing_or_invalid_evidence_wakes ...test_real_gate_failure_overrides_worker_exit_zero` | 0 | [39-red-four-way.out](file:///F:/codist/dispatch/DRW-0025/T05/run/39-red-four-way.out) | `ee391d2a44c4704a7404cd2ab475c814f358236509b8068802e56001111912ad` |
| 40 | `py -X utf8 -m unittest tests.test_supervisor_wake tests.test_supervisor_loop`（33 项通过） | 0 | [40-targeted.out](file:///F:/codist/dispatch/DRW-0025/T05/run/40-targeted.out) | `5bd4a60b74241698d0a5651c0849b0bf8e7a35a098b607627cc0fa362a6bddc5` |
| 41 | `py -X utf8 -m codist.arch check arch/ARCH-0001.md` | 0 | [41-arch-check.out](file:///F:/codist/dispatch/DRW-0025/T05/run/41-arch-check.out) | `2862fc42b0100eb26d68e011fdcb2e50158f6833879091454891f6ec499d7a85` |

三笔调用记录已追加至 [gates.log](file:///F:/codist/dispatch/DRW-0025/T05/run/gates.log#L17-L19)。
