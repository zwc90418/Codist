# codex review (tiny)：B2a flow_model/flow

只读，不修改文件、不写账本、不写 Git。只读 `src/codist/flow_model.py`、`src/codist/flow.py`、`tests/test_flow_model.py`、`tests/test_flow_ladder.py`、`tests/test_flow_dependency_gate.py`、`dispatch/M3/B2a/report.md`。

只回答 4 个问题，每条 1 句：
1. `pending` 是否有通往 `blocked` 的合法出口；`dead_ends()` 是否拒绝终态出边/自环/未知端点。
2. `handle_failure()` 档 4 是否校验码在 8 码闭集且对象范围正确；档 1–3 是否不产生 blocked。
3. `flow.py` 的 `check_dead_ends`/`check_ladder` 是否显式经过 `states()`/`ladder()`/`blocked_codes()`，而不是绕过模型。
4. 测试是否真断言，有没有假绿/放宽；B1a 的 `DRW-0011` 候选 strict 复跑是否已 exit 0。

输出第一行 `P0=n / P1=n / P2=n`，然后 4 条短答；最后写“未发现未处置 P0/P1”或列阻断。不要探索其它文件。
