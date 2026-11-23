STATUS: done

**propose(continue)**：DRW-0023 rev4 的 T03 已完成；REQ-162 / AC-188 两条离线 case 均通过，R3 独立复审为 `pass`。提请督导验收 T03 的 I/O 交付，不提前验收 T07 的真实通道与 CLI 接线。

## 交付文件

- `src/codist/worker_status.py`（新建）：逐块追加、原子发布 11 字段状态、单次查询、按已提交偏移限量尾读。SHA-256：`7eade26c44f5cf8e3ca112a23a3f73e2beb93028858c1443defad1bf3974369e`。
- `tests/test_worker_status.py`（新建）：两个规定的离线用例，覆盖假通道、临时 CODIST_HOME、并发读写交错与失败重试。SHA-256：`33ba07f1bb8286735232eae19c08e746dbfb0226769e0d4388dd3afa8d6722ce`。
- 图纸未列的报告与评审任务书（均在本目录）：`report.md`、`review-task-r1.md`、`review-task-r2.md`、`review-task-r3.md`。
- 图纸未列的评审工具产物（均在本目录）：`review-r1.json`、`review-r2.json`、`review-r3.json`、`review-r1.attempt1.log`、`review-r2.attempt1.log`、`review-r3.attempt1.log`（日志由 Git 忽略）。未改图纸未列的既有生产代码、任何禁止写集、派工 prompt 或校验器。

## 验收证据

Windows 命令从仓库根执行，`PYTHONPATH=src`。

| 证据 | 命令 | 退出码与关键输出 |
|---|---|---|
| C-01 红 | `py -m unittest tests.test_worker_status.WorkerStatus.test_atomic_status_tracks_stream_and_phase` | 1，两个交付文件均不存在；`ModuleNotFoundError: No module named 'tests.test_worker_status'`；`FAILED (errors=1)` |
| C-02 / c1 | `py -m unittest tests.test_worker_status.WorkerStatus.test_atomic_status_tracks_stream_and_phase` | 0，`Ran 1 test / OK`；逐块落盘、四阶段、11 字段、读句柄跨替换、状态单查；替换失败与流关闭失败均不发布未提交水位，重试原块不重复 |
| C-03 / c2 | `py -m unittest tests.test_worker_status.WorkerStatus.test_watch_only_reads_appended_bytes` | 0，`Ran 1 test / OK`；既有大流不读，增长仅从旧偏移读取，静止与同尺寸触碰不读流，快照同尺寸更新可见；并发追加不重读，非法阶段实测拒绝 |
| AC-188 合跑 | `py -m unittest tests.test_worker_status.WorkerStatus` | 0，`Ran 2 tests / OK`；`wsl -d Ubuntu -- env PYTHONPATH=src python3.12 -m unittest tests.test_worker_status.WorkerStatus` 同样退出 0、2 项通过 |
| 架构门禁 | `py -m codist.arch check arch/ARCH-0001.md` | 0，告警从 7 到 8；唯一新增 `W_ARCH_PLANNED_MATERIALIZED`，指向 `src/codist/worker_status.py` |

邻接回归 `py -m unittest tests.test_worker_status.WorkerStatus tests.test_channel_adapter.ChannelAdapter tests.test_agents_config.AgentsConfig`：退出 0，`Ran 11 tests / OK`。

## 自评审与 §5 风险

- R1/R2/R3 均执行 `py scripts/review.py --prompt-file dispatch/DRW-0023/T03/review-task-rN.md --out dispatch/DRW-0023/T03/review-rN.json --model gpt-6.2-astra --effort high --timeout 900 --retries 2`（`N` 替换为轮次）；工具均退出 0，评审结论以 JSON 为准。R1：`fail`（1 P1、3 P2）；R2：`fail`（3 个 P2 已闭合，P1 余流关闭失败边界）；R3：`pass`（`findings=[]`）。R3 工具退出且 JSON 核实后才写本回执。
- **CASE_ASSERT**：X-02 文案重复 c1 首句；C-03 按其绑定的 AC-188/c2 完整判据，同时通过真实 `write_status` 路径生成被监听快照，不修改机器块或替换断言。C-03 初次暴露了 Windows 同尺寸、同 mtime 的快照漏报；修复后以同尺寸更新定向回归。
- **EARLY_ACCEPT**：T03 仅取 rev4 的 C-01/C-02/C-03 与 EP-04 离线证据；真实 `worker status/watch` 入口和通道编排按 §5 留给 T07，不提前声明 CLI 通过。
- **WIRING_NEG**：W-04 在 C-03 主动传入闭集外的 phase，断言 `E_FIELD_OUT_OF_RANGE`、原状态字节不变、无残留文件且 watch 无新输出；不以退出 0 代替拒绝证据。
- **其余 §5 项**：SKIP_EVENT（T06）、CLI_PROOF（T05）、FALSE_CONSUMER 和 DENYLIST_DIFF（T07）均不属于 T03。
