## 总结

**P0：0；P1：1；P2：0；P3：0。不能签字注册。** r5 的三个原始反例已全部关闭。剩下的一条 P1 是：函数定义后、调用前才导入的时钟别名会被漏掉。Python 实际执行了 `date.today()`，真实 `arch check` 却退出 `0`，没有阻塞。根因在 `src/codist/arch_clock.py:74`。

## 逐项复核

以下探针均走 `arch.main(["check", …])`，只在内存替换 `src/codist/__init__.py` 的源码，不替换扫描器、退出码判据或允许清单。入口见 `src/codist/arch.py:72`。

| 项 | 关掉了？ | 实测 | 残留 |
|---|---|---|---|
| r5 顺序别名 | 是 | 模块先调用后重绑、函数内先调用后重绑、类体含未执行导入分支，分别退出 `2`；各仅报一条 `E_ARCH_CLOCK_READ`，准确指向调用行 `2`、`3`、`5`。与 `dispatch/C4/run/05-clock-scan.out:31` 一致。 | 不涵盖函数定义后才建立的外层绑定。 |
| 条件导入歧义 | 是 | 两分支把 `date` 绑到不同目标，调用在第 `5` 行退出 `2`。两个目标都不是时钟时，不调用别名和调用别名两种对照均退出 `0`、无阻塞。 | 未见所问误报。`src/codist/arch_clock.py:78` |
| 既有断言 | 未见放宽 | 通读全文件并核对 `git diff`：退出码、唯一码与调用位置、同址次数、未消费清单下标仍有精确断言；r9 增加了顺序、方法作用域和歧义对照。见 `tests/test_arch_clock_closure.py:61`、`:105`、`:130`。 | 该文件未跟踪，普通 `git diff` 没有 r8 文件基线；能判“未见放宽”，不能证明逐字未改。 |
| 候选与允许清单 | 是 | 独立复算：`105746` 字节，SHA-256 `c876cae7…a5a08a65`，`arch_hash` `52c2ad29…71584b57`；清单 SHA-256 `112af6e5…f2e1e3fd3`。闭包 `71` 个文件，`11` 条登记与 `11` 次命中按 `(path,line)` 逐项相等。 | 与 `dispatch/C4/report-r9.md:6` 一致。 |
| 真仓检查与回归收据 | 是 | 真仓普通检查实跑退出 `0`，`0` 阻塞、`20` 告警；`--placeholder` 退出 `2`，唯一阻塞为 `E_PLACEHOLDER_MISSING`。 | `32` 模块、`319` 项、`OK`、退出 `0` 已核收据，本轮未重跑。`dispatch/C4/run/04-target-tests.out:2` |

## 合同内静默漏报扫描

**有，P1：扫描器把函数定义时的绑定当成了函数执行时的绑定。** 最小实测反例只有一次静态导入：

```python
def read():
    return stamp.today()
from datetime import date as stamp
observed = read()
```

Python 执行后，`type(observed) is datetime.date` 为真。把同一段源码交给门禁，实测退出 `0`、`findings=[]`；预期是退出 `2`，报 `E_ARCH_CLOCK_READ@src/codist/__init__.py:2`。把 `read` 放进外层函数，再在外层导入 `stamp` 后调用，也得到真实日期并被放行。两例是同一根因，只计一条 P1。

`src/codist/arch_clock.py:74` 遇到函数定义就递归扫描函数体；`src/codist/arch_clock.py:65` 复制的是当时的外层绑定。后续导入生效时，函数体里的调用已判定完毕。

## 最小修复面

只改 `src/codist/arch_clock.py:62` 的函数体外层名字解析：函数体按执行时可达的全局或闭包绑定判定；无法确定唯一目标、但可能是时钟时，在**调用行**拒绝。模块和类体继续按执行顺序扫描，不要把后续导入无条件套到先前已执行的调用上。

在 `tests/test_arch_clock_closure.py:130` 附近补两个回归：模块全局晚导入、闭包外层晚导入。两者都应从退出 `0` 变为退出 `2`，分别精确指向反例第 `2`、`3` 行；候选与允许清单无需改动。