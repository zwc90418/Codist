# 终审 r9：时钟门改为「扫整个 `src/codist`」后是否可签字

你是独立评审（只读 / astra / high）。仓库根 `<repo>`，Python 用 `python`，`PYTHONPATH=src`。

## 变更（相对 r8）

r8 发现的两条 P1（`from .pkg import leaf` 删文件变绿、`from .pkg import *` 配 `__all__` 漏扫）
都出在**静态 import 闭包**上。所以判据已改成：

> 扫描 `src/codist/**/*.py` 的**全部**文件（现 100 个），**不做任何 import/别名/作用域解析**；
> 命中判据是调用形态 `.today()` / `.now()` / `.time(` / 裸 `time(`；
> 每 `(path,line)` 的允许清单登记数必须等于命中数；未消费登记、过期、清单外命中一律
> `E_ARCH_CLOCK_READ` 阻塞；`src/codist` 不存在或没有 `.py` → 同样阻塞。

现状：命中 12 处 = 登记 12 条（新增的是 `dsh_bridge.py:81`），真仓 `arch check` 0 阻塞 / 20 告警，
32 模块 320 项全过，候选字节与 `arch_hash` 未变（105746 / `c876cae7…` / `52c2ad29…`）。

## 合同（判据边界，按这个判）

- 范围：`src/codist/**/*.py` 全量；不做 import 解析（这是本轮的**设计选择**，为了不再有导入边漏洞）。
- 形态：属性名 `today`/`now`/`time` 的调用 + 裸 `time(`；不推断接收者。
- 清单：双向计数、过期阻断、条目五字段。
- **合同外（已披露）**：动态导入/动态取值（`getattr`/`eval`/`exec`/`importlib`）、
  裸重命名调用（`from time import time as t; t()`）、大小写变体（`.Today()`）。
  这些请判为「已披露边界」，不算 P1。

## 你要判的

1. **r8 的两条 P1 是否因换判据而消失**：`from .pkg import leaf` 删文件、`from .pkg import *` 配
   `__all__`——现在这两种写法下，`src/codist` 里**任何文件**的 `date.today()` 都应被扫到（与 import 图无关）。
   给实测：在临时根里放一个**没人 import** 的模块含 `date.today()` → 是否退 2 并指该行。
2. **是否还有「整类漏扫」**：`src/codist` 下的 `.py` 是否真的全部遍历（子目录、`__init__.py`、
   非 ASCII 文件名、符号链接？）；`src/codist` 为符号链接或不可读时是否 fail-closed。
3. **双重计数/过期/清单外** 是否仍按 r7 语义（`1/1`、`2/2` 放行；`1/2` 指 `/clock-allowlist/<下标>`；
   `0/2` 两条都指；`2/1` 指源码行；`due` 过期阻断）。
4. **没有放宽**：`tests/test_arch_clock_shape.py`（原 `test_arch_clock_closure.py`）的用例是改写成
   新语义还是删断言；`design_chain_support.py` 的夹具常量是否等价于原 seed。
5. **候选与真仓**：`arch check` 0 阻塞 20 告警、`--placeholder` 只 `E_PLACEHOLDER_MISSING`、
   32 模块 320 项 exit 0、字节/哈希与上面一致。
6. **合同内还有没有静默漏报**：只判「`src/codist` 里真实执行到的时钟调用被漏掉」这一类。
   有就列 P1 + 最小修复面；没有写「未发现」。

## 硬规矩

- 只读：不许写文件、不许改代码；可跑只读命令与单模块测试，不许全量套件、不许注册/rebuild、不许起 codex。

## 输出格式

```
## 总结
<P0/P1/P2 数；能不能签字注册：能/不能 + 一句话>

## 逐项复核
| 项 | 关掉了？ | 实测 | 残留 |

## 合同内静默漏报扫描
<有/无>

## 最小修复面
```
