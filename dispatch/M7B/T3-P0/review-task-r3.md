# M7B T3-P0 只读复审（r3）

只读 `F:\codist`；不改文件、不写 Git、不跑全量套件。

r2 的唯一 P0 是：`impact.py --revert-of` 仍能跳过新 `@1` 禁令。督导已把 `arch_impact.write_record` 的 `@1` 检查从“revert_of 例外”改为普通新对一律检查：只要当前对存在修改/删除 REQ/AC，任何 `@1` 写入都拒绝。

请复核：
- P0 是否关闭：普通 `impact record --write`、带 `--revert-of` 的旧 CLI、四点位，均不能给适用新对写/冒充 `@1`；历史 `@1` 仍可读。
- `tests.test_impact_cone` 7/7 是否仍成立（已有收据）。
- 剩余 r2 P1（ledger_seq 可选、旧图 scope 退化、二阶定点、record --write 里程碑/自检）和 P2 是否仍存在；按 r1 原编号列。
- 输出 `P0=0 P1=n P2=n`；有 P0/P1 给 `file:line` 最小修法。
