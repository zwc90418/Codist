STATUS: blocked

第二轮：DRW-0008 保持 `codist/drawing@5` rev4。AC-104.4 仍缺源码越层增量门：未自报的越层导入退 0；自报才退 2。按硬规矩停止迁移并 `propose(repair)`，见 `blocked.md`；AC-104.3 独立以 `G-3` 挂账，不标绿。逐分句证据见 `run/03-audit-matrix.out`，迁移项状态见 `receipt.md`。

| 实跑命令 | 退出码 | 输出 |
|---|---:|---|
| `python -m codist.drawing check --stage list drawings/DRW-0008.md` | 0 | `run/01-check-list.out`；仅 rev4 基线 `pass`。 |
| `python -m unittest`（指定七个模块） | 0 | `run/02-target-tests.out`；54 tests，OK，完整命令见首行。 |
| `python -m codist.plan --check` | 0 | `run/04-plan-diff.out`；未产生 rev5 草稿，现有进度与派生一致。 |
| `python -m dispatch.A2-DRW-0008.tools.probe_layer_gate` | 0 | `run/05-layer-gate.out`；三个真实 `arch check` 子命令依次退 0、0、2。 |
| `python -m codist.arch check arch/ARCH-0001.md --json` | 0 | `run/06-arch-rev20.out`；无阻断，预算未校准仅告警。 |
| `python -m unittest -v`（进阶门与 pin 等七个定点类） | 0 | `run/07-entry-tests.out`；46 tests，OK，完整命令见首行。 |

实测为未改动的 **rev4**，不是 rev5：

- `drawing_hash`：`aafd1854590c66ea08f06f116887bd4024f040d4a29eacc68de0e88073defcb4`（`codist.drawing_schema.drawing_hash` 排除 confirmation 重算）。
- Markdown：23,533 字节，SHA-256 `8bbb59b3369936f83448723d7dff56ce10e0dfcf75b61854269b686ed8c3fd4b`。
- 5 个任务、8 步、11 条接线、1 个入口（以机器块计数）。
- 执行环境：`PYTHONPATH=src`，将已安装的 Python 3.12.9 放入本次 shell 的 `PATH`；默认商店 stub 不可执行。

未运行 `@7` list、rev5 dry-run 或 rev5 wiring 负例；未写图纸、追加原 dry-run、签字、注册、启动评审、执行全量套件或写 Git。
