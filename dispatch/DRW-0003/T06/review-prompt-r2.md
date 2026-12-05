# 独立只读评审（第二轮）：DRW-0003 / T06

第一轮：P1（`prd_revision.py` 470 行的例外未登记）、P2（收据写机器绝对路径）。

已修：
1. `DRW-0003` 升 rev9（seq 81），`ratchet_exceptions` 加 `src/codist/prd_revision.py:470`
   （owner=supervisor、due=DRW-0005）；任务/scope/wiring 未动。
2. `T06/receipt.md` 的 `cwd` / `PYTHONPATH` 改为 `<仓库根>` 占位。

请核对：例外是否覆盖 470；rev8→rev9 是否只改例外/revision/hash；收据是否无机器绝对路径；
有没有新 P0/P1。输出 P0/P1/P2 + `文件:行` + 最后一句 **能收** 或 **不能收**。
