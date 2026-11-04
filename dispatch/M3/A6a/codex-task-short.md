# codex review (short)：A6a E_ENTRY_RELABELED family

只读评审，不修改文件、不写账本、不写 Git。不要跑全量测试，不要反复探索；只读下面这些文件，回答 P0/P1/P2。

必看：
- `src/codist/drawing_selfproof.py`（`check_entrypoint_relabels` / `_relabel_family_index` / `_module_declared`）
- `src/codist/drawing_codes.py`（`E_ENTRY_RELABELED` 的 fix）
- `tests/test_entry_relabel.py`（38 条）
- `docs/DRAWING-CODES.md` §8.16
- `dispatch/M3/A6a/report.md`（结论与 9 图影响清单）

只回答 4 个问题，每条 1–3 句：
1. 家族判据（模块根相同）有没有 P0/P1 级过宽/过窄或绕过？
2. 五类豁免（ref / 本图声明模块 / handover 接收 / 本图 wiring / 同图内）有没有假豁免？
3. 测试有没有靠改旧期望、删断言、放宽检查过关？有没有 P0/P1 级假绿？
4. 9 图“0 命中”的结论是否可信？有没有边界形态（`--help`/`--stdout`/`--write`）被误判？

输出：第一行 `P0=n / P1=n / P2=n`；然后逐条 `[P0/P1/P2] 文件:行 问题 → 建议`；最后写“未发现未处置 P0/P1”或列出阻断项。不要复述背景，不要给不可执行建议。
