# C4-r11 定向验收

STATUS: done

- 真仓 `arch check arch/ARCH-0001.md` 退出 `0`，0 阻塞、20 条既有告警；`--placeholder` 退出 `2`，唯一阻塞 `E_PLACEHOLDER_MISSING`。两种命令各跑两次，同命令输出字节一致。见 `run/03-arch-check-after.out:36`。
- 既有门禁探针重跑成功；49 个临时根负例检查／注册入口同码、同告警、零事件、零快照。32 个定向模块、321 项测试全部 `OK`，退出 `0`。见 `run/02-gate-probes.out:87`、`run/04-target-tests.out:2`。
- 时钟闭包仍为 71 个模块，11 次命中与 11 条登记按 `(path, line)` 的计数完全一致。原 `run/05-clock-scan.out` 的 44 行逐字节保留；旧顶层缺件探针本轮也退出 `2`，现在定位到导入行 `src/codist/clock_bridge.py:1`，实测见 `run/02-gate-probes.out:85`。
- 候选 `arch_hash`：`52c2ad29ab4b266c33c8744d15c0d5a08657b8c298b4e6c5b741df3871584b57`；105746 字节；SHA-256：`c876cae7802f7c3a534740deac390718c5f0b5d3c27b621e50d71e43a5a08a65`。
- 允许清单 2084 字节；SHA-256：`112af6e5c4bb95c03419d8e8125062d85eab2a6fcb5e69d8675e82af2e1e3fd3`。候选和允许清单前后字节逐一比对均相同。

## 三格实测

均走真实 `arch check` 入口，使用临时根；阻塞项各只报一条 `E_ARCH_CLOCK_READ`。见 `run/05-clock-scan.out:46`。

| 场景 | 退出码 | 定位 |
|---|---:|---|
| `from . import leaf`；`leaf.py` 第 2 行调用 `date.today()` | 2 | `src/codist/probe_pkg/leaf.py:2` |
| 同上，删除 `leaf.py` | 2 | `src/codist/probe_pkg/__init__.py:1`，静态导入无法解析 |
| `from .leaf import check`；普通 `leaf.py` 存在，再删除 | 0 → 2 | 无 finding → `src/codist/probe_pkg/leaf.py` |

## 误报审计

真实仓库没有 `from . import <symbol>` 导入包 `__init__.py` 中定义的符号。AST 扫描了 `src/codist` 内全部 100 个 Python 文件，72 条此类语句中的 121 个命名导入均解析到实际模块或包；根 `__init__.py` 只定义 `__version__`，没有这类导入。未加符号豁免；没有对应模块的命名导入会报错。见 `run/05-clock-scan.out:45`。

复跑：仓库根设置 `PYTHONPATH=src;.`，用 Python 3.12+ 执行 `-B -X utf8 dispatch/C4/run/probe_r11.py`。未在真仓注册、签字或重建，未运行全量套件或调用 Codex 评审。
