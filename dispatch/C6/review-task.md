# 评审：C6 源码越层增量门（AC-104.4 / `G-ARCH-LAYER-SCAN`）

你是独立评审（只读 / astra / high）。仓库根 `<repo>`，Python 用 `python`，`PYTHONPATH=src`。

## 被评对象

- `src/codist/arch_layers.py` 新增：`scan_imports`（AST 解析 `src/codist/**/*.py` 的导入）、
  `forbidden_imports`（按 ARCH `layers[].depends_on` 判越层）、`_load_import_allowlist` / `check_imports`
  （基线 `arch/layers-allowlist.json`：未登记即拒、`due < revision` 即拒、消失只 warn）。
- `src/codist/arch_register.py:231` 把它接进 `@4` 的共享 `check_block`。
- `src/codist/drawing_codes.py` 新增 4 个码（3 block + 1 warn）。
- `arch/layers-allowlist.json`：**49 条**存量越层边（owner=supervisor、due=M3、reason 统一）。
- 证据：`dispatch/C6/run/01-inventory.out`（49 条逐条 + 源码行号）、`02-arch-check.out`、`03-negatives.out`、
  `04-target-tests.out`、`receipt.md`、`report.md`、`supervisor-note.md`。

## 背景约束（重要）

`arch/ARCH-0001.md` 曾被 worker 改动，督导已按已注册快照 `arch/ARCH-0001.rev20.md` **逐字节还原**
（见 `dispatch/C6/supervisor-note.md`）。所以本轮**不应**在 ARCH 正文里找「已接线」字样；
`G-ARCH-LAYER-SCAN` 的措辞更新归 ARCH rev21。你要评的是**代码门 + 基线**。

## 你要判的

1. **判据是否真**：新建一条未登记的越层导入（只在隔离临时根改源码，ARCH 字节不变）→ `arch check` 必须退 2
   且报 `E_ARCH_LAYER_IMPORT` 并指向源码行；把它登记进基线且 `due >= revision` → 退 0；`due < revision` → 退 2
   （`E_ARCH_LAYER_IMPORT_OVERDUE`）；基线里有而源码已无该边 → 只 warn（`W_ARCH_LAYER_IMPORT_STALE`）。
2. **基线是否完整且未夹带**：`arch/layers-allowlist.json` 的 49 条是否与 `scan_imports`+`forbidden_imports`
   在**当前真仓**上算出的 49 条逐条相等（from/to 唯一、行号来自 `01-inventory.out`）？有没有把「本该被拒的新边」
   偷偷写进基线？`file` 里的行号与源码实际行是否对得上（抽 5 条）。
3. **是否能被绕过**：`from . import x`、`from .pkg import x`、`import codist.x.y`、包 `__init__` 重导出、
   同名不同层、`layer` 缺失或坏形状、`depends_on` 为空 vs 同层；有没有哪一类会静默放行？
4. **fail-closed**：`src/codist` 不存在 / 不可读 / 有语法错误 / 基线文件坏 JSON / 条目字段缺 → 是否都阻塞
   （`E_ARCH_LAYER_IMPORT_INPUT` 等），有没有「读不到就当通过」。
5. **没有放宽**：新增测试是否删改了既有断言；`tests/test_arch_register.py` 等是否被改弱。
6. **ARCH 正文是否真的还原**：`arch/ARCH-0001.md` 与 `arch/ARCH-0001.rev20.md` 是否**逐字节相同**；
   `git diff -- arch/` 是否为空。
7. 结论：**能不能提交**（这道门能不能作为 AC-104.4 的机器门）。

## 硬规矩

- 只读：不许写文件、不许改代码；可跑只读命令与单模块测试，不许全量套件、不许注册/rebuild、不许起 codex。
- 每条结论带 `file:line` 或证据路径；空结论按「未核」计 P1。

## 输出格式

```
## 总结
<P0/P1/P2 数；能不能提交：能/不能 + 一句话>

## 逐项复核
| 项 | 结论 | 实测 | 残留 |

## 基线 49 条
<抽样核对结果 + 是否有夹带>

## 结论
<AC-104.4 是否可据此判「有机器门」>
```
