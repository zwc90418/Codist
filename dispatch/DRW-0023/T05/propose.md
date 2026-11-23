# DRW-0023 rev4 / T05：`propose(repair)`

**阻塞：AC-190/c3（C-04）要求真实派发输入包证据，但生产接线由后继 T07 交付。**

- T05 的 `done_when` 包含 C-04；其写集只允许新增 `src/codist/ledger_view.py`、`tests/test_ledger_view.py`，以及修改 `src/codist/ledger.py` 接入只读 CLI。
- 同一张图的 T07/D-01 将“内联 L1、按需 L2”交给 `src/codist/worker.py`，并消费 `ledger_view#build_tier`。该文件尚不存在，且 T07 依赖 T05。用测试自行拼装输入包只能证明投影，不能证明普通派发默认内联 L1、自审轮次齐全，以及无活跃事项时 L2 不占 Token。
- 若改由现有派发入口接线，涉及图纸未授权的既有文件 `src/codist/dispatch.py`（`once` / `_execute`）；未改动。

**请求督导修图：** 保持 AC-190/c3 原判据，把生产派发输入包的正反例验收落到 T07，并解除 T05 的 C-04 完工门禁，让 T05 先交付投影与 CLI。若指定既有派发入口先接线，请在 T05 写集明确授权 `src/codist/dispatch.py` 并补上生产接线交付物。请确认修订后再恢复施工。

**已取得的证据：** C-01 `py -m unittest tests.test_ledger_view.LedgerView.test_rebuilds_l1_l2_byte_for_byte` 退出 `1`，关键输出 `ModuleNotFoundError: No module named 'tests.test_ledger_view'`、`FAILED (errors=1)`；测试与实现文件当时均不存在，符合 rev4 明列的红测方式。

C-02～C-04、§5 `CLI_PROOF`（`--help` 与两层真实输出）、L1 字节实测、架构检查和自评审均未执行。不写通过回执；未改生产代码、权威文件或 Git。
