# C4-r2：`arch check --json` 分栏输出（唯一改动）

上一轮（C4）已把 `arch@4` 与五道门做完，只剩一条你自己在 `blocked.md` 里点名的缺口：
生产 `arch check --json` 仍输出**扁平数组**，看不出 findings 与 warnings 的区别。

## 授权

只改两个文件：`src/codist/arch.py` 与它对应的测试（`tests/test_arch_cli_json.py`，新建）。
不改其它 `src/`、不改 `arch/ARCH-0001.md`、不注册、不签字、不碰账本/图纸/PRD。

## 要做的事

1. `arch check --json` 的分支改接 `arch_register.check_report(...)`，输出：
   ```json
   {"findings": [...], "warnings": [...]}
   ```
   - 退出码**只由 findings 决定**（warnings 不改退出码）；非 `--json` 时 findings 照旧打印，
     另在末尾以 `W_...` 行打印 warnings（人读）。
2. 保持 `arch check --placeholder`、`arch register --json` 的既有输出形状不变。
3. 新测试 `tests/test_arch_cli_json.py`（或同名已存在则追加）：
   - 正例：`arch check --json` 是对象，两个键都在，`findings=[]`，`warnings` 可为空；
   - 未校准预算：`warnings` 含 `W_ARCH_BUDGET_UNCALIBRATED`，`findings=[]`，退出码 0；
   - 缺 `drivers[].priority`：`findings` 非空、退出码 2，且 `warnings` 不混进 findings；
   - `--placeholder` 仍能报 `E_PLACEHOLDER_MISSING`；
   - **双跑字节一致**：同一输入两次 `arch check --json` 的 stdout 逐字节相同。

## 证据

- `dispatch/C4/run/08-json-split.out`：三种输入的真实输出（每行 `<case>: exit=<n> json=<...>`）。
- `dispatch/C4/run/09-target-tests.out`：`python -m unittest tests.test_arch_cli_json tests.test_arch_register tests.test_arch_v4_gates`。

## 收据

追加到 `dispatch/C4/receipt.md` 的「CLI JSON」行，并在 `dispatch/C4/report-r2.md` 里写：
`STATUS: done|blocked`、各命令退出码、`arch check --json` 的两个键示例。

## 硬规矩

- 不写 `confirmation`；不写 `ledger/`、`prd/`、`reviews/`、`drawings/`；不许 Git 写；不许跑全量套件；
  不许 `arch register` / `arch rebuild`；不许起 codex。
- 不许为了让测试变绿删既有断言。
