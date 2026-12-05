# C6-r9（最后一轮修复）：删除的预置属性、类内私有名改写、命名空间根包

`dispatch/C6/review-r8.md`：P0=0，P1=3。r7 的两条已关。三条都属于「静态可判但实现没覆盖」，各修一处，**之后停止加机制**。

## 授权与范围

只改：`src/codist/arch_layers.py`、`tests/test_arch_layer_imports.py`、`dispatch/C6/**`。
不改 ARCH、`arch/ratchet.json`、`arch/layers-allowlist.json`。不注册/签字/rebuild/全量套件/codex。行数 ≤400（现在 399）。

## 修一：`del __cached__` 这类"删除预置属性"

反例：普通包 `pkg/__init__.py` 只写 `del __cached__`，有 `pkg/__cached__.py`（禁止层），
`arch_schema`（domain）`from .pkg import __cached__`。CPython 冷导入得到**子模块**；门禁在"包自带属性"那里提前返回，
记成 `arch_schema → pkg`、退 0。

改法：`_possible_package_bindings` 里，模块级 `del <name>` 只要 `<name>` 在 `_SELF_ATTRIBUTES` 或已绑过，
都记进 `DELETED`；`_import_targets` 的自带属性短路加一个条件——**该名字不在 `DELETED` 里**才短路。
之后现有的 `delete_opaque` 逻辑自然把「有同名子模块」判成 `E_ARCH_LAYER_IMPORT_INPUT`（可接受），没有子模块则包边。
`__builtins__` 同格（同一处修复，别再单独打补丁）。

## 修二：类体内的私有导入名改写（编译期 name mangling）

反例：`arch_schema.py` 里 `class C:` + 缩进 `from .__tools import value`，同目录 `_C__tools.py`（禁止层）。
CPython 反汇编是 `IMPORT_NAME _C__tools`；门禁现在收集导入时丢了类上下文，整条边消失、退 0。

改法：收集导入时保留**所属类名栈**（`class` 体内、嵌套类也一样），对以 `__` 开头且不以 `__` 结尾的模块名/别名
做编译期改写：`__x` → `_<最内层类名去前导下划线>x`。只改导入解析用的名字，不改扫描出来的源码位置。

回归：上面这一格报 `E_ARCH_LAYER_IMPORT / arch_schema → _C__tools`；再加一格"同层"对照退 0。

## 修三：显式导入命名空间根包

反例：夹具里没有 `src/codist/__init__.py`（根是命名空间包），`arch_schema.py` 只写 `import codist`，
根包 ID `__init__` 归 cli、`arch_schema` 归 domain。门禁退 0、边集为空；换成 `from codist import __path__` 却能报边。

改法：`_local_target` 对 `PACKAGE_NAME` 的排除只适用于**有 `__init__.py` 的根**；根没有初始化器时允许返回
`PACKAGE_NAME`（随后按 `_module_id` 落到 `__init__`）。**真仓的根有 `__init__.py`，行为不变，49 条基线不受影响。**

回归：命名空间根 + `import codist` ⇒ `E_ARCH_LAYER_IMPORT / arch_schema → __init__`；
真仓形状（根有 `__init__.py`）+ 同写法 ⇒ 维持现状（无新边）。

## 不变

r1–r8 全部用例结论不变；49 条基线逐条不变；`arch check` 0 阻塞、stale 0；两份 ARCH 逐字节相同；
`run/03-negatives.out` 追加新格、历史行逐字节保留（当前历史前缀 82 行）；`report-r9.md`。
