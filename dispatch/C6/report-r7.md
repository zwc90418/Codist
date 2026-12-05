# C6-r7 收据

STATUS: done

已删除导入时序与源码位置追踪。模块级 `del` 删除已绑定的名称时将包标为 opaque。包属性与同名子模块无法区分时返回 `E_ARCH_LAYER_IMPORT_INPUT`，没有子模块候选时保留包边。为使反例中的 `bridge` 和 `reader` 导入能被扫描，若 opaque 仅由具名删除引起，包内导入未被删除的成员且存在子模块候选时，仍按已有绑定规则解析。标准模块属性由 `types.ModuleType` 和导入器填充的属性确定。

## 评审项与实测

| r6 评审项 | `arch check` 结果 |
|---|---|
| 间接读取，无同名子模块 | 退出 2，`E_ARCH_LAYER_IMPORT` · `pkg.reader → pkg` |
| 函数内延迟读取，有同名子模块 | 退出 2，`E_ARCH_LAYER_IMPORT_INPUT` · `pkg.store`，直接与间接两格 |
| `__main__.py` 跨层子模块 | 退出 2，`E_ARCH_LAYER_IMPORT` · `arch_schema → pkg.__main__` |

`__annotations__`、`__class__`、`__name__` 的六格仍报包边。`__all__`、纯注解和干净自绑定三格均退出 0，扫描到 `arch_schema → pkg.store`。带子模块的同一行先读后删格也按 opaque 返回 INPUT。运行时反写等边界沿用 r6 评审记录。

## 真仓与收据

- Python 3.12.9 下 8 个指定测试模块共 73 项通过。真仓 `arch check` 退出 0，阻塞 0、stale 0，另有原有告警 6 条。
- 49 条基线的顺序、源码位置与 `supervisor/M3` 归属逐条相符。两份 ARCH 逐字节相同。两份 ARCH、棘轮与允许清单的 SHA-256 均通过开工前后比对。
- `arch_layers.py` 从 400 行降至 394 行，低于硬上限，仍高于 380 行目标。
- 已重生成 `run/01-inventory.out`、`run/02-arch-check.out`、`run/04-target-tests.out`。`run/03-negatives.out` 原 63 行逐字节保留，追加 15 格。仓库根配置 `PYTHONPATH` 含 `.` 和 `src` 后，可用 Python 3.12 运行 `dispatch/C6/verify-r2.py` 复验。
