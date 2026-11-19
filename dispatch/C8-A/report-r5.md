STATUS: done

## 结构断言

`clock.py` 由 AST 校验，从读钟调用扫描结果中排除。永久例外和哈希封存已删除。清单只剩 8 条 `due: 20` 的存量债，由 C8-C 归还。每条登记必须有 `due`，缺字段时同时报告清单错误和未登记读钟。

| 用例 | 实测结果 |
|---|---|
| `@functools.cache` 修饰 `now_ms` | `E_ARCH_CLOCK_STRUCTURE` |
| 末尾追加同名 `now_ms`，或把三个定义之一改成同名 | `E_ARCH_CLOCK_STRUCTURE` |
| `async def now_ms`，或在函数体加 `if` | `E_ARCH_CLOCK_STRUCTURE` |
| 函数名不符、模块赋值、`exec`、非指定导入、语法错误 | `E_ARCH_CLOCK_STRUCTURE` |
| 原始结构、多行 `return`、函数 docstring | 通过，`scan` 不收录 `clock.py` |
| 在 `prd.confirm` 恢复一次未登记的 `datetime.now()` | 在调用行报 `E_ARCH_CLOCK_READ` |

所有结构错误的 `path` 都是 `src/codist/clock.py`。三个受限文件按 Python `splitlines()` 计数，`clock.py` 19 行，`arch_clock.py` 121 行，`ledger_store.py` 由 493 减到 492 行。

## ARCH 门禁

改前和改后均运行 `$py -m codist.arch check arch/ARCH-0001.md`，退出码均为 2，均有 5 条 error 和 6 条 warning。无新增或消失的 finding。

| Finding | 改前 → 改后 |
|---|---|
| `E_ARCH_PRD_NOT_LATEST` `/prd/rev` | PRD pin rev33 与登记 rev34 不一致，两次相同 |
| `E_ARCH_MODULE_UNMAPPED` `/modules` | `clock.py` 尚无 `existing` 映射，两次相同 |
| `E_ARCH_LAYER_IMPORT_INPUT` `dsh_bridge → clock` | `src/codist/dsh_bridge.py:20`，两次相同 |
| `E_ARCH_LAYER_IMPORT_INPUT` `ledger_store → clock` | `src/codist/ledger_store.py:15` → `src/codist/ledger_store.py:14`，随删除导入移位 |
| `E_ARCH_LAYER_IMPORT_INPUT` `prd → clock` | `src/codist/prd.py:45`，两次相同 |
| 5 条 `W_ARCH_RATCHET_APPROVED`，1 条 `W_ARCH_BUDGET_UNCALIBRATED` | 位置和文案两次相同 |

4 条 `clock` 映射与归层错误由督导在 rev21 补。改前和改后独立运行 `arch_clock.check`，rev20 都是 0 条，rev21 都是 8 条 `E_ARCH_CLOCK_READ`，原因均为 rev20 例外到期。

## 定向验证

仓库根运行，`$py` 为 Python 3.12.9，`PYTHONPATH=.;src`。

```powershell
& $py -m unittest tests.test_arch_clock_shape tests.test_ledger tests.test_prd_confirm tests.test_dsh_bridge -v
& $py -m unittest tests.test_arch_v4_gates tests.test_arch_register tests.test_drawing_codes_have_fix -q
```

- 第一组 71 项，70 通过，1 跳过。Windows 缺少创建目录 symlink 的权限（WinError 1314），实际 junction 和模拟链接用例通过。
- 第二组 38 项全部通过。
- 固定 UTC 时钟覆盖毫秒、秒边界及旧格式的 ASCII 字节。秒内 `999900` ns 经 r4 换算得到 `2023-11-14T22:13:20.001Z`，r5 得到 `2023-11-14T22:13:20.000Z`。秒内 `999999900` ns 经 r4 换算得到 `2023-11-14T22:13:21.000Z`，r5 得到 `2023-11-14T22:13:20.999Z`。`uuid7` 测试确认其 48 位毫秒字段仍取 `clock.now_ms()`。
