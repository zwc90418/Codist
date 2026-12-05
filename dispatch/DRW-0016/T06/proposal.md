propose(fix-only) —— 图纸侧三处需要督导改口径，代码与退出条件本身已绿（见 `result.md` / `receipt.md`）

理由：

1. **EP-07 的 e2e 与「过期判定必须注入时钟」互相矛盾**。EP-07 写作
   `{python} -m codist.impact status --root tests/fixtures/audit/grant-channel`（无 `--now`），
   期望 0。没有时钟就无法判过期，实现按 fail-closed 报 `E_IMPACT_GRANT_SHAPE`（并因夹具
   只有授权文件、没有账本先报 `E_IMPACT_MISSING`），该命令必然退 2。要么给 EP-07 补
   `--now <ISO>` 并给夹具补可判定账本，要么把这条 e2e 换成 `{python} -m unittest
   tests.test_audit_impact_channel`（已退 0，W-15 也指向它）。
2. **X-01 的措辞与既有回归测试冲突**。X-01 要求「同一状态下 `milestone_close` 仍报 hold」，
   但 `tests/test_milestone_hold.py::ChannelFourTest::test_grant_opens_only_the_authorized_milestone`
   锁的是「授权 M1 → close M1 放行、close M9 挡」。T06 沿用既有语义（授权按里程碑放行
   该里程碑的 confirm + close），未改那条测试；范围不覆盖的里程碑 close 仍挡。
3. **created 少一个路径**。图纸 T06 的 `created` 只列 `tests/test_audit_impact_channel.py`，
   但用户要求的 `discover -p "test_arch_impact*.py"` 只能按文件名匹配，我加了 9 行别名
   `tests/test_arch_impact_channel.py`（同一批用例）。请把该路径补进 `created`，或指示
   改成单文件并调整退出条件口径。

需要的决定：以上三条各选「改图纸」还是「维持现状并记录为已知偏差」。在决定前不需要
再改 `src/` 或 `tests/`；当前 T06 的退出条件 4/4 exit 0，回归面 53/84/38 全绿。
