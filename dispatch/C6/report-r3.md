# C6-r3 收据

STATUS: done

r2 的 P1 已修复。包属性与同名子模块并存、包用 `__getattr__` 动态导出、包初始化器解析失败时，门禁均以请求成员路径报告 `E_ARCH_LAYER_IMPORT_INPUT`，不猜目标。仅有静态包属性时判包边，仅有子模块时仍判子模块边。

## 四格实测

| 临时根场景 | 退出码 | 实测结果 |
|---|---:|---|
| 静态包属性，无同名子模块 | 2 | `E_ARCH_LAYER_IMPORT`，`arch_schema → pkg` |
| 静态包属性与同层子模块同名 | 2 | `E_ARCH_LAYER_IMPORT_INPUT`，`pkg.store`，包属性与子模块同名 |
| 包定义 `__getattr__` | 2 | `E_ARCH_LAYER_IMPORT_INPUT`，`pkg.store`，动态导出 |
| 初始化器不绑定该名，仅有子模块 | 2 | `E_ARCH_LAYER_IMPORT`，`arch_schema → pkg.store` |

## 真仓与回归

- `run/03-negatives.out` 保留原 11 行并追加上面 4 格；定向测试另覆盖绑定类型和别名、内层作用域、缺失名称、初始化器语法错误。
- `run/01-inventory.out` 已重生成：49 条边与允许清单按序逐条相等，盘点文件逐字节不变。允许清单与 ARCH 正文未修改；ARCH 正文与 rev20 快照逐字节相同。
- 真仓 `arch check` 退出 0，阻塞 0，`W_ARCH_LAYER_IMPORT_STALE` 为 0，其余原有告警 6 条，见 `run/02-arch-check.out`。
- 同一组 7 个测试模块共 55 项通过，退出 0，见 `run/04-target-tests.out`。未注册、签字、重建、运行全量套件或发起 Codex 复审。

从仓库根设置 `PYTHONPATH` 含当前目录与 `src`，用同一 Python 3.12+ 解释器运行 `dispatch/C6/verify-r2.py` 可复跑并重生成四份证据。
