# C4-r11：静态导入缺文件要 fail-closed（r7 的唯一 P1）

`dispatch/C4/review-r7.md`：r6 的晚绑定已关，只剩一条 P1——

> 子包 `__init__.py` 写 `from . import leaf`；`leaf.py` 存在时退 2（命中调用行）；
> **把 `leaf.py` 删掉后变成退 0、无 finding**。而 `from .leaf import check` 缺文件时退 2。
> 差别在 `src/codist/arch_clock.py` 的子包导入判定：文件不存在就不加入待扫描集合，于是走不到
> 「缺文件 fail-closed」分支。

## 授权与范围

只改：`src/codist/arch_clock.py`、`tests/test_arch_v4_gates.py`（时钟相关用例）、`dispatch/C4/**`。
不改候选、不改允许清单 11 条、不改其它 `src/`。不注册/签字/rebuild/全量套件/codex。

## 修法

`from . import NAME`（`ImportFrom` 且 `module` 为空、`level > 0`）时，把 `codist.<pkg>.NAME` 加入待扫描集合
**无论文件是否存在**；若它既不是 `.py` 文件、也不是带 `__init__.py` 的包目录，就按「无法扫描该模块」
报 `E_ARCH_CLOCK_READ <pkg>/__init__.py:<行号>`，message 写「静态导入无法解析」。
（即：把现在 `_imports` 里「文件存在才 add」的条件放宽为「一律 add」，让 `scan` 的缺文件分支去报。）

**误报防护**：本仓 `src/codist/__init__.py` 只定义 `__version__`，没有任何 `from . import <symbol>`，
所以不会误报。若你发现真实仓库里有 `from . import <symbol>`（符号定义在包的 `__init__.py` 里），
把它单独列进 `report-r11.md` 并说明处理方式，不许静默放过。

## 测试（走真实 `arch check`）

在 `tests/test_arch_v4_gates.py` 的时钟用例旁补一组三格：

1. 子包 `probe_pkg/__init__.py` = `from . import leaf`，`leaf.py` 存在且第 2 行 `date.today()`
   → 退 2，path 指 `leaf.py:2`；
2. 删掉 `leaf.py` → 退 2，path 指 `probe_pkg/__init__.py`（不得再退 0）；
3. 子包 `__init__.py` = `from .leaf import check`（`leaf.py` 存在）→ 正常；删掉 `leaf.py` → 退 2，
   path 指 `leaf.py`（与现状一致，锁住回归）。

## 证据

- `run/05-clock-scan.out` 增加这三格；保留原有全部各行。
- 重跑 `run/02-gate-probes.out`、`run/03-arch-check-after.out`、`run/04-target-tests.out`（32 模块，必须全 OK）。
- 真仓 `arch check` 仍 0 阻塞、20 告警；闭包仍 71、11 次命中与 11 条登记逐位置相等；
  候选/清单字节不变（再确认一次 sha256）。

## 收据

- `dispatch/C4/receipt.md`：时钟门那行补「静态导入缺文件 fail-closed（含 `from . import`）」。
- `dispatch/C4/report-r11.md`：`STATUS: done|blocked`、退出码、`arch_hash`/字节/sha256、三格实测、
  以及「有没有 `from . import <symbol>` 的真实用例」的明确结论。
