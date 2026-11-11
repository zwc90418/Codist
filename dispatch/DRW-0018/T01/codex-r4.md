未发现 P0/P1/P2；r3 的 `+` 词法问题已修复。有 1 条 P3：

- [P3] [tests/test_m5c_rules.py:212](F:/codist/tests/test_m5c_rules.py:212) — 四名字列表仍只声明并断言 `json`，没有落实“四个名字逐项放行”；若解析在第二项后提前停止，当前断言仍会通过 — 建议分别声明 `argparse`、`json`、`pathlib`、`unittest` 并断言放行，补齐列表尾部的回归覆盖。

静态推导的词法结果：

| 输入 | 提取结果 |
|---|---|
| `argparse+json`、`argparse+ json`、`argparse +json` | `argparse`、`json` |
| `C++ + Python` | `c++`、`python` |
| `g++/clang++` | `g++`、`clang++` |
| `pytest-asyncio` | 完整保留 |
| `hashlib.sha256` | 完整保留，不拆 dotted 名字 |
| `argparse + json + pathlib + unittest（…）` | 四个名字全部提取 |

上述合法写法未发现名字吞分隔符或分隔符吞名字。`不采用 flock`、说明尾巴的 `rebuild`、括号内的 `requests` 均不进入名字集合。

已登记值先放行、未登记值再区分双实现与未登记的顺序正确；判据只读显式 `tech`，`@7` 门保持不变。新增断言有效，无空断言或整句文案断言；`test_m5b_checks.py` 的改动限于 `TechSubset`、相关 helper、注释及 docstring。

本轮仅阅读文件与 diff，未运行测试、未修改收据。已核对 r4 原始输出及全量日志；既有失败的 HEAD 复现依据收据记录，本轮未独立复跑。

结论：可收。r3 的 P2 已消除，未发现新的 P0/P1/P2；上述 P3 可记入收据。