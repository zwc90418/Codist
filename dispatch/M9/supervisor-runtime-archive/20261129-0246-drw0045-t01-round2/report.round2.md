# DRW-0045/T01 施工报告（修复轮 — 达自审轮次上限收口）

- **Dispatch ID**: `D-2e4cb68790e54f4599581d83794d79b7`
- **Run ID**: `67d5b1aa3695413db167e5cf7f3f059c`
- **终态声明**: `max_rounds_reached`（已写入 `run/workers/67d5b1aa3695413db167e5cf7f3f059c/terminal.json`）
- **自审最后一轮结论**: `fail`（第 3 轮：`reviews/D-2e4cb68790e54f4599581d83794d79b7-r3.json`，SHA-256 `7f45c981a1592fdb2d21cd3d174a6b50b8f1f1309b48f39f12f90613c9bcb0bd`）

## 一、本轮 5 条目标项状态

| 原编号 | 主题 | 状态 | 实现要点与测试覆盖 |
|---|---|---|---|
| F-12（P1） | 超限/不可读请求的可匹配回执 | **已修并验证** | `_read_request` 对超过 1 MiB、目录项、不可读普通文件返回 `request_sha256=None` 且 `reason="request_unreadable"`；新增公共匹配器 `bridge_receipt_matches` 并同步更新 `worker_prompt.py` 第 2 步显式拒绝分支，保留读取上限与跨 run 隔离（`test_f12_unreadable_request_correlation`）。 |
| F-13（P1） | 迟到报告 / 待发回执 / 桥收口放行 | **已修并验证** | `bridge_report_allowed` 对启用桥的运行以宿主确认 `completed` + 报告摘要匹配 + 最新轮为唯一放行条件，缺失/仅内存待发/超时/超时后新报告一律拒；`close()` 在 join 后补刷待发回执；未启用桥的直调路径显式区分（`test_f13_bridge_completed_required_for_closure`、`test_r2_f02_f04_f06_f07_f09_f10_f11_hardening`）。 |
| F-16（P2） | 回执大小合同写读一致 | **已修并验证** | 定义独立常量 `BRIDGE_MAX_RECEIPT_BYTES = 65536`；写端 `_cap_ignored` + `_serialize_receipt` 保证回执不越界并标 `ignored_fields_truncated`；读端 `read_bridge_receipt` 越界直接返回 `E_FIELD_OUT_OF_RANGE` / `receipt_too_large`（`test_f16_receipt_size_contract`）。 |
| F-17（P2） | 重复投递不撤销已完成轮次 | **已修并验证** | 已受理轮的后续拒绝回执写入独立路径 `review-result-<round>.rejected.json`，不覆盖主 `review-result-<round>.json` 与收口资格；`worker_prompt.py` 第 2 步同时等待两路径（`test_f17_duplicate_preserves_completed_round`）。 |
| F-18（P2，R20） | 单句柄读取与摘要绑定 | **已修并验证** | 删除按路径二次打开的 `_stream_sha256`；`_open_regular_fd` 在 `_pin_task_dir` 租约内单次打开并验证非链接单硬链普通文件（POSIX `dir_fd` + `O_NOFOLLOW`；Windows `FILE_FLAG_OPEN_REPARSE_POINT` + 句柄属性校验），同句柄单遍完成大小检查、读取与哈希（`test_f18_pinned_handle_read_and_hash`）。 |

## 二、门禁与证据（红证早于实现修改）

| 步 | 证据 | 退出 | SHA-256 |
|---|---|---:|---|
| C-01 | `run/01-C-01.out` | 1（预期） | `03b602544db75a01e036da64eec45d21f8d4c713fe12e0333bfbdc6fe06c2070` |
| C-02 | `run/workers/67d5b1aa3695413db167e5cf7f3f059c/c02.log` | 0 | `690d7b119a7ebb2f7e83ee59c92748ce4f87db31da411efcf6e83dcb197a2b36` |
| C-03 | `run/workers/67d5b1aa3695413db167e5cf7f3f059c/c03.log` | 0 | `7e4edc768412b7077e03495fa15577567d8fb40acbd227232bf1131ea437ebf6` |
| C-04 | `run/workers/67d5b1aa3695413db167e5cf7f3f059c/c04.log` | 0 | `4f8d548e6cd517bd7680169bab70cb74b862e5a5eeecffcfd59d3966779a01d2` |
| 回归（71 项） | `run/workers/67d5b1aa3695413db167e5cf7f3f059c/regression.log` | 0 | `297995ebe2bb0b7c6ec9a220e3f2571aaf8ae630f4cc621749e999e0e13f2178` |

- 规模检查：`src/codist/review_channel.py` 1414/1415 行、`src/codist/worker.py` 399/400 行（净增 0）、`src/codist/worker_prompt.py` 399/400 行（净增 0）；`codist.arch check` `findings: []`。
- 写集严格限定在 `src/codist/review_channel.py`、`src/codist/worker.py`、`src/codist/worker_prompt.py`、`tests/test_review_bridge.py`，未修改回归套件与任何禁止路径。

## 三、宿主桥自审记录与剩余阻断项（第 3 轮）

- **第 1 轮**（`reviews/D-2e4cb68790e54f4599581d83794d79b7.json`）：`fail`（4 P1 + 3 P2 + 1 P3：F-01..F-08）。
- **第 2 轮**（`reviews/D-2e4cb68790e54f4599581d83794d79b7-r2.json`）：`fail`；核销 F-01、F-03、F-05、F-08；余 7 项（F-02、F-04、F-06、F-07、F-09、F-10、F-11）。
- **第 3 轮**（`reviews/D-2e4cb68790e54f4599581d83794d79b7-r3.json`）：`fail`；核销 F-06、F-09、F-10、F-11；达本班 3 轮上限，余 **4 项（2 P1 + 2 P2）** 未清：
  1. **F-02（P1，R20）**：`worker.py:248` 生成 `PreparedRun` 时只存公开 `config_digest`，完整执行摘要在 `HostReview.__init__` 才首次计算，准备与构桥之间若 `argv` 漂移会把漂移后配置当基准。下一步：在 `PreparedRun` 准备阶段即固定完整执行摘要并传给 `HostReview.for_run`。
  2. **F-04（P1）**：第 2 轮启动前写 `.bridge-state.json` 仍走 `_publish_receipt`（遇 `OSError` 入队后继续启动），若本轮标记与超时回执均未落盘且丢失内存状态，磁盘仍只见 `latest_round=1`。下一步：第 2 轮及以上启动前必须同步落盘 `.bridge-state.json`，写失败直接拒绝启动并发布失败回执。
  3. **F-07（P2，R21）**：`_scan_request_paths` 直接探测只到 `min(max_rounds, 32)`，当配置 `max_rounds > 32` 且第 33 轮位于目录前 128 项之外时仍会饥饿。下一步：跨 `poll_once` 推进有界扫描游标或统一显式轮次上限。
  4. **F-12（P2）**：隔离子进程 `_host_review_cmd` 抛出 `ConfigError('E_FIELD_OUT_OF_RANGE', '/agents', 'config_drift')` 时未将 `reason="config_drift"` 写入 `meta_out`，被 `_parse_review_failure` 归为 `input_error/input_incomplete`。下一步：在 `_r` 抛出前将 `{"code": "E_FIELD_OUT_OF_RANGE", "reason": "config_drift"}` 写入 `meta_out`，并在 `_parse_review_failure` 按结构化 `reason=="config_drift"` 映射为 `business_reject/config_drift`。
