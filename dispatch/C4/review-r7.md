## 总结

**P0：0；P1：1；P2：0。不能签字注册。** r6 的晚绑定 P1 已关闭：三个反例都被真实 `arch check` 拦在调用行。阻止签字的是另一条合同内 P1：子包用 `from . import leaf` 导入子模块时，移除 `leaf.py` 后，门禁反而从退出 `2` 变成退出 `0`。这违反了“缺文件必须阻断”的约定。见 `src/codist/arch_clock.py:61`、`dispatch/C4/review-task-r7.md:15`。

## 逐项复核

| 项 | 关掉了？ | 实测 | 残留 |
|---|---|---|---|
| r6 晚绑定 | 是 | 模块晚导入、闭包晚导入、`d = date` 赋值别名均退出 `2`，各只有一条 `E_ARCH_CLOCK_READ`，分别指向调用行 `2`、`3`、`2`。与 `dispatch/C4/run/05-clock-scan.out:40` 一致。 | 无 |
| 旧用例与清单语义 | 按新合同，是 | 旧绑定用例中的匹配与非匹配调用均有对应断言；同址多次调用、未消费登记的下标仍精确校验。真仓按 rev21 复算，11 条时钟例外全部过期。见 `dispatch/C4/report-r10.md:25`、`tests/test_arch_clock_closure.py:110`、`tests/test_arch_clock_closure.py:146`、`dispatch/C4/run/05-clock-scan.out:24`。 | 旧规则对 `.fromisoformat()` 的阻断是有意取消，不是新合同漏测。 |
| 候选与真仓门禁 | 是 | 独立复算：`105746` 字节，SHA-256 `c876cae7…a5a08a65`，`arch_hash` 为 `52c2ad29…71584b57`，清单 SHA-256 `112af6e5…2e1e3fd3`。普通检查退出 `0`，0 阻塞、20 告警；`--placeholder` 退出 `2`，唯一阻塞为 `E_PLACEHOLDER_MISSING`。见 `dispatch/C4/run/03-arch-check-after.out:74`、`dispatch/C4/run/05-clock-scan.out:22`。 | 32 模块、320 项、`OK`、退出 `0` 已核收据，本轮未重跑：`dispatch/C4/run/04-target-tests.out:2`。 |
| 调用形态与误报 | 是 | 真仓闭包 71 个模块，11 次命中与 11 条登记按 `(path,line)` 计数完全相等。`time.time ()`、`(x.now)(None)`、`table[0].today()`、`(time)()` 均命中；`.Today()`、`ctx['today']`、`.fromisoformat(...)`、`date(2000,1,1)` 均放行。见 `src/codist/arch_clock.py:23`、`dispatch/C4/run/05-clock-scan.out:21`。 | `.Today()` 大小写不同，不是合同中的 `today`。 |
| 静态闭包缺文件 | **否，P1** | 通过真实 `arch check` 入口，仅在内存替换文件视图：子包 `__init__.py` 写 `from . import leaf`；`leaf.py` 存在且第 2 行调用 `date.today()` 时退出 `2`；只移除该文件后退出 `0`、`findings=[]`。改用 `from .leaf import check`，同样缺文件则退出 `2` 并指向 `leaf.py`。入口：`src/codist/arch.py:72`；分支差异：`src/codist/arch_clock.py:57`。 | 现有缺文件测试只覆盖能阻断的后一种写法：`tests/test_arch_v4_gates.py:228`。 |

## 合同内形态漏报扫描

**调用形态本身未见漏报；漏的是静态导入边。** 扫描器对非顶层包先检查子模块文件是否存在，存在才把它加入待扫描集合。因此文件一旦缺失，扫描器就不会走到本应报告缺文件的分支。见 `src/codist/arch_clock.py:61`、`src/codist/arch_clock.py:88`。

**已披露，不计 P1：**动态导入、`getattr`／`eval`／`exec`／`__getattribute__` 动态取值，以及裸重命名 `t()`，都在合同外。见 `dispatch/C4/review-task-r7.md:20`。

## 最小修复面

只改 `src/codist/arch_clock.py:59` 的子包导入判定：保留合法包内符号导入；对 `from . import leaf`，若既找不到子模块，也不能确认是包已提供的符号，就报告未解析的静态导入，不要静默跳过。在 `tests/test_arch_v4_gates.py:220` 旁补一组对照：**子模块存在时报调用行；移除后报缺失路径；合法包内符号不误拦**。无需改调用形态、候选或 11 条允许清单。