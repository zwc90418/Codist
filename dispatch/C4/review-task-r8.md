# 终审 r8：r11（静态导入缺文件 fail-closed）是否关闭 r7 的 P1

你是独立评审（只读 / astra / high）。仓库根 `<repo>`，Python 用 `python`，`PYTHONPATH=src`。

## 前情

r7 只判 1 条 P1：`from . import leaf` 且 `leaf.py` 缺失时门禁退 0（应 fail-closed）。
r11 已修：`from . import NAME` 一律入队；找不到模块文件/包目录时报
`E_ARCH_CLOCK_READ <pkg>/__init__.py:<行号>`「静态导入无法解析」。
32 模块 321 项全过；候选与允许清单字节未变。

## 本门合同（与 r7 相同，按这个判）

- 范围：`drawing.CHECK_MODULES` + `portability` 出发的 `codist` 包内**静态** import 传递闭包（含各级现存 `__init__.py`）。
- 判据：调用形态 `.today()` / `.now()` / `.time()` / 裸 `time()`；不解析绑定。
- 允许清单：每 `(path,line)` 登记数 == 命中数；未消费登记按清单下标阻断；过期阻断。
- 合同外（已披露，不算 P1）：动态导入、`getattr`/`eval`/`exec` 动态取值、裸重命名调用 `t()`。

## 你要判的

1. **r7 的 P1 是否关闭**：子包 `from . import leaf`（`leaf.py` 存在→命中调用行；删除→指向
   `__init__.py` 导入行）；显式 `from .leaf import check` 缺文件仍指向 `leaf.py`。给实测。
2. **缺文件的其他写法**：`from .pkg import x`（`pkg` 目录缺 `__init__.py`）、`import codist.pkg.leaf`
   （模块不存在）、包目录存在但为空——这三类是否都 fail-closed（退 2），还是又静默跳过？
3. **没有放宽**：r11 是否只加了三格、没有删/改既有断言；允许清单 11 条语义仍被测试锁住。
4. **候选与清单未变**：105746 字节、sha256 `c876cae7…`、`arch_hash` `52c2ad29…`、清单 11 条；
   真仓 0 阻塞 20 告警、`--placeholder` 只 `E_PLACEHOLDER_MISSING`、32 模块 321 项 exit 0。
5. **合同内最后一次扫描**：只判「closure 内的真实时钟调用或其静态导入边会被静默放过」这一类。
   找到就列 P1 + 最小修复面；找不到写「未发现」。

## 硬规矩

- 只读：不许写文件、不许改代码；可跑只读命令与单模块测试，不许全量套件、不许注册/rebuild、不许起 codex。
- 每条结论带 `file:line` 或证据路径。

## 输出格式

```
## 总结
<P0/P1/P2 数；能不能签字注册：能/不能 + 一句话>

## 逐项复核
| 项 | 关掉了？ | 实测 | 残留 |

## 缺文件其他写法
<三类逐条>

## 合同内安静漏报扫描
<有/无>

## 最小修复面
```
