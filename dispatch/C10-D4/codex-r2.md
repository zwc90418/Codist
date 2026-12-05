P2 `check` 和 `confirm` 丢失了 r1 的字符串类型校验。传入带时区的 `datetime` 时，r1 会在 `_review_debt_gate` 前抛出 `ValueError`，r2 却会进入门禁。传入 `now=0` 时，r2 会抛出 `AttributeError`。现有 6 项时钟测试均使用字符串，未覆盖这处回归。应在两个入口恢复类型校验，并断言非字符串输入触发 `ValueError` 且门禁未被调用。见 `src/codist/closure.py:1003`、`src/codist/closure.py:1098`。

REVIEW: block