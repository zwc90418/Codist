# 终审 r4：C4-r6 的两条时钟 P1 是否关闭（其余项已判关）

你是独立评审（只读 / astra / high）。仓库根 `<repo>`，Python 用 `python`，`PYTHONPATH=src`。

前情：r1→r2→r3 三轮复评，r3 判 `P0=0 / P1=2 / P2=1`，两条 P1 都在时钟门：

1. 包初始化文件（根包 `src/codist/__init__.py` 与各级父包）不在闭包内；
2. 一条允许清单条目会放行同一行的**多次**调用。

worker（C4-r6）已改 `src/codist/arch_clock.py`：闭包补各级父包现存的 `__init__.py`（现 71 个模块）；
允许清单按「一条只放行一次命中」计数（`ordinal`）。新增 `tests/test_arch_clock_closure.py` 三条回归。
r3 的其余 5 项已判关，`ARCH-0001.md` 未改（105746 字节、sha256 `c876cae7…`、`arch_hash` `52c2ad29…`）。

## 你要判的（只判这些 + 是否引入新问题）

1. **包初始化进闭包**：独立验证——用内存/临时根把 `src/codist/__init__.py` 改成含 `date.today()`
   且不登记允许清单，真实 `arch check` 是否退 2 并报 `E_ARCH_CLOCK_READ@src/codist/__init__.py:行号`；
   登记后是否退 0。闭包是否包含各级**现存**父包的 `__init__.py`（不存在的不强求）。
2. **同一行多次调用**：把 `drawing_task.py:61` 改成同一行两次 `date.today()`（单条允许清单），
   真实 `arch check` 是否退 2 且 message 指出「第 2 次调用」；补第二条同 (path,line) 允许清单后是否退 0。
   注意：允许清单里同 (path,line) 的**重复条目**在旧实现里是被拒的——现在允许成对登记，确认这不是放宽成"随便重复都行"。
3. **没有回归**：`dispatch/C4/run/02-gate-probes.out`、`03-arch-check-after.out`、`05-clock-scan.out`
   与 `04-target-tests.out` 是否自洽（49 个旧负例、推进门、时钟各例、231 项测试）；`ARCH-0001.md`
   是否确实未被改动（字节与哈希）。
4. **是否还有第三个类似漏洞**（你自己找）：时钟门还有没有别的「同一位置/同一结构只算一次」的盲点，
   或闭包漏掉的执行路径（例如 `python -m codist.xxx` 的 `__main__`、动态导入、`importlib`）。
   有就给最小修复面；没有就明确写「未发现」。

## 硬规矩

- 只读：不许写文件、不许改代码；可跑只读命令与单模块测试，不许跑全量套件、不许注册/rebuild、不许起 codex。
- 每条结论带 `file:line` 或证据路径；空结论按「未核」计 P1。

## 输出格式

```
## 总结
<P0/P1/P2 数；能不能签字注册：能/不能 + 一句话>

## 两条 P1 复核
| 项 | 关掉了？ | 证据 | 残留 |

## 回归检查
<证据自洽性 + ARCH 字节/哈希>

## 第三个漏洞扫描
<有/无 + 依据>

## 最小修复面
<若不能注册>
```
