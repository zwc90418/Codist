# FIX-SIG-MERGE 收据

`py -V` 报 `No installed Python found!`；改用已安装的 Python 3.12.9（`$env:LOCALAPPDATA\Programs\Python\Python312\python.exe`）。下列 `python` 均指此解释器；设置 `PYTHONPATH=src` 和 `PYTHONDONTWRITEBYTECODE=1`。标准输出与标准错误合并保存至 `run/`。

| 命令 | 退出码 | 证据与摘要 |
|---|---:|---|
| `python -m unittest tests.test_drawing_relations -v` | 0 | `run/01-relations.out`：37 条通过，包括两条新回归及可选段、不同子命令用例。 |
| `python -m unittest tests.test_drawing_selfproof -v` | 0 | `run/02-selfproof.out`：24 条通过。 |
| `python -m unittest tests.test_contract_e2e -v` | 1 | `run/03-contract-e2e.out`：14 条，1 处失败。入口判定用例通过；EP-04 的扫描退出 2（期望 0），报 `E_PORT_PATH docs/TODO.md:1070`。 |
| `python -m unittest tests.test_negative_cli -v` | 0 | `run/04-negative-cli.out`：12 条通过，包含旧的后置入口负例。 |
| `python -m codist.portability check --all` | 2 | `run/05-portability.out`：独立复现 EP-04 的同一告警；不经过图纸关系判定。 |

## 修改行号

- `src/codist/drawing_relations.py:79`：保留规范化后所有 token 及顺序，返回 `tuple(tokens)`，空命令仍返回 `()`。
- `tests/test_drawing_relations.py:142`：`test_same_subcommand_different_flags_does_not_match`。
- `tests/test_drawing_relations.py:148`：`test_same_subcommand_same_flags_still_matches`。
- `docs/DRAWING-CODES.md:192`：补充 `E_STEP_USES_LATER_ENTRYPOINT` 的签名比较规则。
