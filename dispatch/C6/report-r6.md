# C6-r6 收据

STATUS: done

直接导入发生在绑定与 `del` 之间时，保留该导入点可见的包属性；无中间导入时仍按删除后的绑定判断。双下划线首尾的成员名统一走包边；裸装饰器也使初始化器 opaque。r5 归档的边界与保守误拒不在本轮范围内。

## 临时根实测

各格均走生产 `arch check`；`run/03-negatives.out` 原 47 行逐字节保留，追加 16 格。

| 场景 | 退出码 | code / path |
|---|---:|---|
| `read-before-del-no-child`、`read-before-del-with-child`、`read-before-del-same-line` | 各 2 | `E_ARCH_LAYER_IMPORT` / `pkg.reader → pkg` |
| `read-before-binding-same-line`、`read-after-del` | 各 0 | 无诊断；扫描边为 `pkg.reader → pkg.store` |
| `__annotations__`、`__class__`、`__name__` 各有、无同名子模块 | 六格各 2 | `E_ARCH_LAYER_IMPORT` / `arch_schema → pkg` |
| `rebound-after-del` | 2 | `E_ARCH_LAYER_IMPORT_INPUT` / `pkg.store`（同名歧义） |
| `decorator-write`、`decorator-function`、`decorator-async`、`decorator-class` | 各 2 | `E_ARCH_LAYER_IMPORT_INPUT` / `pkg.store`（opaque） |

## 真仓与回归

- `src/codist/arch_layers.py` 恰好 400 行，未超过上限。
- 49 条越层边与允许清单按序逐条相等，均为 `supervisor/M3`；含源码位置的盘点逐行不变。`arch/ARCH-0001.md` 与 `arch/ARCH-0001.rev20.md` 逐字节相同；两份 ARCH、允许清单、棘轮文件的哈希均未变。
- 真仓 `arch check` 退出 0，阻塞 0，`W_ARCH_LAYER_IMPORT_STALE` 0，其余原有告警 6 条。
- 指定 7 个测试模块加 `tests.test_drawing_codes_have_fix` 共 72 项全过，退出 0。在仓库根用 Python 3.12.9 运行 `dispatch/C6/verify-r2.py` 可复跑四份证据（`PYTHONPATH` 含 `.` 和 `src`）。未注册、签字、重建、跑全量套件或发起 Codex 复审。
