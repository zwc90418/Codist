P0=0 / P1=0 / P2=0

未发现未处置 P0/P1。

- `[P1] src/codist/drawing_arch_pin.py:71-83,154-163` `_event_hashes` 对每条匹配事件强制校验 64 位小写字符串；缺失、非字符串、非法格式或多 hash 均返回 `E_ARCH_PIN_HASH`。正常三方一致路径仍放行（`tests/test_drawing_arch_pin.py:144-149`）。→ 无需修改
- `[P2] src/codist/ownership.py:992-1043` `write_owners` 已移除 `merge` 参数，读取现有表后按 `path` 覆盖并只增不减；生产调用点仅为 `src/codist/drawing.py:854`，无可执行的 `merge` 引用或其他直接写入路径。→ 无需修改
- `[P1] src/codist/drawing_checks.py:87-92; src/codist/drawing_audit.py:58-63,110-136` `@6` pin 门接入正常，`@5` 仍跳过 pin，stale 仍产生 `E_ARCH_STALE`。→ 无需修改
- `[P1] src/codist/ownership.py:980-1004` `check_registration` 继续使用注册表图号参与 handover 判定。→ 无需修改
- `[P2] 边界` 指定的 `drawings/**`、`prd/**`、`reqdiscuss/**`、`arch/ARCH-0001.md`、`ledger/**` 过滤状态与差异均无输出；未运行测试、未修改文件或 Git。→ 无需修改