P0=0 / P1=0 / P2=0

round1-P0-1: 驳回 — T05 无 `produces` 时 `_check_trace_without_artifact` 直接跳过；其三条显式 `consumes` 已由 T01–T04 的 `produces` 闭合。
round1-P0-2: 驳回 — `confirmation` 按约定留给督导注册；`check --stage list` 不执行 `check_confirmation`，仅 `--stage full` 注册门发出 `E_CONFIRMATION_MISSING`。
round1-P0-3: 驳回 — `Test-Path dispatch/DRW-0011/dry-run.md` 为真；干跑记录已列出缺口 1–8 及对应处置，故不再是 `E_DRY_RUN_MISSING`。

新发现：无

## 环境阻塞项

- AC-10/AC-12 仍因 `codist.flow` 等模块尚未实现触发 `E_AC_UNREACHABLE`；按题定口径不计图纸 P0/P1/P2。
- 本轮尝试实跑指定命令时环境无法启动 `python.exe`；沿用已提供的 round1 后 `--no-strict --json` 输出 `[]` 事实。