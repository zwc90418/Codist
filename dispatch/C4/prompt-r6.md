# C4-r6：修复评 r3 的两条新 P1（都出在时钟门）

`dispatch/C4/review-r3.md`：r2 的六项里 **5 项已关**，剩两条**新 P1**都在我上一轮新增的时钟门上：

1. **包初始化文件不在闭包内**：`arch_clock` 闭包补父包时只纳入 `codist.` 开头的名字，根包 `codist`
   本身（`src/codist/__init__.py`）不在闭包；只往该文件加一次 `date.today()`，`arch check` 仍退 0。
2. **一条例外覆盖同一行的多次调用**：`arch_clock` 按 `(path, line)` 查允许清单，不核命中次数；
   把 `drawing_task.py:61` 改成同一行两次 `date.today()`，`arch check` 仍退 0。

另外一条 P2（不是代码）：`dispatch/C4/review-task-r3.md` 写「gaps 20 条」，实际 21 条（那是我的笔误，
不需要改机器块；你只在 `report-r6.md` 里记一句）。

## 授权与范围

只改：`src/codist/arch_clock.py`、`tests/test_arch_v4_gates.py`（或新增
`tests/test_arch_clock_closure.py`）、`arch/clock-allowlist.json`（如确需按行拆条目）、
`dispatch/C4/**`。不改 `ARCH-0001.md` 的机器块（gaps 条数是 21，保持原样）。
不注册、不签字、不 rebuild、不跑全量套件、不起 codex。

## 修法

### 1）包初始化纳入闭包

- 闭包遍历时，对每个已命中的模块路径，把它的**各级父包的 `__init__.py`** 一起纳入扫描集合
  （`src/codist/__init__.py`、`src/codist/<pkg>/__init__.py`）；文件不存在就跳过（不是每个目录都有）。
- 测试：在临时根把 `src/codist/__init__.py` 写成含 `date.today()`（且不在允许清单）→ `arch check` 退 2、
  报 `E_ARCH_CLOCK_READ`；把它登记进允许清单（path+line+owner+due+reason）→ 退 0。
- 证据：`run/05-clock-scan.out` 里要能看出闭包包含 `src/codist/__init__.py`。

### 2）同一行的多次调用

- 允许清单条目**一条只放行一次命中**：按 `(path, line)` 统计实际命中次数与清单条目数，
  实际次数 > 条目数 → `E_ARCH_CLOCK_READ`（message 写「同一行第 N 次调用，未登记」）。
- 保持向后兼容：现有 11 条都是「一行一次」，改完仍全部放行。
- 测试成对：`drawing_task.py:61` 单次 → 0；同一行写两次 → 退 2 且 path 指该行。

## 证据（覆盖旧文件）

- `run/05-clock-scan.out`：闭包含 `__init__.py`；`__init__.py` 新调用被拒；单次放行 / 同行双次被拒；
  过期、缺文件、清单外新行命中各一例。
- `run/02-gate-probes.out`：全部重跑（既有 49 + 推进门 + 本轮两条）。
- `run/03-arch-check-after.out`：`arch check` 0、`--placeholder` 只 `E_PLACEHOLDER_MISSING`。
- `run/04-target-tests.out`：r5 的 24 个模块 + 你新增的时钟闭包测试模块，全部 OK。

## 收据

- `dispatch/C4/receipt.md`：时钟门两行补上「闭包含包初始化」「一条例外只放行一次」；
- `dispatch/C4/report-r6.md`：`STATUS: done|blocked`、退出码、新 `arch_hash`、字节数/sha256、
  闭包模块数、允许清单条数；并记一句「review-task-r3 的 gaps 20 是督导笔误，实际 21，机器块未改」。
