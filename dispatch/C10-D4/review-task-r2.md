# C10-D4 只读评审（r2，增量）

仓库根 `F:\codist`。上一轮 r1 已 `REVIEW: pass`；本轮 r2 只做一件事：把 `src/codist/closure.py`
从 1222 行压回棘轮基线 **1208 行**（首轮全量在 `tests.test_m5_gates` 报
`E_ARCH_RATCHET_GROWTH closure.py 1208→1222`）。**只读**：不改文件、不跑全量、不写 Git。

## 相对 r1 的增量（只看这些）

- 删除 `_verdict_day` 包装函数与两处新增 docstring / `--now` help 的第二行；
- `check`/`confirm` 改为在函数顶部直接 `today = arch_impact.verdict_day(now, None)`
  （仍在 `_review_debt_gate` 之前），`_collect(..., today=today)`；
- `from datetime import date`（去掉 `datetime`）；
- `tests/test_closure_clock.py` 未改。

用 `git diff src/codist/closure.py` 核对。行数应以
`len(Path('src/codist/closure.py').read_text(encoding='utf-8').splitlines()) == 1208` 为准。

## 要挑的问题

1. **语义等价**：删掉包装后，naive/空串/非法时间是否仍在 `_review_debt_gate` 之前抛
   `ValueError`？错误文案是否仍能让 `tests/test_closure_clock.py` 的 `"时区"` 断言成立？
2. **本地日历日**：`arch_impact.verdict_day(now, None)` 与 r1 的 `_verdict_day` 是否完全等价
   （无 UTC/本地漂移、无额外吞异常）？
3. **行数**：是否真的 1208（不是 1209）；有没有为了压行数删掉必要逻辑或注释以外的内容？
4. **测试有效性**：r1 的 6 项测试是否仍全部通过、断言没被弱化？特别看
   `test_check_rejects_naive_clock_before_gate_without_writing` 的 patch 语义是否仍成立。
5. **门禁**：`python -m codist.arch check arch/ARCH-0001.md` 是否退 0 且没有
   `E_ARCH_RATCHET_GROWTH`；`tests.test_m5_gates` 是否 5 项 OK。

## 结论

只输出 P0/P1/P2 或 `REVIEW: pass`；最后一行必须是 `REVIEW: pass` 或 `REVIEW: block`。
