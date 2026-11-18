## 总结

**P0：0；P1：1；P2：0。不能作为 AC-104.4 的机器门提交。** r1 的两组原始反例都已修复；剩余一条 P1：`from .pkg import store` 在包属性与子模块同名时会记错目标，让未登记的越层依赖退 `0`。

**P1 实证：** 令调用方 `arch_schema` 和子模块 `pkg.store` 属于 `domain`，包 `pkg` 属于 `io`，并在 `pkg/__init__.py` 中写 `store = 42`。Python 3.12 实际导入的是包属性 `42`，没有加载子模块。无同名子模块时，门禁正确报 `arch_schema → pkg`、退 `2`；存在 `pkg/store.py` 时，门禁却退 `0`、无 finding。原因是解析器一旦找到同名子模块就直接选它，不再检查包属性。见 `src/codist/arch_layers.py:211`。

## 逐项复核

独立构造的夹具只在内存中提供文件内容和目录枚举，均走真实 `arch check` 入口；另对未覆盖的真仓直接运行了一次 CLI。未写文件、未跑全量套件。入口：`src/codist/arch.py:72`。

| 项 | 结论 | 实测 | 残留 |
|---|---|---|---|
| 相对、绝对子模块导入 | r1 原例关闭 | `from .pkg import store`、`import codist.pkg.store` 均退 `2`，路径均为 `arch_schema → pkg.store`。`dispatch/C6/run/03-negatives.out:6` | 相对写法仍有上述同名属性 P1 |
| `__init__.py` 重导出 | 关闭 | `from .. import ledger_store` 退 `2`，路径为 `pkg → ledger_store`，定位到初始化文件。`dispatch/C6/run/03-negatives.out:8` | 无 |
| 两个 `same.py` | 关闭 | 交换两者层声明，两次都退 `2`；唯一违规源随之从 `a.same` 变为 `b.same`，未合并。`src/codist/arch_layers.py:239` | 无 |
| 文件与包同名 | 正确阻塞 | `pkg/store.py` 与 `pkg/store/__init__.py` 并存，退 `2`，报 `E_ARCH_LAYER_IMPORT_INPUT [pkg.store]`。`dispatch/C6/run/03-negatives.out:10` | 无 |
| 未归层端点与孤立文件 | 判定正确 | 未归层源、目标各报一条输入错误，退 `2`；仅加孤立文件退 `0`。`src/codist/arch_layers.py:335` | 无 |
| 测试、基线、ARCH | 未见放宽 | `git diff HEAD -- tests` 为空；唯一未跟踪测试是 `tests/test_arch_layer_imports.py:1`。重新扫描的 49 条越层边与 allowlist 按序逐条相等，含位置和层的盘点也逐行相等；当前 ARCH 与 rev20 逐字节相同。`dispatch/C6/verify-r2.py:24`、`dispatch/C6/run/01-inventory.out:1` | 真仓退 `0`，阻塞 `0`、stale `0`，另有 6 条无关告警。`dispatch/C6/run/02-arch-check.out:7` |

## 新洞扫描

| 写法 | 独立实测判定 |
|---|---|
| `from . import *` | 明确拒绝，退 `2`，报 `E_ARCH_LAYER_IMPORT_INPUT` 并定位导入行；不是静默跳过。`src/codist/arch_layers.py:209` |
| `from ..pkg.sub import x` | `x` 是子模块时命中 `pkg.sub.x`；`x` 是 `sub.py` 内符号时命中 `pkg.sub`。两个越层夹具均退 `2`。包属性与子模块同名时仍有上述 P1。`src/codist/arch_layers.py:211` |
| `from ... import ledger_store` | 正确解析，退 `2`，路径为 `a.b.probe → ledger_store`。`src/codist/arch_layers.py:202` |
| `import codist` | 未跳过。根包成为目标 `__init__`，未归层时退 `2`，路径为 `arch_schema → __init__`。`src/codist/arch_layers.py:173` |
| `if TYPE_CHECKING:` | 分支内越层导入退 `2`，命中 `arch_schema → pkg.store`。`src/codist/arch_layers.py:260` |
| `try/except ImportError` | `try` 与 `except` 内各放一条越层导入，两条均报告，退 `2`。`src/codist/arch_layers.py:260` |

## 最小修复面

修 `src/codist/arch_layers.py:211` 的目标选择：对 `from 包 import 名称`，不能仅凭同名子模块存在就排除包自身；能确定是包属性时判包边，无法唯一判定时用 `E_ARCH_LAYER_IMPORT_INPUT` 阻塞。在 `tests/test_arch_layer_imports.py:64` 增加上述“包越层、同名子模块同层”回归，要求不再退 `0`，同时保留普通子模块导入的精确路径断言。**无需修改 rev20 或扩充 49 条基线。**