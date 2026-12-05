# C4-r13：把 r12 的收尾做完（**只修引用，不许再改判据**）

r12 已把 `src/codist/arch_clock.py` 改成「扫整个 `src/codist`、不做 import 解析」，
`arch/clock-allowlist.json` 也已补到 12 条。但删掉 `seed_modules()` / `_imports()` 后，
**测试夹具与证据脚本还在引用它们**，现在套件跑不起来：

```
tests/design_chain_support.py:25  for name in arch_clock.seed_modules()]
tests/design_chain_support.py:31  for name in arch_clock.seed_modules():
AttributeError: module 'codist.arch_clock' has no attribute 'seed_modules'
```

## 授权与范围（严格）

可写：`tests/design_chain_support.py`、`tests/test_arch_clock_closure.py`、`tests/test_arch_v4_gates.py`
（仅时钟相关用例）、`dispatch/C4/run/probe_r*.py`、`dispatch/C4/**` 的报告。
**不改** `src/`（`arch_clock.py` 已定稿，别动）、不改 `arch/ARCH-0001.md`、不改 12 条允许清单、
不改任何其它 `src/`。不注册/签字/rebuild/全量套件/codex。

## 要做的事（按顺序）

1. `tests/design_chain_support.py`：把 `arch_clock.seed_modules()` 换成一个**本文件内的常量元组**
   （就是夹具要造的那些模块名：`declarations, checklist, decision, drawing_relations, prd_revision,
   ownership, drawing_checks, portability` —— 与原来 seed 的语义一致），删掉对 `arch_clock` 的 import。
2. `tests/test_arch_clock_closure.py`：改写成「全包扫描」语义的用例（文件可改名成
   `tests/test_arch_clock_shape.py`，若改名要保证 `test_arch_*.py` 的 32 模块集合不变——它是
   `tests.test_arch_*` 通配，所以改名不影响数量，但要确认总数仍是 32）：
   - 任意模块（**没有任何人 import 的**模块）出现 `date.today()` → 退 2、指该行；
   - 12 条清单与 12 次命中逐 `(path,line)` 相等 → 退 0；
   - 单命中双登记 → 退 2 且指 `/clock-allowlist/<下标>`；零命中一登记 → 退 2；
   - `due` 过期 → 退 2；
   - `src/codist` 不存在 / 没有 `.py` → 退 2；
   - 形态：`.today()`/`.now()`/`.time(`/裸 `time(` 命中；`ctx['today']`、`.fromisoformat(...)`、
     `date(2000,1,1)`、`.Today()` 不命中。
   - 删掉的旧闭包用例（`initializer_case`、`drawing_task_case`、`ALLOWLIST` 等）在 `report-r13.md` 列名+原因。
3. `dispatch/C4/run/probe_r4.py`（第 117 行 `seed_modules`）等证据脚本：改成打印 `files=<n> hits=<n>`，
   不要再用 `seed_modules`。
4. **在工作树里**（不要临时副本、不要 apply-patch 隔离）跑：
   `python -m unittest tests.test_arch_clock_shape tests.test_arch_v4_gates tests.test_arch_register`
   以及 32 模块那一套，全部 OK；覆盖 `run/04-target-tests.out`（首行命令、末行 `[exit N]`）。
5. 重跑 `run/05-clock-scan.out`（12 命中/12 登记、五类负例）与 `run/02-gate-probes.out`、
   `run/03-arch-check-after.out`（真仓 `arch check` 0 阻塞 / 20 告警、`--placeholder` 只 `E_PLACEHOLDER_MISSING`）。

## 收据

`dispatch/C4/report-r13.md`：`STATUS: done|blocked`、各命令退出码、`arch_hash`（应为
`52c2ad29…`，机器块未改）、字节/sha256（应为 105746 / `c876cae7…`）、扫描文件数、命中数、清单条数、
被删用例清单。

## 硬规矩

- 不许为了变绿删断言或放宽期望；只许按「全包扫描」的新语义改写。
- 不许把判据改回去（不加回 import 解析、不加别名解析）。
- 某条做不到就写 `blocked.md` 指到具体行。
