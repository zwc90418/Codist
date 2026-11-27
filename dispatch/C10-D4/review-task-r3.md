# C10-D4 只读评审（r3，增量）

仓库根 `F:\codist`。r2 被本轮评审判 P2（丢失字符串类型校验：`datetime` 会进门禁、`0` 抛
`AttributeError`）。r3 恢复了类型校验，并用两处**纯格式重排**把行数保持回棘轮基线
**1208 行**。**只读**：不改文件、不跑全量、不写 Git。

## 相对 r2 的增量（只看这些）

- `check` / `confirm` 在 `today = arch_impact.verdict_day(now, None)` 之前各加：
  ```
  if not isinstance(now, str):
      raise ValueError("closure 的 now 必须是带时区的 ISO-8601 字符串")
  ```
- 为抵消 +4 行：
  - `_review_debt_gate` 里的 `print(` 由 5 行重排为 2 行（输出逐字不变）；
  - `_review_debt_gate` 与 `check` 之间的 3 个空行减为 2 个。
- `tests/test_closure_clock.py`：`INVALID_CLOCKS` 增加 aware `datetime` 与整数 `0`，
  两个“before gate”测试改为遍历三种非法时钟，仍断言 `_review_debt_gate` 未被调用、事件数不变。

用 `git diff src/codist/closure.py` 与直接读测试文件核对；行数应为
`len(Path('src/codist/closure.py').read_text(encoding='utf-8').splitlines()) == 1208`。

## 要挑的问题

1. **类型校验**：三种非法输入（naive 字符串、aware datetime、整数 0）是否都在门禁之前抛
   `ValueError`？错误文案是否仍满足测试的 `"时区"` 匹配？`now=None` 是否也走同一路径？
2. **等价性**：除了类型校验，r2 → r3 是否有任何语义变化（日期换算、门禁顺序、异常类型）？
   `print` 重排是否逐字保持输出（含换行/空格）？
3. **行数**：是否恰好 1208；有没有为了压行数删掉必要逻辑（只允许格式重排）？
4. **测试强度**：`INVALID_CLOCKS` 覆盖是否有效？`patch.object` + `assert_not_called`
   是否真的证明“门禁未被调用”？有没有断言被弱化？
5. **门禁**：`python -m codist.arch check arch/ARCH-0001.md` 是否退 0 且无
   `E_ARCH_RATCHET_GROWTH`；`tests.test_m5_gates` 是否 5 项 OK。

## 结论

只输出 P0/P1/P2 或 `REVIEW: pass`；最后一行必须是 `REVIEW: pass` 或 `REVIEW: block`。
