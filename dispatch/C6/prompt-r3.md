# C6-r3：一条 P1（包属性遮蔽同名子模块）——按 fail-closed 收口

`dispatch/C6/review-r2.md` 只剩 1 条 P1：

> `from .pkg import store`：`pkg/__init__.py` 里写了 `store = 42`（或 `def store` / `class store`），
> 同时 `pkg/store.py` 也存在。Python 实际绑定的是**包属性**（不加载子模块）；门禁却选 `pkg.store`，
> 于是「`pkg`(io) ← `arch_schema`(domain)」这条未登记越层边退 0。

## 授权与范围

只改：`src/codist/arch_layers.py`、`tests/test_arch_layer_imports.py`、`dispatch/C6/**`。
不改 ARCH 正文、不改 49 条基线、不改其它 `src/`。不注册/签字/rebuild/全量套件/codex。

## 修法（按 fail-closed，别再猜）

对 `from <pkg> import <name>`（含相对形式）解析目标时：

1. 解析 `<pkg>/__init__.py` 的模块级绑定：`Assign` / `AnnAssign` / `def` / `class` / `import` /
   `from ... import`（含 `as`）里出现的名字集合 `bound`。
2. 若 `<pkg>/__init__.py` 里出现 `__getattr__` 定义 → **无法静态判定**，按第 4 条阻塞。
3. 目标判定：
   - `name ∈ bound` 且 `<pkg>/<name>.py` 不存在 → 目标 `<pkg>`；
   - `name ∈ bound` 且子模块存在 → **歧义**，走第 4 条；
   - `name ∉ bound` 且子模块存在 → 目标 `<pkg>.<name>`（现状，保留精确路径断言）；
   - 两者都不存在 → 忽略（普通缺失导入）。
4. 歧义 / `__getattr__` / 解析失败 → `E_ARCH_LAYER_IMPORT_INPUT`，path 写 `<pkg>.<name>`，
   message 写「包属性与子模块同名，无法静态判定」或「包用 __getattr__ 动态导出」。

补测试（走真实 `arch check`，临时根）：
- `pkg`(io) + `pkg/__init__.py` 里 `store = 42` + 无子模块 + `arch_schema`(domain) `from .pkg import store`
  → 退 2，path `arch_schema → pkg`；
- 同上但有 `pkg/store.py`（domain）→ 退 2，报 `E_ARCH_LAYER_IMPORT_INPUT`（歧义）；
- `pkg/__init__.py` 里 `__getattr__` + `from .pkg import store` → 退 2（`E_ARCH_LAYER_IMPORT_INPUT`）；
- 纯子模块（`__init__` 不绑定该名）→ 仍报 `arch_schema → pkg.store` 的越层边（精确路径不变）；
- 既有全部格（含 49 条基线、`arch check` 0 阻塞、`W_ARCH_LAYER_IMPORT_STALE`=0）不变。

## 证据与收据

- `run/03-negatives.out` 追加这 4 格（保留原有各行）；
- `run/01-inventory.out` 与 `run/02-arch-check.out` 重生成，49 条逐条相等、0 阻塞；
- `run/04-target-tests.out`：同一组 7 个模块全 OK；
- `report-r3.md`：`STATUS`、退出码、4 格实测、49 条是否仍相等、`arch check` 计数。
