P0=0 / P1=1 / P2=0

1. 家族判据按显式 `{python} -m <module>` 精确匹配模块名，未发现 P0/P1 级过宽、过窄或绕过。

2. `[P1] src/codist/drawing_selfproof.py:1317-1337`：handover 豁免只比较模块 basename；对 `codist.demo` 的移交可误豁免 `other.demo`，绕过换属主判定 → 按完整规范化模块名与 handover 的模块声明建立精确映射，并补 basename 冲突回归测试。

3. 未发现靠删断言或放宽检查造成假绿；唯一改写的旧期望在 `dispatch/M3/A6a/report.md:87`，与本轮明确扩展家族契约一致，新增反例覆盖了 `--help`、`--stdout`、`--write`。

4. 9 图零命中结论与报告中的逐图表和近失清单一致；`--help`/`--stdout`/`--write` 均按同模块家族处理，未发现边界形态被当作天然豁免。

阻断项：handover basename 匹配造成的 P1 误豁免。