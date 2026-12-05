**F6 已闭环；在本轮改动范围内未发现回归。** `src/codist/drawing_prd.py:120` 先判断 `hash` 键是否存在，再校验其值。显式传入 `7`、`""`、`None` 或纯空白字符串都会直接返回 `None`，不会进入回退。该校验位于版本分支之前，对 `pin["rev"] < curr_rev` 和 `pin["rev"] == curr_rev` 均生效。

合法旧版 pin 省略 `hash` 时仍使用该版本的注册摘要；上一版图纸没有 `prd` 时仍回退到最新的已注册旧版 PRD。`tests/test_alignment_flow.py:1828` 对无 pin 回退选中 rev2 有明确断言，对非法旧版 pin 同时断言返回 `None` 和产生 `E_ALIGN_RETIRE_REQUIRED`。等版本情形由静态控制流确认，本段测试未直接覆盖。

本轮仅审查所给片段，未调用工具或运行测试。其余 9 项沿用 r1 闭环结论，Q2 不计缺陷，无新增 advisory。

P0=0 P1=0 P2=0 P3=0  
CONCLUSION: pass