## P1-1：保留核准赋值，下一行仍可用墙钟决定是否生成 UUID

在真实 `uuid7` 源码的内存副本中，保留第 32 行的 `millis` 赋值，在 `rand_a` 赋值前插入 `if millis % 2: raise ValueError("retry")`。UUID 能否生成随当前毫秒的奇偶变化，原允许清单下的 `arch_clock.check(Path("."), 20)` 仍返回 `[]`。匹配只检查读钟所在的赋值语句，随后就消耗永久例外。[ledger_store.py:32](F:/codist/src/codist/ledger_store.py:32) · [arch_clock.py:111](F:/codist/src/codist/arch_clock.py:111)

最小改法是给四个永久位置同时登记时间值的核准用途。新增一次将 `millis` 用作分支条件的读取，就应报 `E_ARCH_CLOCK_READ`。把上述反例加入回归测试。

## P2-1：等价的 `tz=` 写法会误拒合法时间戳

在真实 `utc_now_ms` 的内存副本中，仅把 `datetime.now(timezone.utc)` 改为 `datetime.now(tz=timezone.utc)`，保留后续 UTC 时间戳格式化。rev20 从 `[]` 变成第 26 行的 `E_ARCH_CLOCK_READ`。冗余括号和等价换行均通过。差别来自整条语句的 `ast.unparse` 文本匹配。[ledger_store.py:26](F:/codist/src/codist/ledger_store.py:26) · [arch_clock.py:34](F:/codist/src/codist/arch_clock.py:34)

最小改法是在核准位置将 `datetime.now` 的这两种 UTC 实参写法归一化，保留对接收者、时区值和结果用途的检查。

## P3-1：现行 `fix` 仍提示复核期限，历史收据仍查不到退役码说明

`W_ARCH_RATCHET_APPROVED` 的机器 `fix` 仍是“复核本轮审批及棘轮期限”。文档另列了“复核审批依据与行数上限”，但读取码表的消费者仍得到旧提示。实查 `terminal_rows()` 也查不到 `E_ARCH_RATCHET_OVERDUE`。退役码未回到新图纸闭集，现有负例要求引用它时返回 `E_WIRING_NEGATIVE_CODE_UNKNOWN`。[drawing_codes.py:707](F:/codist/src/codist/drawing_codes.py:707) · [DRAWING-CODES.md:111](F:/codist/docs/DRAWING-CODES.md:111) · [test_m5c_rules.py:1001](F:/codist/tests/test_m5c_rules.py:1001)

最小改法是按 r3 已提议的范围，同步更新机器 `fix` 与文档投影，并在历史收据展示端补旧码说明。

REVIEW: blocked