# 独立只读评审（第二轮）：DRW-0003 / T05

第一轮：P1（推导失败返回空集）、P2（`manual_ac_ids` 不校验 milestone 格式）、P2（收据行数不准）。

已修：
1. `manual_ac_ids` 开头调 `manual_path(milestone)` 校验；REQ 的 `acceptance[]` 缺失/空、引用非字符串、
   AC 的 `verify` 缺失或非对象、推导结果为空，一律 `ValueError`；新增 5 条负例
   （`test_missing_verify_raises` / `test_missing_acceptance_raises` /
   `test_non_string_acceptance_ref_raises` / `test_invalid_milestone_raises` / tiny root 正例）。
2. 收据行数已改为实际 `checklist.py: 478`、`test_manual_milestone.py: 227`。
3. `DRW-0003` 升 rev8（seq 80），`ratchet_exceptions` 加 `src/codist/checklist.py:478`。

请核对：空集/缺 verify/缺 acceptance/非字符串/非法 milestone 是否都抛；M1 兼容与 M2 六条是否仍成立；
行数与 rev8 例外是否一致；有没有新 P0/P1。
输出 P0/P1/P2 + `文件:行` + 最后一句 **能收** 或 **不能收**。
