# FIX-REVIEW-ENTRY 验证收据

从仓库根目录执行。`py` 报 `No installed Python found!`，改用 Python 3.12.9（`$python = Join-Path $env:LOCALAPPDATA 'Programs/Python/Python312/python.exe'`），设置 `PYTHONPATH=src`、`PYTHONDONTWRITEBYTECODE=1` 和 `PYTHONUTF8=1`。stdout 与 stderr 合并落在 `dispatch/FIX-REVIEW-ENTRY/run/`。

1. `& $python -m unittest tests.test_review_sandbox -v` → `0`；`dispatch/FIX-REVIEW-ENTRY/run/01-review-entry.out:1` 起列出 4 项通过，`:7` 汇总，`:9` 为 `OK`。
2. `& $python scripts/review_sandbox.py --help` → `0`；`dispatch/FIX-REVIEW-ENTRY/run/02-help.out:1` 是调用格式，`:11` 起列出可重复目录选项、模型和干跑选项。
3. `& $python scripts/review_sandbox.py --root dispatch/FIX-REVIEW-ENTRY/run/dry-sandbox --prompt dispatch/FIX-REVIEW-ENTRY/prompt.md --out dispatch/FIX-REVIEW-ENTRY/run/dry-sandbox/out/codex-r1.md --add-dir dispatch/FIX-REVIEW-ENTRY --dry-run` → `0`；`dispatch/FIX-REVIEW-ENTRY/run/03-dry-run.out:1` 是完整 16 项 argv。命令前创建临时空目录 `dry-sandbox`，命令后仍为空，未生成评审文件。
4. `& $python -m codist.doctor --skills` → `0`；`dispatch/FIX-REVIEW-ENTRY/run/04-doctor-skills.out:1` 起列出 skill 清单，`:9` 确认 32 条命令引用均受支持。

对应实现：输入校验 `scripts/review_sandbox.py:20`、argv `scripts/review_sandbox.py:35`、CLI `scripts/review_sandbox.py:46`；离线测试 `tests/test_review_sandbox.py:28`；派工合同 `docs/DISPATCH-TEMPLATE.md:31`。
