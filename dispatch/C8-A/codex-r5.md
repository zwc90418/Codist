## P1-1 单条 `return` 仍能让时钟停住

把 `now_ms` 的返回值改成 `0`，或把 `time.time()` 移到参数默认值、在 `return` 中使用该参数，内存复现中 `_valid_clock` 均返回 `True`。后一种写法只在导入时读一次钟，后续 UUID 会一直使用同一毫秒。校验器只检查语句是 `Return`，也未检查签名和注解。[arch_clock.py:24](F:/codist/src/codist/arch_clock.py:24)

最小改法是按函数名校验无参签名、允许的注解及返回表达式 AST。这样可保留多行表达式和冗余括号，同时拒绝常量、缓存默认值及带副作用的表达式。

## P1-2 门禁可以校验与运行时导入不同的 `clock`

内存模拟目录遍历时，删除 `clock.py` 但保留其他源码、仅保留返回常量的 `clock/__init__.py`、以及让该包与合法 `clock.py` 共存，三种情况下 `arch_clock.check` 均返回 `[]`。共存时 Python 优先导入包，结构断言却只检查 `.py` 文件。名为 `clock.py` 的普通文件符号链接也会跟随目标读取，结构合法即获豁免。[arch_clock.py:55](F:/codist/src/codist/arch_clock.py:55) · [arch_clock.py:72](F:/codist/src/codist/arch_clock.py:72)

最小改法是在遍历结果中要求恰有一个精确拼写、非链接的普通文件 `clock.py`，并拒绝可遮蔽它的同名包。缺失、链接或冲突统一报 `E_ARCH_CLOCK_STRUCTURE`。

## P2-1 Windows 上大写扩展名会漏扫读钟点

`name.endswith(".py")` 会跳过 `helper.PY` 和 `clock/__init__.PY`。Windows 的 Python 3.12 可以加载这类源码，其中直接调用 `time.time()` 也不会进入清单判定。这个缺口同样影响普通模块。[arch_clock.py:59](F:/codist/src/codist/arch_clock.py:59)

最小改法是在 Windows 上忽略扩展名大小写来收集源码，保留实际拼写用于诊断，并单独检查权威路径的精确拼写。

## P2-2 删除必需导入后仍能通过结构门禁

从原文件删除 `import time`，`_valid_clock` 实测返回 `True`，但首次调用 `now_ms()` 即抛出 `NameError`。重复 `import time` 也会通过。当前逻辑逐条放行许可导入，最后只核对函数名。[arch_clock.py:21](F:/codist/src/codist/arch_clock.py:21)

最小改法是要求两条指定导入各出现一次，且位于函数定义之前，并覆盖缺失、重复和移位三种情况。

## P3-1 仓库测试会拒绝契约允许的函数文档字符串

给真实 `now_ms` 加一行 docstring，结构门禁会放行，但仓库测试要求整个函数体严格等于 `[ast.Return]`。同一测试还固定了三个函数的排列顺序，而结构契约只要求名字唯一。合法编辑因此可能让测试失败。[test_arch_clock_shape.py:81](F:/codist/tests/test_arch_clock_shape.py:81) · [test_arch_clock_shape.py:275](F:/codist/tests/test_arch_clock_shape.py:275)

最小改法是比较无序函数名，跳过可选 docstring 后检查唯一的 `return`，保留无参断言。

REVIEW: blocked