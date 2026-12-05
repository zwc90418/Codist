# C6 第七轮评审：删时序建模 + `__main__` 修正

你是独立评审者。只读，**不许改文件、不许跑全量测试套件**；可以读代码、在临时目录构造夹具跑**真实 CLI**，
也可以用 CPython 冷导入核对运行时绑定。

## 对象

- 实现：`src/codist/arch_layers.py`（`_possible_package_bindings` / `_import_targets` / `scan_imports` / `check_imports`）。
- 测试：`tests/test_arch_layer_imports.py`；基线：`arch/layers-allowlist.json`（49 条）。
- 本轮来源：`dispatch/C6/prompt-r7.md`、`dispatch/C6/report-r7.md`、`dispatch/C6/run/03-negatives.out` 的 `r7/` 段。
- 历史：r1 P1×2、r2 P1×1、r3 P1×1+P2×2、r4 P1×3+P2×1、r5 P1×2+边界×5、r6 P1×3+保守误拒×3。逐条判定是否关闭。

## 本轮的设计决定（据此评审，不要再用前几轮的口径）

上一版试图推断"导入语句执行时包属性还在不在"，因此需要模拟导入时序（间接导入、函数延迟执行），这是**主动放弃的方向**。
现在：**模块级 `del` 删除已绑定名字 ⇒ 该包的命名空间判 opaque**；名字在 `_SELF_ATTRIBUTES`（解释器给模块对象的属性）⇒ 包边；
其余按绑定证据解析；opaque 且同名子模块存在 ⇒ `E_ARCH_LAYER_IMPORT_INPUT`。

因此验收口径：

- **P1**：**静态可判**的正常写法被放行或判错目标（例如普通赋值、导入、循环、条件、重导出、`__all__`、dunder 名、子包）。
- **边界（不计 P1）**：任何需要知道"哪条导入在运行期什么时候执行"才能判定的情形
  （间接导入链的时序、函数内延迟导入之后的属性变化、多线程/循环导入产生的时机差异），
  以及刻意构造的副作用（运算符重载、C 扩展、`sys.modules` 改写、`exec`/`eval`、子模块反写父包）。
  这些归 R3/R15 人工与运行时验证，报告里列一句即可。
- **保守误拒不计 P1**：`del` 后整包 opaque、未执行函数体里的 `Call`、`except ... as`、`import pkg.mod as name` 等。
  本仓要的是简洁可维护的门，**不接受**为了精度而重新引入时序建模的要求。

## 必须回答

1. r6 的三条 P1 是否关闭：`bridge → reader` 间接读取、函数内延迟导入、`pkg/__main__.py` 被当成父包。给真实退出码与 `path`。
2. 静态可判的正常写法里还有没有漏或判错（按上面口径）：`if/try/for/while` 赋值、`with as`、`match`、
   星号解包、`except as`、`global`、`from .x import y` 重导出、`__all__`、条件导入、子包与同名文件并存、
   `__main__` 之外的其他真实子模块名（如 `__init__`、`_private`）。
3. 显式子模块导入、失败关闭（读不到/语法错/不可编译/路径冲突/未归层端点）是否仍成立。
4. 不变项：49 条逐条相等（含顺序）；两份 ARCH 逐字节相同；`arch/ratchet.json`、`arch/layers-allowlist.json` 未被改；
   `arch_layers.py` ≤400 行；`git diff HEAD -- tests` 为空；`03-negatives.out` 历史行是否被改写。
5. 复杂度：这套判据现在是否还能用几句话讲清（`_possible_package_bindings` + `_import_targets` 的分支）？
   如果你认为某处已经绕到"读的人会在脑子里重建状态机"，直接说，并按 P2 记。

## 结论格式

首行：`**P0：n；P1：n；保守误拒：n；边界：n。{能/不能}作为 AC-104.4 的机器门提交。**`
然后逐项复核表，再列"保守误拒与边界"，最后"最小修复面"（无 P1 就写"无"）。
P1 必须附可复现最小反例（文件内容 + 期望 vs 实得退出码），且必须说明它为什么是**静态可判**的。
