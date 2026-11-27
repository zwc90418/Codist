# 独立复审：DRW-0021/T04 干跑只读执行

只读复审。不跑测试套件、不写 Git、不改文件。按 P0/P1/P2 列问题；无阻塞写 `REVIEW: pass`。

## 对象

- 图纸：`drawings/DRW-0021.md` §5「干跑（T04）」、§6、§7
- 需求：REQ-144、AC-169（c1–c5）
- 实现：`src/codist/dry_run.py`、`src/codist/dispatch.py`（`Runner.readonly`、`once(dry_run=True)`）
- 测试：`tests/test_worker_contract.py` 的 `DryRun`；`dispatch/DRW-0021/T04/receipt.md`、`run/`

## 重点

1. **只读 runner**：`Runner.readonly` 是否默认 False；干跑带写权是否拒；非干跑是否仍走 T02/T03 严格门。
2. **豁免边界**：干跑是否跳过激活与 current；是否没有补激活事件；是否不进提交门/不要求 report，`review=not_applicable`。
3. **记录**：`dispatch/<图>/dry-run.md` 是否绑定图纸内容哈希与 at；晚于 `drawing.validated` 是否拒；未注册图纸是否允许完整成功路径。
4. **不写仓库**：前后快照是否覆盖 `src/`、`tests/`、`prd/`、`arch/`、`drawings/`；runner 写仓库是否 `E_DRY_RUN_WROTE_REPO` 且不形成回报。
5. **三轴**：`code/drawing/drawing`（已出图未开工）是否正确；是否误用可写 runner。
6. **缺口处置**：c5 的缺口是否真实来自夹具检查，而不是写死/空数组。

## 输出

P0/P1/P2 + 行号 + 判据；最后一行 `REVIEW: pass` 或 `REVIEW: block`。
