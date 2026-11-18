STATUS: blocked

DRW-0007 保持 `codist/drawing@5` rev3。REQ-77 的结构重复拒绝与近似重复处置门未接通；REQ-76 的原子节正文漂移和优先回填清单也有缺口。需要督导另派生产修复，见 `blocked.md`。12 个分句的测试和实测对账见 `audit.md`，未执行的迁移项见 `receipt.md`。

| 实跑命令 | 退出码 | 证据 |
|---|---:|---|
| `python -m codist.drawing check --stage list drawings/DRW-0007.md` | 0 | `run/01-check-list.out`；仅旧 rev3 通过，T07/C-02 有 `--help` RUN-DEBT 提示。 |
| `python -m unittest`（7 个指定模块、评估器 2 个定点类） | 0 | `run/02-target-tests.out`；首行是完整命令，45 项通过。 |
| `python -m dispatch.A2-DRW-0007.tools.probe_audit` | 0 | `run/04-audit-probe.out`；0 表示探针执行成功，不表示验收通过，实际拒绝码和意外放行见逐项输出。 |

- `drawing_hash`：`68d02b9c5d2c1f82804ef50ba6d59018073f12a6255b036c2b051f897acae0f6`（`codist.drawing_schema.drawing_hash` 排除 `confirmation` 重算）。
- Markdown：22,262 字节，SHA-256 `8cce38f102d498bb465c24613726893b5d1033de9bcfd3438e473ee35f92cd60`。
- 7 个任务、15 个步骤、7 条接线、1 个入口；步数以当前机器块为准。
- `PYTHONPATH=src`；将已安装的 Python 3.12.9 加入本次进程的 `PATH`，默认商店占位程序不可执行。

未改图纸、历史干跑、生产代码或测试；未执行 rev4 list、干跑、接线反例或新增回归的红绿对照。未签字、注册、启动评审、跑全量套件或写 Git。
