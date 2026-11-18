STATUS: done

`arch/REGISTRY.json` 从 2 条重建为 17 条（`ARCH-0001` rev3…rev19），原有 rev3/rev4 未删除、未修改；写后预演与落盘投影完全一致。未提交 Git，未运行全量套件或发起评审。

| 命令 | 退出码 | 证据 |
| --- | --- | --- |
| `python -m codist.arch rebuild --dry-run`（写前） | 0 | `run/01-dry-run-before.out` |
| `python -m codist.arch rebuild --dry-run --json`（写前补充对照） | 0 | `run/01-dry-run-before.out` |
| `python -m codist.arch rebuild` | 0 | `run/02-rebuild.out` |
| `python -m codist.arch rebuild --dry-run`（写后） | 0 | `run/03-dry-run-after.out` |
| `python -m codist.arch rebuild --dry-run --json`（写后完整对照） | 0 | `run/03-dry-run-after.out` |
| `python -m codist.plan --check` | 0 | `run/04-plan-check.out` |
| `python -m codist.ledger verify --full` | 0 | `run/05-ledger-verify.out` |
| `python -m unittest tests.test_arch_registry_complete tests.test_arch_snapshot tests.test_arch_register tests.test_plan_segments -v` | 0 | `run/06-targeted-tests.out`（36 项通过） |

文件清单：

- `arch/REGISTRY.json`
- `tests/test_arch_registry_complete.py`
- `docs/TODO.md`
- `dispatch/C3E/receipt.md`、`dispatch/C3E/report.md`
- `dispatch/C3E/run/01-dry-run-before.out`、`dispatch/C3E/run/02-rebuild.out`、`dispatch/C3E/run/03-dry-run-after.out`
- `dispatch/C3E/run/04-plan-check.out`、`dispatch/C3E/run/05-ledger-verify.out`、`dispatch/C3E/run/06-targeted-tests.out`
