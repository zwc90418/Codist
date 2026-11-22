**STATUS: partial。** 全量 3423 个测试，**5 failures / 0 errors**；25 个模块串行复跑，剩余失败完全一致。`arch check`、`impact_cone check`、`drawing audit` 均退出 `0`。未放宽门禁，未暂存或提交。

- **4 条失败：** `DRW-0022` 尚未登记到实际债表 `reviews/REVIEW-DEBT.json`，该路径不在授权写集。待追加条目已通过原校验；在临时副本补登后，M6 收口退出 `0`，未新增 `prd.resigned`。
- **1 条失败：** `portability check --all` 仍从 Git 索引读到已删除的旧 `.json`，退出 `3`。仅将扫描清单中的该路径替换为 `.r2.json` 后，诊断退出 `0`；真实索引未改。

请督导补登债表并更新索引，再重跑全量。逐项判定、实跑证据和行数对照见 `dispatch/M7B/GREEN1/report.md:1`。