# C6 第九轮评审（收口轮）：预置属性删除、类内私有名、命名空间根

你是独立评审者。只读，**不许改文件、不许跑全量测试套件**。可以读代码、在临时目录构造夹具跑**真实 CLI**，
也可以用 CPython 冷导入核对。

## 对象

- 实现：`src/codist/arch_layers.py`（`_local_target` / `_possible_package_bindings` / `_mangle` / `_import_targets` / `scan_imports`）。
- 测试：`tests/test_arch_layer_imports.py`；基线：`arch/layers-allowlist.json`（49 条）。
- 本轮来源：`dispatch/C6/prompt-r9.md`、`dispatch/C6/report-r9.md`、`dispatch/C6/run/03-negatives.out` 的 `r9/` 段（第 83 行起）。
- r8 的三条 P1 是本轮要关的对象。

## 验收口径（沿用 r7/r8，别收紧）

- **P1**：**静态可判且正常代码里会出现**的写法被放行或判错目标。
- **边界（不计 P1）**：需要知道运行期导入时序才能判定的情形；刻意构造的副作用（运算符重载、C 扩展、
  `sys.modules` 改写、`exec`/`eval`、子模块反写父包）。
- **保守误拒不计 P1**。
- 本轮是收口轮：**不要提出"为精度重新引入时序建模"或"复刻 CPython 导入系统"的修复要求**。

## 必须回答

1. r8 的三条 P1 是否关闭：`del __cached__`/`del __builtins__`（有/无同名子模块）、
   `class C: from .__tools import value`（跨层/同层）、裸 `import codist`（命名空间根/普通根）。给退出码与 `path`。
2. 这轮改动有没有引入新的静态误判：类内 name mangling 的适用范围（`__x` 与 `__x__` 的区别、嵌套类、
   `from .pkg import __x`、`import __x` 的别名）、根包边在真仓形状（根有 `__init__.py`）下是否仍不产生新边。
3. r1–r8 的结论是否回退（尤其 `__all__`/纯注解对照、`del` 相关格、失败关闭、显式导入）。
4. 不变项：49 条逐条相等；两份 ARCH 逐字节相同；`arch/ratchet.json`、`arch/layers-allowlist.json` 未改；
   `arch_layers.py` ≤400 行；`git diff HEAD -- tests` 为空；`03-negatives.out` 的历史前 82 行未被改写。
5. 复杂度：现在这套判据能否用几句话讲清？如认为某处已在"读者要在脑里重建状态机"，按 P2 记并给出**最小的**
   命名/注释级建议（不要提重构方案）。

## 结论格式

首行：`**P0：n；P1：n；保守误拒：n；边界：n。{能/不能}作为 AC-104.4 的机器门提交。**`
然后逐项复核表，最后"最小修复面"（无 P1 就写"无"）。P1 必须附最小反例与"为什么静态可判且常见"。
