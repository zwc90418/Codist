# DRW-0047/T03 证据收据

- 本轮：`D-3bfddb943ad94e1cb231d97f7550a89e` / `e2f9bddf90454cd8a014900281011e9d`；施工报告：`dispatch/DRW-0047/T03/report.md`。
- 代码束：`dispatch/DRW-0047/T03/code-bundle.json`（2211B，SHA-256 `d582958fb8d27c6210cc47219ba946bf273b3284ba98928925a88b9c4e2b603f`）；仅更新 `code_facts.dispatch_id`、门禁/`arch_check` 稳定输出路径与 `at`，经 `codist.code_bundle.verify_bundle`（含报告输入绑定）校验通过，无 `E_REVIEW_RECORD_STALE`。
- 门禁索引：`run/workers/e2f9bddf90454cd8a014900281011e9d/gate-results.json`。五份输出是 `dispatch/DRW-0047/T03/run/` 原证的逐字节副本；记录退出码为 `1, 0, 0, 0, 0`。各证据路径及 SHA-256 见施工报告门禁表。
- 宿主桥第 1 轮回执 `dispatch/DRW-0047/T03/review-result-1.json` 为 `completed`（`ok=true`、`exit_code=0`）；已核对任务、派工、运行和轮次，请求 SHA-256 `2e1f6d24ea1f43ae85fcc2689cc7411d75b9fb3ff0a44829fb779b8082d6fe44` 已独立复算一致。
- 正式报告：`reviews/D-3bfddb943ad94e1cb231d97f7550a89e.json`；报告 SHA-256 `22ba5a4ef4a96358561cbf0d4182f72b1f816eeca098733e0ab1ef0cc8869c1e` 已独立复算并与宿主回执一致。
- 正式报告已读取核对：`independence_declared=true`（`read_only=declared`、`role=reviewer`、`custom/gpt-6.2-astra≠worker`），结论 `pass-with-notes`（`arch=accepted`、`biz=accepted`、`break=accepted`，`trace_coverage=verified`），findings 为 `P0=0, P1=0, P2=0, P3=1`（`F-01`，非阻断 P3）。
- 施工方提交待验收证据，验收由督导裁决。本收据只记录证据来源，不是宿主自动收据。
