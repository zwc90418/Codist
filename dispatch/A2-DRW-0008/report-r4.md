STATUS: blocked

DRW-0008 rev5 的 P1 与 P2 修订已完成。注册仍待督导补评审占位。十条验收分句的结论仍是 9 closed / 1 open，唯一未验项为 AC-104.3（G-3，M3）。

## 三处改动

1. T01/C-02 与 T03/C-01 共用督导整模块回归收据，两处 `done_when.fail` 均移除收据缺失条目。逐条核对引用行，其命令末段逐字等于 `python -m unittest tests.test_arch_register`。回归 11 项通过，退出 `0`。见 `run/11-r3-register.out:1`。
2. T05/D-01 的 `shape` 明确上下文注入是 G-3 / M3 目标，本稿未实现，交付物不能单独作为注入验收证据。
3. 干跑记录更新 rev5 的 `drawing_hash` 前缀为 `8351a14b`，保留缺口 9–11 的处置表。见 `dispatch/DRW-0008/dry-run.md:67`。

## List 验证

`python -m codist.drawing check drawings/DRW-0008.md --stage list` 退出 `2`。完整输出见 `run/12-r3-check-list.out:1`。

- `E_PLACEHOLDER_MISSING`（`/`）。DRW-0008 rev5 缺少对应的评审占位或评审记录。

完整 `drawing_hash` 为 `8351a14baa39db2b258d5ff6f6a9b2964cda7f6f344008adbf5e19e8ac1476d4`。
