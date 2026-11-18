# 终审 r7：时钟门改为「按调用形态判」后是否关闭 r6 的 P1

你是独立评审（只读 / astra / high）。仓库根 `<repo>`，Python 用 `python`，`PYTHONPATH=src`。

## 前情

r6 判 1 条 P1：函数定义后、调用前才导入的别名被漏报（`def read(): return stamp.today()` 之后
`from datetime import date as stamp`）。这类问题已连续三轮出现在**别名解析**上，所以本轮把判据
换成**按调用形态**：`X.today(...)` / `X.now(...)` / `X.time(...)`（`X` 任意）与裸 `time(...)`
一律视为可能的系统时钟读取 → `E_ARCH_CLOCK_READ`；**不再解析任何绑定/顺序/作用域**。
真实仓库扫出的命中仍恰好 11 处，与现有 11 条允许清单逐位置一致（候选、清单字节未变）。

## 本门合同（判据边界；按这个判，不要扩到合同外）

- 扫描范围：从 `drawing.CHECK_MODULES` + `portability` 出发的 `codist` 包内**静态**
  `import`/`from ... import` 传递闭包（含各级现存 `__init__.py`）；缺文件 fail-closed。
- 判据：**调用形态**——属性名为 `today`/`now`/`time` 的调用，以及裸 `time(...)`。
  不推断接收者绑定；误报由允许清单逐条 `{path,line,owner,due,reason}` 登记。
- 允许清单：每 `(path,line)` 登记数 == 命中数；未消费登记按清单下标阻断；`due` 过期阻断。
- **合同外（已披露，不算 P1）**：
  1. 动态导入（`importlib.import_module` / `__import__`）不进闭包；
  2. 动态取值绕过形态（`getattr(date, "today")()`、`eval`/`exec`、`__getattribute__`）；
  3. 裸的重命名调用（`from time import time as t; t()`）——形态不匹配，明确放行。
  以上三条都写在 `dispatch/C4/report-r10.md` 与收据里，是 fail-closed 口径的已知边界。

## 你要判的

1. **r6 的 P1 是否关闭**：模块晚绑定、闭包晚导入、赋值别名（`d = date; d.today()`）三条，
   真实 `arch check` 是否都退 2 且指向调用行。
2. **没有放宽**：`tests/test_arch_clock_closure.py` 里被删/改名的用例是否都有等价替换
   （`report-r10.md` 有处置清单）；允许清单的 11 条语义（双向计数、过期、未消费）是否仍被测试锁住。
3. **候选与清单未变**：105746 字节、sha256 `c876cae7…`、`arch_hash` `52c2ad29…`、清单 11 条、
   真仓 0 阻塞 20 告警、`--placeholder` 只 `E_PLACEHOLDER_MISSING`、32 模块 320 项 exit 0。
4. **形态口径本身是否自洽**：有没有「明显该命中却没命中」的**非动态**形态（例如 `.Today()`、
   `time.time ()` 带空格、`getattr` 之外的静态写法）；有就列 P1 + 最小修复面。
   动态绕界（`getattr`/`eval`/`exec`/裸重命名调用）按合同边界判，写成「已披露」，不算 P1。
5. **有没有把无关调用误伤成阻塞**：在真实仓库里除那 11 处外不应有命中；`ctx['today']`、
   `.fromisoformat(...)`、`date(2000,1,1)` 这类不应被拦。

## 硬规矩

- 只读：不许写文件、不许改代码；可跑只读命令与单模块测试，不许全量套件、不许注册/rebuild、不许起 codex。
- 每条结论带 `file:line` 或证据路径。

## 输出格式

```
## 总结
<P0/P1/P2 数；能不能签字注册：能/不能 + 一句话>

## 逐项复核
| 项 | 关掉了？ | 实测 | 残留 |

## 合同内形态漏报扫描
<有/无；动态绕界单独标注为「已披露」>

## 最小修复面
```
