# C6-r8 收据

STATUS: done

命名空间包按实际提供的属性解析导入。普通包沿用初始化器运行后的属性集合。两个哨兵分别记录动态写入和具名删除。仅由删除引起的不透明判定，可以对包内导入的未删除兄弟子模块局部解除。

## CLI 回归

| 同名子模块 | 命名空间包 | 空初始化器的普通包 |
|---|---|---|
| `__cached__` | 退出 2，`E_ARCH_LAYER_IMPORT`，`arch_schema → pkg.__cached__` | 退出 2，`E_ARCH_LAYER_IMPORT`，`arch_schema → pkg` |
| `__builtins__` | 退出 2，`E_ARCH_LAYER_IMPORT`，`arch_schema → pkg.__builtins__` | 退出 2，`E_ARCH_LAYER_IMPORT`，`arch_schema → pkg` |

修复前，两条命名空间包用例均退出 0。修复后，以上四格与 r1–r7 的历史用例结论均通过核对。

## 验证收据

- Python 3.12.9 下 8 个定向测试模块共 74 项通过。真仓 `arch check` 退出 0，阻塞 0，stale 0，另有 6 条既有告警。实现 399 行，硬上限 400 行。
- ARCH 与 rev20 快照逐字节相同。两份 ARCH、棘轮和允许清单的 SHA-256 均与开工前相符。49 条基线的顺序、源码位置及 `supervisor/M3` 归属逐条核对通过。
- `run/01-inventory.out`、`run/02-arch-check.out`、`run/04-target-tests.out` 已重生成。`run/03-negatives.out` 的前 78 行通过原始字节 SHA-256 比对，新增四格在第 79–82 行。
- 在仓库根将 `PYTHONPATH` 设为包含当前目录和 `src`，用 Python 3.12 运行 `dispatch/C6/verify-r2.py` 可复验。
