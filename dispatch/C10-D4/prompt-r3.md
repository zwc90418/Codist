# C10-D4 r3：恢复字符串类型校验，同时保持 closure.py = 1208 行

## 0. 背景

r2 已把 `src/codist/closure.py` 压回 1208 行（棘轮基线），但外层 astra 复审判 P2：

> `check`/`confirm` 丢失了 r1 的字符串类型校验。传入带时区的 `datetime` 时 r2 会进入门禁；
> 传入 `now=0` 时会抛 `AttributeError` 而不是 `ValueError`。见 `closure.py:1003`、`closure.py:1098`。

要求：两个入口恢复 `isinstance(now, str)` 校验（非字符串 → `ValueError`，且在门禁之前），
**同时 `src/codist/closure.py` 仍必须是 1208 行**（`splitlines()` 计数，不许超过）。

## 1. 精确改法

### 1.1 两个入口（各 +2 行）

在 `check` 的 `today = arch_impact.verdict_day(now, None)` 之前、`confirm` 的同名行之前，各加：

```python
    if not isinstance(now, str):
        raise ValueError("closure 的 now 必须是带时区的 ISO-8601 字符串")
```

这样 `datetime` 与 `0` 都在 `_review_debt_gate` 之前抛 `ValueError`。

### 1.2 抵掉多出的 4 行（只动格式，不改语义）

1. 把 `_review_debt_gate` 里现有的 5 行 `print(` 调用重排为 2 行（输出逐字不变）：
   ```python
               print("fix: 按 codist/p2-debt@1 修：items[] 每条带 "
                     "id/severity/status/owner/due/artifact/summary", file=sys.stderr)
   ```
   省 3 行。
2. 把 `_review_debt_gate` 与 `check` 之间现有的 **3 个空行**减为 2 个（PEP8 本来就要求 2 个）。
   省 1 行。

合计 +4 −3 −1 = 0：最终必须恰好 **1208** 行。

### 1.3 测试（允许改 `tests/test_closure_clock.py`）

- 在 `test_check_rejects_naive_clock_before_gate_without_writing` 与 confirm 的对应测试里，
  除 naive 字符串外，再覆盖 **aware `datetime`** 与 **整数 `0`**：都抛 `ValueError`，且
  `_review_debt_gate` 未被调用（沿用现有 `patch.object` + `assert_not_called`）。
- 现有 6 项断言不要弱化；新增项可并入现有测试方法，避免文件膨胀过多。

## 2. 验证（落 `dispatch/C10-D4/run/NN-*.out`）

1. `17-linecount.out`：`len(Path('src/codist/closure.py').read_text(encoding='utf-8').splitlines())`
   → **1208**（不是 1209/1210）。
2. `18-arch-check.out`：`{python} -m codist.arch check arch/ARCH-0001.md` → 退出 0，
   无 `E_ARCH_RATCHET_GROWTH`（5 条 W_RATCHET_APPROVED + 1 条 W_BUDGET 是既有噪声）。
3. `19-m5-gates.out`：`{python} -m unittest tests.test_m5_gates -v` → OK。
4. `20-closure-tests.out`：
   `{python} -m unittest tests.test_closure_clock tests.test_closure_idempotent tests.test_closure_isolation tests.test_milestone_close -v`
   → OK。
5. `21-cli-naive.out`：`check --milestone M7 --now "2026-11-18T20:00:00"` → 退 3。
6. `22-type-guard.out`：临时根上直接调用 `closure.check("M1", root, now=0)` 与
   `now=datetime.now(timezone.utc)`，记录 `ValueError` 与门禁未被调用（可用 patch 证明）。
7. `23-diff.out`：`git status --short`（只应有 `M src/codist/closure.py` 与
   `M tests/test_closure_clock.py`）与 `git diff --stat`。

## 3. 交付

- 更新 `dispatch/C10-D4/report.md`：加“r3：恢复类型校验 + 行数仍 1208”，列出证据与
  `STATUS: done`。
- 不写 Git；不跑整仓 `discover`；不嵌套 codex；不碰 `arch/ratchet.json`、`arch/`、其它文件。
