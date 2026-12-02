STATUS: done

# DRW-0049 rev19 / T03 第四轮回执

只改 `tests/test_m10_ratchet_config.py:89` 的解析负例：逐例列出期望码，用 `assertRaises` 捕获异常并在 `tests/test_m10_ratchet_config.py:97` 断言 `.code`。保留 `tests/test_m10_ratchet_config.py:106` 的 `assertIs`（深校验回调抛出的异常对象原样上抛）。

## 实测错误码

| 输入 | `ConfigError.code` |
| --- | --- |
| `{"arch": null}` | `E_TYPE_MISMATCH` |
| `{"arch": []}` | `E_TYPE_MISMATCH` |
| `{"other": {}}`（未知顶层键） | `E_FIELD_OUT_OF_RANGE` |

## 命令证据

用临时虚拟环境让 Windows `py` 选用 CPython 3.12.9；设置 `PYTHONPATH=src`、`PYTHONDONTWRITEBYTECODE=1`。以上三例另行调用解析器读取实际异常码。以下五条均实跑：

| 命令 | 退出码 | 结果 |
| --- | --- | --- |
| `py -X utf8 -m unittest tests.test_m10_ratchet_config` | 0 | 14 项通过 |
| `py -X utf8 -m unittest tests.test_m10_ratchet` | 0 | 7 项通过 |
| `py -X utf8 -m unittest tests.test_m10_ratchet_engine tests.test_m10_ratchet_config tests.test_m10_provisional` | 0 | 58 项通过 |
| `py -X utf8 -m unittest tests.test_arch_schema_versions tests.test_ledger_core_closure` | 0 | 24 项通过 |
| `git diff --check` | 0 | 有其他路径的权限和换行告警 |

未改其他用例、图纸、`src/**` 或实仓账本；未运行 `scripts/review.py`，未启用宿主 Goal。
