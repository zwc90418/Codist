# C6-r2：修评审 r1 的两条 P1（包导入丢边、递归文件未归层）

`dispatch/C6/review-r1.md`：**P0=0 / P1=2**，49 条基线与源码逐条相等、直接导入判据成立；两条阻塞都在
「**同一项未登记越层依赖，换个写法就退 0**」：

1. **包导入丢目标**：`import codist.pkg.store` / `from .pkg import store` 只取第一段（`pkg`）。
   若 `pkg` 是目录而不是同名 `.py`，这条边直接消失（实测退 0、无 finding）。
2. **递归文件未逐个归层**：扫描器用裸文件名当模块 id（`path.stem`），`__init__.py` 也不在完整性门里；
   于是经 `__init__.py` 重导出（`__init__ → ledger_store`）整门退 0；两个目录里的同名 `same.py`
   还会被合并成一条边，不能分别归层。

## 授权与范围

只改：`src/codist/arch_layers.py`、`tests/test_arch_layer_imports.py`、`dispatch/C6/**`。
**不改** `arch/ARCH-0001.md`（注册稿，逐字节不动）、不改 `arch/layers-allowlist.json` 的 49 条
（除非下面第 3 条要求补一条，且必须在报告里逐条说明）、不改其它 `src/`。
不注册/签字/rebuild/全量套件/codex。

## 修法

1. **模块 id 用相对路径推导**：`src/codist/a/b.py` → `a.b`；`src/codist/a/__init__.py` → `a`。
   顶层 `src/codist/x.py` 仍是 `x`（与 ARCH `modules[].id` 对齐）。
2. **导入解析到真实目标**（无法唯一确定就阻塞，不许猜）：
   - `import codist.a.b` → `a.b`（存在才算，不存在且 `a.b` 不是包 → 忽略，属常规第三方/缺失导入）；
   - `from .pkg import store` → 若 `pkg/store.py` 存在则目标 `pkg.store`；若 `pkg/store/` 是包则
     `pkg.store`；若 `pkg` 本身也有同名 `pkg/store.py` 与 `pkg/store/` 并存 → **歧义**，报
     `E_ARCH_LAYER_IMPORT_INPUT`（路径写该模块，message 说「导入目标有歧义」）；
   - `from . import store` → `store`；若存在 `store.py` 与 `store/` 并存 → 同样歧义阻塞；
   - `from .. import x` / `from ..pkg import x` 按相对层级还原；
   - 解析不出来但形如 `from . import *` → `E_ARCH_LAYER_IMPORT_INPUT`（星号导入无法静态确定目标，
     宁可阻塞）。
3. **未归层就阻塞**：任何**参与导入边**的模块（作为 from 或 to），若它的 id 不在 ARCH `modules[]` 里
   → `E_ARCH_LAYER_IMPORT_INPUT`（message 写「模块未在 ARCH 归层」+ 源码行）。**不参与边**的未归层文件
   （如 `src/codist/__init__.py` 目前没有导入）不报。
   如果这条规则让真仓出现新的阻塞项，先停下来写 `blocked.md` 列清单，不许把新边偷偷写进基线。
4. 同名模块：不同路径的同名模块是不同 id（`a.same` / `b.same`），不得合并；扫描结果里 id 必须唯一，
   冲突直接阻塞（同上码）。

## 测试（走真实 `arch check`，临时根）

- 子包 `pkg/store.py` 从 `domain` 模块被 `from .pkg import store` 引用 → 退 2 且 path 指 `arch_x → pkg.store`；
- `import codist.pkg.store` 同样退 2；
- `pkg/__init__.py` 重导出 `from .. import ledger_store` → 退 2（不再退 0）；
- 同名 `a/same.py` 与 `b/same.py` 各自归层，分别判定、不合并；
- 歧义：`pkg/store.py` 与 `pkg/store/__init__.py` 并存 → `E_ARCH_LAYER_IMPORT_INPUT`；
- 未归层模块参与边 → `E_ARCH_LAYER_IMPORT_INPUT`；不参与边的未归层文件 → 不报；
- 既有五格（合法/未登记/过期/有效例外/消失）仍要全过；49 条基线仍逐条相等、`arch check` 仍 0 阻塞。

## 证据与收据

- `run/01-inventory.out` 重生成（49 条不变，格式不变）；
- `run/02-arch-check.out`（0 阻塞、`W_ARCH_LAYER_IMPORT_STALE` 计数）；
- `run/03-negatives.out`：原五格 + 本轮新增六格；
- `run/04-target-tests.out`：`tests.test_arch_layer_imports` + `tests.test_arch_layers` +
  `tests.test_arch_layers_declared` + `tests.test_arch_register` + `tests.test_arch_v4_gates` +
  `tests.test_arch_progression` + `tests.test_arch_models_declared`，全 OK；
- `report-r2.md`：`STATUS`、退出码、新 `arch check` 计数、49 条是否仍相等、六格实测、以及
  「有没有新阻塞项」的明确结论。
