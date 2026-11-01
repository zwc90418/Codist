# DRW-0003 第 3 轮评审记录（签后复核，2026-11-01）

> 对象：`drawings/DRW-0003.md` rev1（已注册，seq 72）。
> 通道：codex `gpt-6-astra` / high（只读）。Claude 通道本轮仍未返回（已按失败取消）。
> 结论：**必须 rev2 修**，5 条 P0。rev2 已修并注册（seq 73）。

## 一、5 条 P0 与 rev2 的处置

| # | codex 的 P0 | rev2 的修法 |
|---|---|---|
| C3-1 | `check` 与 `confirm` 的合同仍矛盾（“未收口退 2 → confirm 写事件”） | 一句话定死：判据全绿 `check` 退 0（与事件无关）；有缺口 `check`/`confirm` 都退 2 且不写；`confirm` 只在全绿时写、重复写幂等退 0。T02/D-04、T07/D-01、X-04、C-05 四处同步 |
| C3-2 | W-02 的负例方向反（把“图 scope 含别的里程碑 REQ”当反例） | 负例改成“摘掉一条 REQ 的覆盖”；`must_not` 改成“不得要求单图 scope ⊆ 里程碑 REQ 集（反向归属归 REQ-65）” |
| C3-3 | e2e 改名没同步命令（C-03 仍跑旧模块名） | C-03 与 T07 的证据同步改成 `tests.test_contract_closure_e2e` |
| C3-4 | M2 的收口证据里塞了对自己的负向检查（`check --milestone M2` 永远期望 2） | C-05 改成隔离副本上的固定缺口，由 `tests.test_milestone_close` 内部断言退 2；外层命令退 0 |
| C3-5 | 哈希钉版仍让工作树漂移改变写权（承接图从 active 集合消失，写权退回旧图） | `handover_map` 的 active 集合改成注册表图号（`registered_ids`）；新增收据 `test_registered_target_survives_worktree_drift` |

## 二、rev2 的机器结果

| 检查 | 结果 |
|---|---|
| `{python} -m codist.drawing check drawings/DRW-0003.md --stage list` | 通过（干跑缺口 15–19 全部处置） |
| `{python} -m codist.drawing check drawings/DRW-0003.md --require-checks` | 通过并注册：seq 73，`drawing_hash = 2278903e…`，产物 `drawings/DRW-0003.rev2.json` |
| `{python} -m unittest discover -s tests -t .` | 862 tests OK |

## 三、结论

rev2 之后本图是“可执行、可收口”的合同：两个入口的退出码只有一个口径，L0 只有一个覆盖方向，证据不在自己身上跑，
移交只读注册事实。第 4 轮（rev2 的签后复核）结果见 `dispatch/DRW-0003/review-round4.md`。
