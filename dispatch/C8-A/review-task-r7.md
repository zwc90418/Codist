# 评审任务：C8-A r7（clock.py 字节封印）

先读 `dispatch/C8-A/codex-r5.md` 与 `report-r7.md`。只读；可跑单个测试模块；不跑全量。

r5 的逐条结构断言被你自己推翻后，改成「整份 `clock.py` 一个字节封印」：`CLOCK_SEAL` 常量 + 同目录遮蔽检查 + `ast.parse`，通过后该文件退出读钟扫描；改动 `clock.py` 必须同时改封印并走评审。声明的边界：封印**不**防运行期 monkeypatch / `exec` / import 劫持。

## 请确认

1. 封印是否真的覆盖你 r5 找到的全部反例：`return 0`、默认参数读钟、删 `import time`、追加同名函数、docstring、CRLF、`clock/__init__.py` 遮蔽、symlink/junction、大小写扩展名。还有没有等价绕过（例如 `src/codist/clock.py` 与 `src/codist/Clock.py` 并存、PDB/`.pyc`、`sitecustomize`、`sys.modules['codist.clock']` 预置）。
2. 封印比较的是**原始字节**还是归一化文本？CRLF/LF、BOM、行尾空白是否会因为编辑器/格式化而误拒（误拒可接受，但要写清这是合同的一部分）。
3. `CLOCK_SEAL` 常量与 `clock.py` 是否会漂移：如果只改 `clock.py` 不改封印，`arch check` 必须红（这条本身就是安全属性，确认有测试）；如果只改封印不改文件，也必须红。
4. 遮蔽检查是否会把合法的无关条目误判（例如 `clock_notes.md`、`clockx.py`）；大小写不敏感比较的范围是否过宽。
5. 其余回归：8 条限期条目行为、`utc_now_ms` 毫秒语义、`E_ARCH_CLOCK_STRUCTURE` 码表登记、`arch_clock.py` 111 行（≤121）、`arch check` finding 与 r6 逐项相同（除 4 条已知临时红）。
6. 边界声明是否写在了代码 docstring 里（不只是报告里），后继人能否看到。

## 输出

`## P0|P1|P2|P3-N` + 证据 + 最小改法；最后一行 `REVIEW: pass` 或 `REVIEW: blocked`。
