# C6-r4 收据

STATUS: done

仅在包初始化器能证明成员未绑定时才解析为同名子模块。不确定且没有子模块时检查包边，有同名子模块时报 INPUT。保留 `__getattr__` 的动态导出诊断和显式子模块导入行为。

## 临时根实测

| 场景 | 退出码 | code / path |
|---|---:|---|
| `for store in [42]`（有 / 无子模块） | 2 / 2 | `E_ARCH_LAYER_IMPORT_INPUT` / `pkg.store`；`E_ARCH_LAYER_IMPORT` / `arch_schema → pkg` |
| `with … as store` | 2 | `E_ARCH_LAYER_IMPORT_INPUT` / `pkg.store` |
| `match` 捕获 | 2 | `E_ARCH_LAYER_IMPORT_INPUT` / `pkg.store` |
| `:=` | 2 | `E_ARCH_LAYER_IMPORT_INPUT` / `pkg.store` |
| 函数内 `global store` 赋值 | 2 | `E_ARCH_LAYER_IMPORT_INPUT` / `pkg.store` |
| `globals()["store"] = 42` | 2 | `E_ARCH_LAYER_IMPORT_INPUT` / `pkg.store` |
| 外部星号导入 | 2 | `E_ARCH_LAYER_IMPORT_INPUT` / `pkg.store` |
| 纯注解 `store: int` | 2 | `E_ARCH_LAYER_IMPORT` / `arch_schema → pkg.store` |
| 赋值后 `del store`，未再绑定 | 2 | `E_ARCH_LAYER_IMPORT` / `arch_schema → pkg.store` |

## 真仓与回归

- `src/codist/arch_layers.py`：398 行，上限 400。真仓 `arch check` 退出 0，阻塞 0，`W_ARCH_LAYER_IMPORT_STALE` 为 0，其余原有告警 6 条。
- 49 条越层边与允许清单按序逐条相等（owner/due 均为 `supervisor/M3`）；含源码位置的盘点逐行不变。ARCH 正文与 rev20 快照逐字节相同，未修改允许清单或棘轮基线。
- 原 7 个测试模块加 `tests.test_drawing_codes_have_fix` 共 70 项通过，退出 0；文档投影测试通过，四个码均已同步。反例证据保留原 15 行并追加 10 行（第 1 格分有、无子模块两行）。
- 四份实测证据见 `run/`。在仓库根设置 `PYTHONPATH` 含 `.` 和 `src`，用 Python 3.12+ 运行 `dispatch/C6/verify-r2.py` 可复跑。不注册、不签字、不重建、不跑全量套件、不发起 Codex 复审。
