# A6a 督导短简报 codex 评审（P0=0 / P1=1 / P2=3）

> 来源：督导在 A6a 期间用 `dispatch/M3/A6a/codex-task-short.md`（“只读下面这些文件、只回答 4 个问题”的短简报）跑的只读评审。原始输出：`dispatch/M3/A6a/codex-run.log`；下面是最后一条评审消息的逐字摘录。A6a-fix 轮（`dispatch/M3/A6a-fix/prompt.md`）按这份评审派工；本目录的 `codex.md` 是同一轮用长简报 `codex-task.md` 跑出的另一份评审，两份都保留了。

P0=0 / P1=1 / P2=3

1. `[P1] src/codist/drawing_selfproof.py:1208-1236` `_cli_module_of`/`_relabel_family_index` 未要求命令确实以 `{python} -m` 开头，裸可执行命令也会按首 token 归入 CLI 家族，可能误报。→ 仅对显式 `{python} -m <module>` 建立家族索引，并补裸命令回归测试。

2. `[P2] src/codist/drawing_selfproof.py:1301-1324; src/codist/drawing_codes.py:249-253` 有效样例未见 P0/P1 假豁免；但该检查器对任意匹配的 handover、`from` wiring 或字典形 `ref` 直接放行本码，且 fix 文案漏写 handover 这条合法出路。→ 增加 malformed 豁免负例，并在 fix 中补 `handover.to_drawing=本图`。

3. `[P2] tests/test_entry_relabel.py:287-295; dispatch/M3/A6a/report.md:81-89` 只看到一条旧期望按新契约改写，未见删断言或放宽检查；但测试未覆盖上述裸命令和 malformed 豁免，存在假绿缺口。→ 补这两组反例。

4. `[P2] dispatch/M3/A6a/report.md:30-75` 9 图零命中与清单一致，`--help`、`--stdout`、`--write` 边界均列为声明/接收/wiring 豁免，未见误判；但报告只有汇总，没有可复核的原始 findings/登记快照。→ 附逐图 JSON 输出或登记快照。

阻断项：非 `{python} -m` 命令可能被误归入家族，需修正后再关闭 A6a。
