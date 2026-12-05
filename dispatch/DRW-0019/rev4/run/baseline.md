# 派工基线（督导写，worker 只读）

- 派工时刻：2026-11-14 08:4x +08:00；轮次：`DRW-0019 rev4`（出图轮，非施工轮）
- 依据：操作员选 B —— 先把 DRW-0019 的 12 个测试态入口改成真实 CLI、探针降级，再进施工
- prompt：`dispatch/DRW-0019/rev4/prompt.md`

## 派工时的事实

- `drawings/DRW-0019.md`：rev3，hash `4216a19c7d3aef2e886d8ccbcc3c7d2cb48fd3abf28cf797dd5e4558f08ea725`，
  账本 seq239；3 任务 / 27 步 / 12 AC / 8 REQ；16 入口（12 个 `-m unittest`）/ 16 负例（12 条探针）/ 0 `covers`
- 账本：239 条事件，`last_hash 716c32c9…`
- 前置轮已完成：`3026929`（T01）、`2e2993c`（M6-CONTRACT 棘轮基线）
- `py -m codist.prd check prd/PRD-0001.md` = exit 0（117 `E_PRD_CONTRACT_DEBT` + 73 `E_AC_UNREACHABLE`，block=0）
- `py -m codist.drawing check drawings/DRW-0016.md --stage list` = pass
- 全量套件基线：`Ran 2604 tests OK`

## 派工时**不存在**的文件

- `dispatch/DRW-0019/rev4/report.md`、`blocked.md`、`propose.md`、`codex-r*.md`、`run/gates.log`：均不存在
- `drawings/DRW-0019.md` 里 `revision` 仍为 3（rev4 由本轮产生）

基线能证明"派工时这些文件不存在/仍是 rev3"，**不能**证明"之后没有短暂写过"。
