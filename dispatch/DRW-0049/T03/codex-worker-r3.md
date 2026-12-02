rev19 已完成。仅修改了 `tests/test_m10_ratchet_config.py:89` 的目标用例，用 `assertRaises` 捕获异常并逐例断言 `.code`：

- `{"arch": null}` → `E_TYPE_MISMATCH`
- `{"arch": []}` → `E_TYPE_MISMATCH`
- `{"other": {}}` → `E_FIELD_OUT_OF_RANGE`

三例实测均符合预期，深校验回调异常原样上抛的 `assertIs` 保留。五条指定命令均实跑并退出 `0`。已覆盖 `dispatch/DRW-0049/T03/report.md:1`，首行为 `STATUS: done`。