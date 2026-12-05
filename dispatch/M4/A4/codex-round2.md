P0=0 P1=0 P2=0

- **W-12/W-33 已修复**：两处均使用真实 `drawing check --stage list` 坏图命令，`expect_exit: 2`，且 `negative_case` 分别对应结构拒绝及 finding/code/fix。见 [候选图纸:748](F:/codist/dispatch/M4/A4/DRW-0014.candidate.md:748)、[候选图纸:1042](F:/codist/dispatch/M4/A4/DRW-0014.candidate.md:1042)。现有夹具测试也断言同一坏图返回 2 并产生 `E_DELIVERABLE_NO_REQ`：[test_code_capability_trace.py:257](F:/codist/tests/test_code_capability_trace.py:257)。

- **ceilings 足够**：候选值为 `file_lines=2000 / method_lines=220 / type_members=20`，见 [候选图纸:153](F:/codist/dispatch/M4/A4/DRW-0014.candidate.md:153)。已记录的实测最大函数为 205 行、文件为 1848 行；当前 `drawing.py` 行数也确为 1848。`measure_ceilings.py` 只测函数和文件，不测 `type_members`。本环境执行 `py -3` 失败（无已安装 Python），未能现场重跑。

- **其他一致性**：按 `drawing_hash` 规则重算值为 `16f0e1f93447ecc9579ea9bbad3e6e34c1e55f912e02494cc2d8d9210bb7d9c6`，与 confirmation 一致：[候选图纸:1110](F:/codist/dispatch/M4/A4/DRW-0014.candidate.md:1110)。AC 集合仍为 17 条、REQ 集合仍为 12 条。带注册占位的复演日志显示除 `E_DECISION_MISSING /prd` 外无 finding，12 张存量图均通过；该阻塞由 [blocked.md](F:/codist/dispatch/M4/A4/blocked.md:37) 记录。当前工作区直接运行额外出现的 `E_PLACEHOLDER_MISSING` 只是未复制注册占位文件造成的环境前置缺失。

blocked-confirmed