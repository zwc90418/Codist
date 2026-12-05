## 总结
**P0=0 / P1=2 / P2=0；不能签字注册。** 根包初始化漏扫已关，同行第二次调用也已能拦截。但还有两个可独立复现的 P1：**多余登记能预先放行未来调用**，以及**函数内的局部别名能让模块级时钟调用漏报**。两者都用真实候选、内存替换和 `arch check` 入口验证，未写文件。入口：`src/codist/arch.py:72`。

## 两条 P1 复核
| 项 | 关掉了？ | 独立实测 | 残留 |
|---|---|---|---|
| 包初始化进闭包 | **已关** | 根包第 2 行加入 `date.today()`，未登记时退 `2`，唯一错误是 `E_ARCH_CLOCK_READ@src/codist/__init__.py:2`；登记后退 `0`。另以跨 namespace 的嵌套包验证：现存的外层、内层 `__init__.py` 及初始化文件导入的 helper 均被扫描；不存在的中间初始化文件不报错。 | 对静态导入路径未发现残留。`src/codist/arch_clock.py:76`、`tests/test_arch_clock_closure.py:55` |
| 同行多次调用 | **原漏报已关；重复登记约束未关（P1）** | `drawing_task.py:61` 两次调用、一条登记退 `2`，消息为「同一行第 2 次调用，未登记」；补第二条同位置登记退 `0`。与 `dispatch/C4/run/05-clock-scan.out:24` 一致。 | **一次调用、两条登记也退 `0`**；零次调用的行登记两条仍退 `0`。以后在该行加入调用，无须再改清单即可通过。实现只遍历实际命中，不检查未消费条目。`src/codist/arch_clock.py:129`、`src/codist/arch_clock.py:132` |

## 回归检查
- **四份收据自洽。** 49 个不同的旧负例均记录检查、注册结果一致，且事件和快照均为零；推进门三拒两放。定向测试收据为 25 个模块、231 项、`OK`。本轮核对收据，未重跑套件或执行注册。`dispatch/C4/run/02-gate-probes.out:54`、`dispatch/C4/run/02-gate-probes.out:74`、`dispatch/C4/run/04-target-tests.out:4`
- **当前候选结果一致。** 独立重跑普通检查退 `0`，0 阻断、20 告警；加 `--placeholder` 退 `2`，唯一阻断为 `E_PLACEHOLDER_MISSING`。实扫闭包与收据的 71 个模块逐项一致；11 次命中在 rev20 全部放行，按 rev21 检查全部过期。`dispatch/C4/run/03-arch-check-after.out:36`、`dispatch/C4/run/03-arch-check-after.out:74`、`dispatch/C4/run/05-clock-scan.out:14`
- **ARCH 候选未变。** 独立重算为 **105746 字节**，文件 SHA-256 为 `c876cae7802f7c3a534740deac390718c5f0b5d3c27b621e50d71e43a5a08a65`，机器块 `arch_hash` 为 `52c2ad29ab4b266c33c8744d15c0d5a08657b8c298b4e6c5b741df3871584b57`，均与 r3 及本轮收据一致。`dispatch/C4/review-r3.md:5`、`dispatch/C4/run/03-arch-check-after.out:75`

## 第三个漏洞扫描
**发现 P1：局部导入会覆盖其他作用域的时钟别名。** 根包第 2 行的未登记 `date.today()` 本来退 `2`；保留该行不动，只在一个**未调用的函数**里加入 `from datetime import timedelta as date`，同一检查就退 `0`。Python 的局部导入不会改变模块级 `date`，但扫描器把整棵 AST 的导入合并到一张别名表，再用它解释所有调用。这是静态闭包合同内的漏报。`src/codist/arch_clock.py:24`、`src/codist/arch_clock.py:35`

**动态导入另有边界，不计入上述 P1。** 内存对照中，同一闭包外模块含未登记时钟：根包静态导入它时退 `2`，改为字面量 `import_module("codist.arch_cli")` 时退 `0`。当前闭包包含 `codist/__main__.py`，但其动态转发不等于目标模块也入闭包。现行合同明确限定 `import` / `from ... import` 的静态闭包，因此不能把这道门当成对全部运行路径的证明。`src/codist/arch_clock.py:53`、`src/codist/__main__.py:44`、`dispatch/C4/prompt-r4.md:57`

## 最小修复面
1. **清单双向计数。** 每个 `(path, line)` 的登记数必须等于实际命中数；未消费的登记报到对应清单索引。保留“双调用、双登记”正例，补“单调用、双登记”和“零调用、有登记”负例。`src/codist/arch_clock.py:119`、`tests/test_arch_clock_closure.py:73`
2. **按调用所在作用域解析别名。** 不让函数局部导入污染模块或兄弟函数；补一条真实入口回归，断言加入无关局部别名后，模块级调用仍在原行报 `E_ARCH_CLOCK_READ`。这两项不需要改 `ARCH-0001.md`。`src/codist/arch_clock.py:24`、`tests/test_arch_clock_closure.py:40`