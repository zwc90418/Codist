# 评审任务：C8-A r5/r6（删掉哈希封存，改结构断言）

先读 `dispatch/C8-A/codex-r4.md`（你上轮 P1-1 装饰器/同名覆盖、P2-1 行号归属、P2-2 毫秒舍入）与 `report-r5.md`、`report-r6.md`。只读；可跑单个测试模块；不跑全量。

本轮把 r4 的「按函数体哈希封存」**整体删除**，改成：

- `src/codist/clock.py` 是唯一读钟点，`arch_clock.scan` 不收录它；
- 改为对 `clock.py` 做结构断言（`E_ARCH_CLOCK_STRUCTURE`）：恰好 3 个顶层普通 `def`（`utc_now`/`now_ms`/`now_epoch`）、无装饰器、每个函数体恰好一条 `return`、模块级只允许 docstring/两个 import/这三个定义、名字不得重复；
- 永久例外与 `due` 可选一并删除，`arch/clock-allowlist.json` 只剩 8 条 `due: 20` 的存量债；
- `ledger_store.utc_now_ms` 改用 `clock.utc_now()` 并恢复旧的毫秒截断语义。

## 请确认

1. r4 的 P1-1 反例（`@functools.cache`、末尾同名 `now_ms`、`async def`、函数体加 `if`）现在是否都被 `E_ARCH_CLOCK_STRUCTURE` 拒；有没有别的等价写法能绕过结构断言（例如 `exec`、`globals()` 覆盖、`del` 后重定义、把读钟藏进 `__init__.py`、把 `clock` 换成同名的包 `clock/__init__.py` 目录）。
2. `scan` 用「路径等于 `src/codist/clock.py`」判断排除：这是个字符串常量。如果工作区里出现 `clock.py` 的链接、`clock/` 目录包、或大小写差异（Windows）会不会既排除掉真的读钟文件又放过假的？
3. 8 条限期条目在 rev20/rev21 的判定是否与 r1 行为一致；`due` 回到必填后，旧清单（含 `due`）能否照常工作。
4. P2-2 行为差异是否真的修掉：`utc_now_ms` 的返回值与旧实现**逐字节**相同（含微秒边界、`Z` 后缀、无微秒时的写法），并有测试固定时钟证明；`uuid7` 的毫秒算法未变。
5. r6 的码表登记：`E_ARCH_CLOCK_STRUCTURE` 进了哪张表、是否与 `docs/DRAWING-CODES.md` 一致、有没有顺手把 `E_ARCH_RATCHET_OVERDUE` 又加回新图纸闭集。
6. 回归面：本轮删掉的代码（哈希封存/永久条目）有没有留下死代码、死字段、没人用的测试夹具；`arch_clock.py` 是否比 121 行更长。

## 输出

`## P0|P1|P2|P3-N` + 证据（文件:行 / 复现）+ 最小改法；最后一行 `REVIEW: pass` 或 `REVIEW: blocked`。只给问题。
