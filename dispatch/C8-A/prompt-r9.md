# C8-A r9：`drawing_codes.py` 超过棘轮审批上限（812 > 808）

r8 的报告写「源码与文档……均零增长」，实际 `arch check` 报：

```
E_ARCH_RATCHET_GROWTH /ratchet/src/codist/drawing_codes.py: 从 768 增到 812，无足额增长审批
```

原因：r8 新增了 `E_ARCH_CLOCK_STRUCTURE` 条目、改了 `terminal_rows()` 并加了历史收据行，净增 4 行；该文件登记 `lines: 768`、审批上限 808。

要求（只动 `src/codist/drawing_codes.py`，不许动 `arch/ratchet.json`）：
- 把文件压回 **≤808 行**，行为不变：`E_ARCH_CLOCK_STRUCTURE` 与 `E_ARCH_RATCHET_OVERDUE` 的 `terminal_rows()` 投影、`KNOWN_REJECT_CODES` 的组成、文档投影测试全部保持。
- 建议方向：`terminal_rows()` 写紧凑（字典推导 + 一行 `rows[...] = {...}`），`E_ARCH_CLOCK_STRUCTURE` 条目压成两三行；不要为了行数删语义或删注释里的关键合同。
- 复跑并贴出：`& $py -m codist.arch check arch/ARCH-0001.md` 的 `E_ARCH_RATCHET_GROWTH` **消失**（其余 4 条临时红仍在，那是已知的）；`& $py -m unittest tests.test_drawing_codes_have_fix tests.test_arch_progression tests.test_m5c_rules tests.test_arch_cli_json -q` 全绿。

硬规矩同 r8。报告 `dispatch/C8-A/report-r9.md`，首行 `STATUS: done|blocked`，写明改后行数与 `arch check` 的 finding 差异。
