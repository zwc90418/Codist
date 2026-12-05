# C6 第八轮评审（验收轮）：命名空间包属性集 + 哨兵拆分

你是独立评审者。只读，**不许改文件、不许跑全量测试套件**。可以读代码、在临时目录构造夹具跑**真实 CLI**，
也可以用 CPython 冷导入核对运行时绑定。

## 对象

- 实现：`src/codist/arch_layers.py`（`_possible_package_bindings` / `_import_targets` / `scan_imports`）。
- 测试：`tests/test_arch_layer_imports.py`；基线：`arch/layers-allowlist.json`（49 条）。
- 本轮来源：`dispatch/C6/prompt-r8.md`、`dispatch/C6/report-r8.md`、`dispatch/C6/run/03-negatives.out` 的 `r8/` 段。
- 历史：r1…r7 的 P1 均已逐轮关闭；r7 只剩命名空间包一条 P1 + 一条复杂度 P2。

## 验收口径

- **P1**：**静态可判**的正常写法被放行或判错目标。
- **边界（不计 P1）**：需要知道运行期导入时序才能判定的情形、刻意构造的副作用（运算符重载、C 扩展、
  `sys.modules` 改写、`exec`/`eval`、子模块反写父包）——归 R3/R15。
- **保守误拒不计 P1**：`del` 后整包 opaque、未执行函数体里的 `Call`、`except ... as`、`import pkg.mod as name`。
- **设计要求**：不为精度重新引入时序建模。若你提出的修复会重新引入"推断导入执行时刻"，请标为边界而非 P1。

## 必须回答

1. r7 的 P1 是否关闭：命名空间包（无 `__init__.py`）+ `pkg/__cached__.py` / `pkg/__builtins__.py`（禁止层），
   以及普通包（空 `__init__.py`）的对照。给退出码与 `path`。
2. 有没有新的静态可判漏/误判（重点：命名空间包与普通包的分界、`__init__`/`__main__`/`_private` 等名字、
   子包、同名文件冲突、显式导入）。
3. r1–r7 的结论有没有被这轮改动回退（尤其 `del` 相关格、`__all__`/纯注解对照、失败关闭）。
4. 不变项：49 条逐条相等；两份 ARCH 逐字节相同；`arch/ratchet.json`、`arch/layers-allowlist.json` 未改；
   `arch_layers.py` ≤400 行；`git diff HEAD -- tests` 为空。
5. 复杂度：`OPAQUE` / `DELETED` 两个哨兵是否把 r7 的 P2 消掉，`_possible_package_bindings` + `_import_targets`
   能否用几句话讲清。

## 结论格式

首行：`**P0：n；P1：n；保守误拒：n；边界：n。{能/不能}作为 AC-104.4 的机器门提交。**`
然后逐项复核表（项 / 结论 / 实测证据 / 残留），最后"最小修复面"（无 P1 就写"无"）。
P1 必须附可复现最小反例与"为什么静态可判"。
