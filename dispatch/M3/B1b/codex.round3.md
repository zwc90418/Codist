P0=0 / P1=2 / P2=0

[P1] [DRW-0012.candidate.md:463](<仓库根>/dispatch/M3/B1b/DRW-0012.candidate.md:463)、[DRW-0012.candidate.md:533](<仓库根>/dispatch/M3/B1b/DRW-0012.candidate.md:533)：W-15 与 W-20 使用完全相同的 `check --stage full ...bad-state...` 命令，却分别要求退出码 3 和 2，单次执行不可能同时满足。→ 为两个 wiring 使用不同专用夹具，或统一退出码并补充明确拒绝码断言。

[P1] [DRW-0012.candidate.md:382](<仓库根>/dispatch/M3/B1b/DRW-0012.candidate.md:382)：W-09 声称验证 `drawing_codes#DRAWING_CODES` 接线，但负例只是 `bad-out-of-scope`，且仅检查退出码 2；它实际验证的是越界拒绝，无法证明拒绝码注册表接通。→ 改用能专门验证码表查找/归属的夹具，并绑定明确拒绝码与 stderr 断言；若无法形成该证据，删除这条 wiring，保留 T01 的码表收据。

存在上述未处置 P1。