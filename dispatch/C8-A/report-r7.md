STATUS: done

## 字节封印

`arch_clock.check` 先确认 `src/codist/clock.py` 是精确拼写的普通文件且同目录无同名遮蔽条目，再核对原始字节的 SHA-256 并执行一次 `ast.parse`。通过后只扫描其他源码的读钟调用。`clock.py` 是核准的 19 行，`arch_clock.py` 共 121 行。

修改 `clock.py` 必须在同一代码变更中更新 `CLOCK_SEAL`，并走代码评审。封印覆盖核准的源文件字节和同目录遮蔽检查。运行期 monkeypatch、`exec` 和 import 劫持超出这道门禁的范围。

## 用例

表中的结构拒绝均为 `E_ARCH_CLOCK_STRUCTURE`，`path` 一律是 `src/codist/clock.py`。

| 用例 | 期望 | 实际 |
|---|---|---|
| 核准原样 | 通过，只做语法解析 | 0 条 finding，解析一次，读钟调用扫描未访问该文件 |
| 改一个字节 `1000` → `1001`，或改成 CRLF | 结构拒绝 | 均为封印不匹配 |
| `return 0`，或把读钟移进默认参数 | 结构拒绝 | 均为封印不匹配 |
| 新增函数 docstring | 结构拒绝 | 封印不匹配 |
| 追加同名函数，或改函数名 | 结构拒绝 | 均为封印不匹配 |
| 删除 `import time` | 结构拒绝 | 封印不匹配 |
| 模拟封印匹配但源码语法非法 | 结构拒绝 | 报 `SyntaxError` |
| 文件缺失、改名为 `Clock.PY`、替换为目录 | 结构拒绝 | 均拒绝 |
| 同目录有 `clock/__init__.py`、`CLOCK/__init__.PY`、`Clock.pYi`、`clock.PYC`、`CLOCK.PyD` 或模拟并存 `Clock.PY` | 结构拒绝 | 均报同名遮蔽 |
| `clock.py` 或其包目录为 symlink 或 junction | 结构拒绝且不读取 | 模拟文件系统属性的四组测试通过 |
| `sub/helper.PY`、`sub/other.Py` 有读钟 | 按实际文件名报未登记 | 均在源文件第 2 行报 `E_ARCH_CLOCK_READ` |
| 8 条 `due: 20` 例外 | rev20 有效，rev21 起全部过期 | rev20 0 条，rev21 8 条 `E_ARCH_CLOCK_READ`，位置和过期理由一致 |

## ARCH 门禁差异

`arch check --json` 改前和改后均退出 `2`。6 条阻断和 5 条告警的完整 JSON 逐项相同，无新增、消失或文案变化。

| 既有阻断 | 位置及归属 |
|---|---|
| 1 条 `E_ARCH_MODULE_UNMAPPED`、3 条 `E_ARCH_LAYER_IMPORT_INPUT` | `/modules` 及 `dsh_bridge`、`ledger_store`、`prd` 三处导入 `clock`，督导 rev21 处理 |
| `E_ARCH_PRD_NOT_LATEST` | `/prd/rev` 钉 rev33，当前登记 rev34 |
| `E_ARCH_RATCHET_GROWTH` | `/ratchet/src/codist/drawing_codes.py` 基线 768 行，实际 812 行 |

## 证据

- `run/01-seal-before.out`、`run/02-seal-after.out` 含改前和改后的探针结果及 `arch check` JSON。
- `run/03-tests.out` 记录 Python 3.12.9 的 280 项定向测试，278 通过、2 跳过，退出码为 0。Windows 权限不足（WinError 1314）导致真实文件和目录 symlink 用例跳过。模拟链接用例和真实目录 junction 用例通过。
