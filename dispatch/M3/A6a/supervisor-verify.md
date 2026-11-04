# A6a 督导复核（含 A6a-fix）

- 时间：2026-11-05T05:0x–05:3x（Asia/Shanghai）
- 轮次：A6a（`E_ENTRY_RELABELED` 扩到同 CLI 不同子命令）+ A6a-fix
- 施工会话：A6a `session-514df7b1-5fe7-47f0-9ce4-2d9afec6cb2d`；A6a-fix `session-af688646-0bbe-499d-876e-56cce5bcd137`

## 过程说明

A6a 施工会话完成了代码与 9 图影响清单，但**没有产出 codex.md**；督导补跑 codex（`dispatch/M3/A6a/codex.md`）得到
**P0=0 / P1=1 / P2=3**，P1 是“裸命令被当 CLI 模块”。按流程派 A6a-fix 修复；修复过程中复审又抓到一条
P1（handover 按 basename 误豁免），一并修掉。

## 复核

| 命令 | 结果 |
|---|---|
| `py -m unittest discover -s tests -t .` | **Ran 1423 tests / OK**，exit 0（113.422s；`dispatch/M3/A6a-fix/fullsuite.supervisor.log`） |
| 9 图 `drawing audit` | 全 exit 0 / 0 findings |
| 9 图 `drawing check --stage list` | 全 exit 0 / `pass` |
| A6a-fix codex（`dispatch/M3/A6a/codex-fix.md`） | **P0=0 / P1=0 / P2=0**，无未处置阻断项 |
| `git status` | 只有 A6a/A6a-fix 预期文件；无 `drawings/**`、`prd/**`、`reqdiscuss/**`、`arch/**`、账本改动 |

## 关键结论

- 家族判据：只对显式 `{python} -m <module>` 建索引；模块根相同即同族；保留 ref / 本图声明模块 / handover 接收 / 本图 wiring / 同图内五类豁免。
- 9 图零命中；22 条同族近失全部有豁免；`DRW-0004/EP-05` 仅靠“声明模块”豁免，已记录。
- P1 修复：`_cli_module_of` 只认显式 `{python} -m`；`_relabel_family_index` 用完整模块名；handover 用 `path_prefix` 映射后的完整模块名精确匹配。
- P2 修复：fix 文案补 handover 出路；malformed ref/handover/wiring 负例；报告附 9 图逐图 JSON。

## 结论

A6a + A6a-fix 通过督导复核，可提交；随后做 A6b（三图 `@6` + ARCH pin + ref rev28 + T03/expected + M1/M2 重收口）。
