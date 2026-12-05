# DRW-0047/T04 证据收据

- 本轮：`D-f47dd503bd0646e2a0bc612831f5eb1c` / `0b765a66ab314ddcb03223f3a98d989f`；施工报告：`dispatch/DRW-0047/T04/report.md`。
- 源码改动：`src/codist/supervisor.py`（400/400 行，净增 0，SHA-256 `dd130c3203c489d0be6cfc9364c0069a3100339dc56494035f642b993a273865`）、`tests/test_supervisor_wake.py`（SHA-256 `190b7752da233da4c97923d1e3aff60008cccfeb3379c848b0792279b1037cc0`）；任务补丁：`dispatch/DRW-0047/T04/task.diff`（20614 B，SHA-256 `8a9ec00d360fe972cdf575459058b35af421b1fc08429158849f9edb8eb796e3`）。
- 代码束：`dispatch/DRW-0047/T04/code-bundle.json`（2494 B，SHA-256 `858d3d3eea7eb16175deab223ae21dd87d089d7a2724e1658641e6302d0e1758`）；门禁与 `arch_check.output` 均使用任务目录稳定路径 `dispatch/DRW-0047/T04/run/C-13..C-15.out`，已通过 `codist.code_bundle.verify_bundle`（含正式报告 `input` 绑定复核），无 `E_REVIEW_RECORD_STALE`。
- 门禁索引：`run/workers/0b765a66ab314ddcb03223f3a98d989f/gate-results.json`。三份输出为 `dispatch/DRW-0047/T04/run/C-13.out`、`C-14.out`、`C-15.out` 的逐字节副本；记录退出码为 `1, 0, 0`；`C-13` 红证严格早于实现文件修改时间，已通过 `worker_receipt.gate_receipts` 与 `worker_receipt._verify_red_evidence` 校验。
- 宿主桥第 1 轮回执 `dispatch/DRW-0047/T04/review-result-1.json` 为 `completed`（`ok=true`、`exit_code=0`）；已核对任务（`DRW-0047/T04`）、派工（`D-f47dd503bd0646e2a0bc612831f5eb1c`）、运行（`0b765a66ab314ddcb03223f3a98d989f`）和轮次（`1`），请求 SHA-256 `7517318479a4f6f22706e6ed476a32a5844cc8072f77c40fe2be2bd1772a3021` 已独立复算一致。
- 正式报告：`reviews/D-f47dd503bd0646e2a0bc612831f5eb1c.json`（17005 B）；报告 SHA-256 `b0fd278c7600afacff214b56c381fc4fa72a42dcda2f3fac8e49f0bf84d6e65d` 已独立复算并与宿主回执一致。
- 正式报告已读取核对：`independence_declared=true`（`read_only=declared`、`role=reviewer`、`custom/gpt-6.2-astra≠worker`），结论 `pass-with-notes`（`arch=accepted`、`biz=accepted`、`break=accepted`，`trace_coverage=verified`），findings 为 `P0=0, P1=0, P2=0, P3=1`（`F-01`，非阻断 P3）。
- 施工方提交待验收证据，验收由督导裁决。本收据仅记录证据来源，不替代宿主自动收据。
