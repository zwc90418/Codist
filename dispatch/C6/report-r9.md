# C6-r9 收据

STATUS: done

## CLI 回归

| 用例 | 结果 |
|---|---|
| 普通包删除 `__cached__` 或 `__builtins__`，存在同名子模块 | 退出 2，`E_ARCH_LAYER_IMPORT_INPUT`，路径为 `pkg.__cached__` 或 `pkg.__builtins__` |
| 删除相同属性，目录中没有同名子模块 | 退出 0，保留 `arch_schema → pkg` |
| 类内 `from .__tools import value` | 跨层退出 2，`E_ARCH_LAYER_IMPORT` 指向 `arch_schema → _C__tools` 和源文件第 2 行。同层退出 0，保留该边。 |
| 嵌套类私有模块及私有成员导入 | 嵌套类按最内层类名解析到 `_Inner__tools`。私有成员导入同时考虑原始 from-list 名和改写后的成员名。 |
| 裸 `import codist` | 命名空间根退出 2，`E_ARCH_LAYER_IMPORT` 指向 `arch_schema → __init__`。普通根退出 0，边集为空。 |

开工时实测普通根的裸导入也产出 `__init__` 边。按 r9 的普通根对照要求，裸导入现在只为命名空间根记录这条边。旧混合导入测试显式创建了普通根，继续使用原有边集断言。

## 验证收据

- Python 3.12.9 下 8 个定向测试模块共 75 项通过。实现 400 行。真仓 `arch check` 退出 0，阻塞 0，stale 0，另有 6 条既有告警。
- 49 条基线边的顺序、源码位置和 `supervisor/M3` 归属逐条核对一致。两份 ARCH 逐字节相同。两份 ARCH、棘轮和允许清单均通过开工前 SHA-256 比对。
- r1–r8 已记录的 CLI 结论通过复验。`run/03-negatives.out` 前 82 行保留原始字节，SHA-256 为 `dc12f91bd6740caefbfd32d9eaf80f60d1836c6a80f7b27aae7a999b77eb6607`。第 83–92 行为 r9 的 10 个新用例。
- 在仓库根以 Python 3.12 运行 `dispatch/C6/verify-r2.py` 可复验证据。`PYTHONPATH` 需包含当前目录和 `src`。
