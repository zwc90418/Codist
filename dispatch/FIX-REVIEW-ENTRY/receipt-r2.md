# FIX-REVIEW-ENTRY r2 验证收据

在 Windows 仓库根目录执行。`py --version` 返回 `No installed Python found!`，改用 Python 3.12.9：`$python = Join-Path $env:LOCALAPPDATA 'Programs/Python/Python312/python.exe'`。设置 `PYTHONDONTWRITEBYTECODE=1` 与 `PYTHONUTF8=1`。

1. `& $python -m unittest tests.test_review_sandbox -v` → 退出 0，6 项通过。见 `dispatch/FIX-REVIEW-ENTRY/run/05-review-entry-r2.out:1`。
2. `& $python scripts/review_sandbox.py --root $dryRoot --prompt dispatch/FIX-REVIEW-ENTRY/prompt-r2.md --out $dryOut --dry-run` → 退出 0。`$dryRoot` 是 `run/` 下临时创建的空目录，`$dryOut` 是其下尚不存在的 `out/review.md`。`dispatch/FIX-REVIEW-ENTRY/run/06-dry-run-r2.out:1` 的 argv 首项是解析后的 `codex.cmd` 路径（日志已脱敏为 `<codex.cmd>`）。确认未生成评审文件、根目录仍为空后移除了临时目录。
3. `& $python -c "import subprocess; subprocess.run(['codex','--version'])"` → 退出 1，脱敏 traceback 见 `dispatch/FIX-REVIEW-ENTRY/run/07-bare-codex-r2.out:1`。这是裸命令触发的 `FileNotFoundError: [WinError 2]`，不是修复后脚本的失败。

为遵守仓库不写机器路径，`run/03`、`run/06`、`run/07` 的绝对路径已替换为占位符，替换清单见 `dispatch/FIX-REVIEW-ENTRY/SANITIZED.md`；原始输出未入库。

仅执行上述验证，未运行实际评审。
