P0=0 / P1=0 / P2=0

1. `[P0/P1/P2] src/codist/drawing_selfproof.py:1117-1150,1125-1142,1235-1244` 家族键严格要求显式 `{python} -m` 且模块名精确相同，并排除同图入口；未发现 P0/P1 级过宽、过窄或绕过 → 无需修改。

2. `[P0/P1/P2] src/codist/drawing_selfproof.py:557-567,1153-1172,1222-1234；docs/DRAWING-CODES.md:173` 五类豁免均有精确匹配，malformed `ref`、handover、wiring 的反例测试也覆盖 → 无需修改。

3. `[P0/P1/P2] tests/test_entry_relabel.py:327-376,486-581；dispatch/M3/A6a/report.md:99-107` 仅有一处旧期望随 A6a 契约扩展改为“应报”，断言仍严格；未见删断言或放宽检查造成假绿 → 保留并注明这是契约变更。

4. `[P0/P1/P2] dispatch/M3/A6a/report.md:42-90；tests/test_entry_relabel.py:327-377` 九图清单、22 条豁免近失及 `--help`/`--stdout`/`--write` 边界均有对应证据；DRW-0005/0009 的 `@4` 按 `@5` 体检已明确标注 → 结论可信，无需修改。

未发现未处置 P0/P1