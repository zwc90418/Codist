## 总结

**P0：0；P1：2；P2：0。不能签字注册。** r7 的原 P1 已关闭，指定的另外三种缺件写法也都退出 `2`。但真实 `arch check` 入口仍能复现两处静默放行：一处漏掉已删除的子模块，另一处漏掉 Python 确实执行的 `date.today()`。对应 `src/codist/arch_clock.py:66`、`src/codist/arch_clock.py:61`。

## 逐项复核

导入用例只在内存中替换文件视图，均走 `src/codist/arch.py:72` 的 `check` 入口。未写文件、未注册、未重建、未跑全量套件。

| 项 | 关掉了？ | 实测 | 残留 |
|---|---|---|---|
| r7 原 P1 | 是 | `from . import leaf`：有时钟时退出 `2`，指向 `probe_pkg/leaf.py:2`；只移除文件，仍退出 `2`，指向 `probe_pkg/__init__.py:1`。显式 `from .leaf import check`：普通文件存在时退出 `0`，缺失时退出 `2`，指向 `probe_pkg/leaf.py`。与 `dispatch/C4/run/05-clock-scan.out:46` 一致。 | 原反例无残留。 |
| 三格与旧断言 | 语义未见放宽；历史差异未完全证实 | 新三格在 `tests/test_arch_v4_gates.py:253`；旧显式导入的缺件路径断言仍在 `tests/test_arch_v4_gates.py:249`。 | r10、r11 收据分别为 320、321 项；数量不能证明每条旧断言逐字未改。见 `dispatch/C4/report-r10.md:8`、`dispatch/C4/run/04-target-tests.out:5`。 |
| 允许清单 | 是 | 独立复算：闭包 71 个文件、11 次调用、11 条登记，逐 `(path,line)` 计数完全相等；rev20 零阻塞，rev21 阻断 11 条。清单 2084 字节，SHA-256 `112af6e5…2e1e3fd3`。 | 精确计数与过期断言见 `dispatch/C4/run/probe_r10.py:26`、`dispatch/C4/run/probe_r10.py:46`；未消费登记按下标阻断见 `src/codist/arch_clock.py:156`。 |
| 候选与真仓门禁 | 是 | 独立复算：105746 字节，SHA-256 `c876cae7…a5a08a65`，`arch_hash` `52c2ad29…71584b57`。普通检查退出 `0`，0 阻塞、20 告警；`--placeholder` 退出 `2`，唯一阻塞为 `E_PLACEHOLDER_MISSING`。与 `dispatch/C4/run/03-arch-check-after.out:74` 一致。 | 32 模块、321 项、`OK`、退出 `0` 已核收据，本轮未重跑：`dispatch/C4/run/04-target-tests.out:2`。 |

## 缺文件其他写法

| 场景 | 实测结果 |
|---|---|
| `from .probe_pkg import x`；目录有 `x.py`，无 `__init__.py` | 退出 `2`，报 `src/codist/probe_pkg.py` 缺失；夹具中 `x.py:2` 的时钟也被单独报出。见 `src/codist/arch_clock.py:38`、`src/codist/arch_clock.py:58`。 |
| `import codist.probe_pkg.leaf`；包存在，`leaf.py` 不存在 | 退出 `2`，指向 `src/codist/probe_pkg/leaf.py`。见 `src/codist/arch_clock.py:47`、`src/codist/arch_clock.py:95`。 |
| `from . import probe_pkg`；目标目录存在但为空 | 退出 `2`，指向夹具导入行 `src/codist/declarations.py:304`。空目录没有被当作已解析的包。见 `src/codist/arch_clock.py:64`、`src/codist/arch_clock.py:108`。 |

## 合同内安静漏报扫描

1. **P1：`from .probe_pkg import leaf` 在删除子模块后变绿。** 保留空的 `probe_pkg/__init__.py`，其中没有 `leaf` 符号。`leaf.py:2` 有 `date.today()` 时退出 `2`；只移除 `leaf.py`，同一导入退出 `0`、`findings=[]`。这与上表“包目录缺初始化文件”不同：这里包本身可解析，丢的是子模块边。原因是只有子模块文件存在才将其入队。见 `src/codist/arch_clock.py:66`。
2. **P1：星号导入漏掉实际执行的时钟。** `probe_pkg/__init__.py` 写字面量 `__all__ = ["leaf"]`，`leaf.py:2` 写 `check = date.today()`。`from .probe_pkg import *` 退出 `0`、`findings=[]`；只把 `*` 换成 `leaf` 就退出 `2` 并命中第 2 行。另用 Python 3.12.9 内存导入器确认，星号写法确实加载了 `codist.probe_pkg.leaf`，`check` 得到 `date` 对象。不是动态导入：扫描器在 `src/codist/arch_clock.py:61` 直接跳过了 `*`。

## 最小修复面

只改 `src/codist/arch_clock.py:60` 的包导入解析，并在 `tests/test_arch_v4_gates.py:253` 旁补对照。对具名导入，区分包已提供的符号与子模块；两者都不能确认时，在导入行阻断。对包的星号导入，至少解析字面量 `__all__` 并追踪其中的子模块；无法静态确定导出范围时，不要静默放行。无需改调用形态、候选或 11 条清单。