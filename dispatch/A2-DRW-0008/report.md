STATUS: blocked

DRW-0008 保持 `codist/drawing@5` rev4。AC-102/103/104 存在生产门禁缺口，兑现原验收需要超出本轮授权的改动。处置申请见 `blocked.md`，逐条对账见 `audit.md`，迁移项证据见 `receipt.md`。未签字、注册、启动评审、执行全量套件或写 Git。

| 实跑命令 | 退出码 | 输出 |
|---|---:|---|
| `python -m codist.drawing check --stage list drawings/DRW-0008.md` | 0 | `run/01-check-list.out`；仅 rev4 基线 `pass`。 |
| `python -m unittest`（五个指定模块及相关定点类） | 0 | `run/02-target-tests.out`；完整命令见首行，共 93 tests，OK。 |
| `python -m dispatch.A2-DRW-0008.tools.probe_audit` | 0 | `run/04-audit-probe.out`；坏输入被放行，文件列出各子检查实际退出码。 |

实测为未改动的 **rev4**，不是 rev5：

- `drawing_hash`：`aafd1854590c66ea08f06f116887bd4024f040d4a29eacc68de0e88073defcb4`（`codist.drawing_schema.drawing_hash` 排除 confirmation 重算）。
- Markdown：23,533 字节，SHA-256 `8bbb59b3369936f83448723d7dff56ce10e0dfcf75b61854269b686ed8c3fd4b`。
- 5 个任务、8 步、11 条接线、1 个入口（以机器块计数，不沿用 prompt 中的 7 步）。
- 执行环境：`PYTHONPATH=src`，将已安装的 Python 3.12.9 放入本次 shell 的 `PATH`；默认商店 stub 不可执行。

未运行 `@7` list、rev5 dry-run、11 条 wiring 负例或补测试 red/green；没有据此声称任何 rev5 判据已通过。
