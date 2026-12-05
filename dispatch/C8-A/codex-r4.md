## P1-1 封印允许装饰器改变已核准时钟函数的行为

在真实 `clock.py` 的内存副本里，用 `now_ms` 前的空行放入 `@functools.cache`，保持读钟行号不变。`arch_clock.check(root, 20)` 返回 `[]`，但第二次调用会复用第一次的毫秒值，账本和 UUID 的时间都可能停住。单行签名改动同样不影响哈希。另一个复现是在文件末尾追加同名 `now_ms` 并返回 `0`，门禁仍返回 `[]`，调用方实际拿到后一个定义。[arch_clock.py:25](F:/codist/src/codist/arch_clock.py:25) · [clock.py:14](F:/codist/src/codist/clock.py:14)

r3 反例的边界已实测：在 `now_ms` 函数体内加入奇偶分支会报 `E_ARCH_CLOCK_READ`，在 `uuid7` 里另加 `time.time()` 判断也会报；改成 `if clock.now_ms() % 2` 则返回 `[]`。门禁识别直接墙钟调用，调用方怎样使用返回值属于数据流审查范围。按本轮声明的边界，最后一例不单独阻塞。[arch_clock.py:29](F:/codist/src/codist/arch_clock.py:29) · [ledger_store.py:32](F:/codist/src/codist/ledger_store.py:32)

最小改法是要求三个导出名各有且仅有一个顶层同步定义，将签名纳入封印，并拒绝装饰器。用保留原行号的缓存装饰器和同名覆盖作负例。

## P2-1 用函数末行匹配调用起始行，会丢失或错认函数归属

把单个 `return` 拆成两行，让 `time.time()` 在第一行、右括号在第二行，`_calls` 返回的函数名和摘要都是空串。即使重新核准新摘要，调用仍匹配不上。反过来，若顶层函数最后定义了内层函数，内层末行的读钟会被标成外层函数。现有摘要仍会拒绝这个改写。顶层 `async def` 和普通类方法没有封印，重复的同名直接读钟也不能重复消费同一封印。[arch_clock.py:23](F:/codist/src/codist/arch_clock.py:23) · [arch_clock.py:111](F:/codist/src/codist/arch_clock.py:111)

现有单行 `def` 头的切片下标正确，docstring 会进入摘要。`tz=`、行内注释和函数体重排触发复审，是三个固定入口可以接受的收紧。CRLF/LF 由文本读取统一，单改行尾风格不会改变摘要。最小改法是从已核准函数的唯一 `Return` 表达式向下定位调用，直接关联 AST 节点，并补一个跨行 `return` 的重新核准用例。[arch_clock.py:26](F:/codist/src/codist/arch_clock.py:26) · [arch_clock.py:68](F:/codist/src/codist/arch_clock.py:68)

## P2-2 账本时间在毫秒边界可能提前 1 ms

对同一时刻 `1700000000000999900` 纳秒，旧 `utc_now_ms` 按 UTC 微秒截断，写出 `2023-11-14T22:13:20.000Z`。把该时刻以浮点秒传给新实现，实测写出 `2023-11-14T22:13:20.001Z`。现有测试直接 mock 已换算的整数毫秒，覆盖不到这次舍入。[ledger_store.py:24](F:/codist/src/codist/ledger_store.py:24) · [clock.py:15](F:/codist/src/codist/clock.py:15) · [test_arch_clock_shape.py:109](F:/codist/tests/test_arch_clock_shape.py:109)

最小改法是让账本的 `utc_now_ms` 使用已有的 `clock.utc_now()`，沿用原来的微秒整除格式化。这样可恢复账本的截断语义，同时保留 `uuid7` 原有的毫秒算法。

REVIEW: blocked