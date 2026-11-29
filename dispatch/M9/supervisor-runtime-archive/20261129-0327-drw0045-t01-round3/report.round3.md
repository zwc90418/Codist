# DRW-0045/T01 施工报告（收尾轮 — 达自审轮次上限收口）

- **Dispatch ID**: `D-fc610a4d6cc545d8ac37ac73e903b4e5`
- **Run ID**: `8ac0025672c5474993c3a1042ad3dc82`
- **终态声明**: `max_rounds_reached`（已写入 `run/workers/8ac0025672c5474993c3a1042ad3dc82/terminal.json`）
- **自审最后一轮结论**: `fail`（第 3 轮：`reviews/D-fc610a4d6cc545d8ac37ac73e903b4e5-r3.json`，SHA-256 `c878d4c33d9f782c298de265b12f042561d4802c0cca5b2b1aec8a8a56d5e35d`）

## 一、本班 4 条目标项状态（全部已修、红绿成对并通过评审复核）

| 原编号 | 主题 | 状态 | 实现要点与测试覆盖 |
|---|---|---|---|
| 原 F-02（P1，R20） | 准备阶段固定完整执行摘要 | **已修并核销** | `worker._prepare` 调用 `review_channel.exec_config_digests(root, resolved)` 将含 `argv`/`read_only`/`project` 的完整执行摘要固定在 `PreparedRun.exec_config_digests` 并传给 `HostReview.for_run`；准备后改命令行（公开摘要不变）即拒且零启动（`test_r3_f02_f04_f07_f12_closure_hardening` `finding='F-02'`）。 |
| 原 F-04（P1） | 第 2 轮起同步落盘轮次状态 | **已修并核销** | `round >= 2` 启动前同步 `_write_receipt(_BRIDGE_STATE_NAME, state_doc)`，写失败直接拒启动（`launch_count` 不增）并返回 `failed/state_persist_failed`；`_bridge_disk_summary` 同步核对已绑定未拒绝的 `review-request-*`，即使内存丢失且回执未落盘，收口仍拒早期报告（`finding='F-04'`）。 |
| 原 F-07（P2，R21） | 有界游标推进覆盖 >32 轮次 | **已修并核销** | `_scan_request_paths` 维护跨轮询推进的 `_round_cursor`（每轮最多直探 32 轮、目录枚举上限 128 项），`max_rounds=35` 且 200 个无关文件遮挡时第 33 轮仍在有限次轮询内受理（`finding='F-07'`）。 |
| 原 F-12（P2） | 隔离子进程配置漂移结构化原因 | **已修并核销** | `_host_review_cmd` 抛出漂移 `ConfigError` 前将 `{"code":"E_FIELD_OUT_OF_RANGE","reason":"config_drift"}` 写入宿主私有 `meta_out`，`_parse_review_failure` 映射为 `business_reject/config_drift`，与普通 `input_error/input_incomplete` 可区分（`finding='F-12'`）。 |

## 二、门禁与证据（红证早于实现修改）

| 步 | 证据 | 退出 | SHA-256 |
|---|---|---:|---|
| C-01（红证，4 项实测失败） | `run/workers/8ac0025672c5474993c3a1042ad3dc82/c01.log` | 1（预期） | `7c9dabbaf6b23a5592266a41bc26322d767c552961e9a2e1cdc6994e96c2065b` |
| 第 2 轮增量红证 | `run/workers/8ac0025672c5474993c3a1042ad3dc82/c01-r2.log` | 1（预期） | `176d1502dfcae26bc8031f8029c52dd2c22dabdafdb132e877411dc382aaed21` |
| C-02（17/17 通过） | `run/workers/8ac0025672c5474993c3a1042ad3dc82/c02.log` | 0 | `a3246bea837ce88c2326489db6daedeaac22f733b9ec68c47bd7f49b56724540` |
| C-03（185 项通过、1 跳过） | `run/workers/8ac0025672c5474993c3a1042ad3dc82/c03.log` | 0 | `e9256c1c4637194df3281859b4817c2d9ec4c580cb80c53234e2d841407d6a09` |
| C-04（`findings: []`） | `run/workers/8ac0025672c5474993c3a1042ad3dc82/c04.log` | 0 | `4f8d548e6cd517bd7680169bab70cb74b862e5a5eeecffcfd59d3966779a01d2` |
| 回归（`test_review_channel` + `test_worker_entry`） | `run/workers/8ac0025672c5474993c3a1042ad3dc82/regression.log` | 0 | `c47d2d65b0a7a25c869aae7d0836929507bdc500d23849b4db733398e3822905` |

- 规模与写集：`src/codist/review_channel.py` **1414/1415** 行、`src/codist/worker.py` **399/400** 行（净增 0）、`src/codist/worker_prompt.py` **399/400** 行（净增 0）；仅修改声明写集内文件，未改动回归套件及禁止路径。

## 三、宿主桥 3 轮自审记录与剩余待裁决项

- **第 1 轮**（`reviews/D-fc610a4d6cc545d8ac37ac73e903b4e5.json`）：`fail`；原 4 项均未复发，新基线检出 6 项（F-01 P1；F-02..F-05 P2；F-06 P3）。
- **第 2 轮**（`reviews/D-fc610a4d6cc545d8ac37ac73e903b4e5-r2.json`）：`fail`；核销 **F-01**（准备期固定 Git commit OID 并延迟归档）、**F-06**（消除摘要双份实现）；余 4 旧项（F-02..F-05）+ 2 新项（F-07、F-08）。
- **第 3 轮**（`reviews/D-fc610a4d6cc545d8ac37ac73e903b4e5-r3.json`）：`fail`；核销 **F-07**（模块导入期固定 `_EXEC_DIGEST_SRC`，零工作树源码读取）、**F-04**（`channel="fake"` 穿过真实隔离子进程产出 `completed` 与报告字节校验）、**F-05**（冷重建扫描不完整一律 fail-closed）。达本班 3 轮上限，余 **3 项（1 P1 + 2 P2）** 停下等裁决：
  1. **F-08（P1，R20）冷恢复信任边界**：热重建冲突拒收已核销，`_restore_disk_state` 已不再把 `dispatch/<task>/` 回执写入 `confirmed`；但冷恢复（内存 `_RUN_STATES` 丢失后）在目录扫描完整时仍按磁盘回执与报告字节核对放行，缺少独立于 worker 可写目录之外的宿主确认源。已尝试做法：在内存中区分 `confirmed`/`conflicts`/`cold_restored`，因写集与禁止路径限制未在 `run/supervisor/**` 或 `ledger/**` 另建宿主私密存储。建议裁决：明确冷恢复（无内存态）是否直接拒收放行，或在受控目录（如 `run/supervisor/` 或宿主临时目录外独立只读存储）定义宿主确认账本。
  2. **F-02（P2）冷重建后非法重投目标路径**：第 33 轮有效重投已按轮 O(1) 直查保护主回执，但当冷重建未收录该轮且收到**缺字段的非法重投**时，`_validate_request` 先返 `err_msg`，选拒绝目标路径时未再查 `_disk_round_handled(round_num)`。下一步：在 `if err_msg:` 选目标文件名时并入 `or self._disk_round_handled(round_num) is not None`（1 行可闭环）。
  3. **F-03（P2）配额耗尽后改写同轮与 >32 轮通知**：已改按不同轮次记 `_limit_notified_rounds` 且始终更新 `_seen_files`，解决了第 1 轮挤占第 2 轮和重复读取；但改写已通知轮次时不再覆写该轮回执以匹配新 `request_sha256`，且通知集合上限为 32 个不同轮次。下一步：对已通知轮次的改写覆盖写其自身单份拒绝回执（文件数仍 O(1) 有界），或统一将 `max_self_review_rounds` 上限与配额通知上限对齐。
