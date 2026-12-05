# C6 复审 r2：两条 P1（包导入丢边、递归未归层）是否关闭

你是独立评审（只读 / astra / high）。仓库根 `<repo>`，Python 用 `python`，`PYTHONPATH=src`。

## 前情

r1（`dispatch/C6/review-r1.md`）判 **P1=2**：①`from .pkg import store` / `import codist.pkg.store`
只取第一段，包目录时边消失（退 0）；②扫描器用裸文件名当模块 id、`__init__.py` 不在完整性门，
经 `__init__` 重导出或同名 `same.py` 可绕过。r2（`dispatch/C6/report-r2.md`）已改：
模块 id 用相对路径（`a/b.py` → `a.b`，`pkg/__init__.py` → `pkg`）、导入解析到真实目标（歧义阻塞）、
未归层且参与边的模块阻塞。真仓 `arch check` 0 阻塞、`W_ARCH_LAYER_IMPORT_STALE`=0，49 条基线逐条相等。

## 你要判的

1. **r1 的两条是否关闭**（自己构造，走真实 `arch check`）：
   - `from .pkg import store` 与 `import codist.pkg.store` → 退 2 且 path 指 `x → pkg.store`；
   - `pkg/__init__.py` 里 `from .. import ledger_store` → 退 2（不是 0）；
   - 两个目录的同名 `same.py` 各自归层、不合并；
   - `pkg/store.py` 与 `pkg/store/__init__.py` 并存 → `E_ARCH_LAYER_IMPORT_INPUT`；
   - 未归层模块参与边 → 阻塞；不参与边的未归层文件（如 `src/codist/__init__.py`）不报。
2. **有没有新洞**：`from . import *`、`from ..pkg.sub import x`、多级相对（`from ... import x`）、
   `import codist`（根包）、`if TYPE_CHECKING:` 里的导入、`try/except ImportError` 里的导入 ——
   各自是「被正确判定」还是「静默跳过」？逐类给结论。
3. **没有放宽**：`git diff HEAD -- tests` 里除新增 `tests/test_arch_layer_imports.py` 外还有没有改动；
   49 条基线是否仍逐条相等、`arch/ARCH-0001.md` 是否仍与 `arch/ARCH-0001.rev20.md` 逐字节相同。
4. **结论**：能不能作为 AC-104.4 的机器门提交（能/不能 + 若不能给最小修复面）。

## 硬规矩

- 只读：不许写文件、不许改代码；可跑只读命令与单模块测试，不许全量套件、不许注册/rebuild、不许起 codex。
- 每条结论带 `file:line` 或证据路径。

## 输出格式

```
## 总结
<P0/P1/P2 数；能不能提交：能/不能 + 一句话>

## 逐项复核
| 项 | 结论 | 实测 | 残留 |

## 新洞扫描
<逐类>

## 最小修复面
```
