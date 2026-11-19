# C8-A r7：结构断言改成「clock.py 字节封印」，并修文件系统三处漏判

先读 `dispatch/C8-A/codex-r5.md`。

r5 的逐条结构断言每加一条规则就被找到下一个等价写法（`return 0`、默认参数读钟、删 `import time`、同名包遮蔽、大写扩展名）。这说明**逐条放行**是错的方向：`clock.py` 只有 19 行、改动极少，正确做法是把整份文件当成一个被核准的字节对象。

## 一、`clock.py` 字节封印（替代全部逐条结构断言）

- 常量 `CLOCK_SEAL = "<sha256 of src/codist/clock.py 的字节>"`（用 `canonical.sha256_hex` 或 hashlib 直接算，写死在 `arch_clock.py`）。
- `arch_clock.check` 先做封印校验，任一不满足报 `E_ARCH_CLOCK_STRUCTURE`（path = `src/codist/clock.py`）：
  1. `src/codist/clock.py` 存在、是**普通文件**（`is_file()` 且 `not is_symlink()` 且 `not is_junction()`）；
  2. 同目录下不存在 `clock/` 目录、`clock.pyi`、`clock.PY` 等任何可遮蔽/重复的条目（大小写不敏感比较，Windows 上尤其要）；
  3. 文件字节 sha256 == `CLOCK_SEAL`；
  4. `ast.parse` 成功（否则报同一码）。
- 封印通过后，`clock.py` 从读钟点扫描中排除；其它文件照旧（8 条限期条目 + 未登记即拒）。
- 删掉 `_valid_clock` 那套逐条 AST 断言（连同它对注释/顺序的依赖），测试改成：改一个字 → 拒；加 docstring → 拒；追加同名函数 → 拒；改名 → 拒；删 `import time` → 拒；放 `clock/__init__.py` → 拒；`clock.py` 换成链接 → 拒；原样 → 通过且 `check` 不看它内部。
- 写清合同（docstring + 报告）：**改 `clock.py` 必须同时更新 `CLOCK_SEAL`，这是代码改动、要走评审**；封印只保证「被核准的 19 行」，不防运行期 monkeypatch / `exec` / import 劫持——这是本门声明的边界。

## 二、文件系统三处漏判（r5 的 P1-2、P2-1）

- 扩展名匹配改成大小写不敏感（`.py`/`.PY`/`.Py` 都算），诊断里保留真实拼写。
- 同名包/链接导致「扫描的模块」与「运行期导入的模块」不一致时，按上面的封印校验报 `E_ARCH_CLOCK_STRUCTURE`。
- 顺手加一条测试：`src/codist/sub/` 下放一个 `helper.PY` 读钟 → 必须被扫到并报未登记。

## 三、P3-1

删掉 `tests/test_arch_clock_shape.py` 里「函数体严格等于 `[ast.Return]`」「三个函数固定顺序」这类与合同不一致的断言（封印已覆盖），只保留：封印校验、改字即拒、八条限期条目行为不变。

## 四、仍是临时红

`clock` 还没进 ARCH `modules`（4 条 `E_ARCH_*` 由督导 rev21 补），别去改 ARCH。

## 硬规矩（同 r5）

只改 `src/codist/clock.py`（如需）、`src/codist/arch_clock.py`、`src/codist/ledger_store.py`、`arch/clock-allowlist.json`（8 条不动）、相关测试与 `docs/` 说明；不碰 ARCH/ratchet/prd/ledger/reviews/milestones/drawings/PROGRESS；不写 Git；不跑全量 discover；不 nest codex；`arch_clock.py` 不得比 121 行更长（删掉逐条断言后应该更短）。

证据：`run/01-seal-before.out`、`run/02-seal-after.out`、`run/03-tests.out`。报告 `dispatch/C8-A/report-r7.md`，首行 `STATUS: done|blocked`，含用例表（每条用例 → 期望/实际）与 `arch check` finding 差异。
