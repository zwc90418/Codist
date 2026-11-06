P0: 0  
P1: 4  
P2: 1  
结论: CHANGES

[P1-1] [src/codist/closure.py:399](/F:/codist/src/codist/closure.py:399) — **绝对路径命中隔离后仍指向真实夹具。** `_run_command` 只切换 cwd，传给子进程的绝对 `--root` 和图纸路径完全不变。不写盘 mock 已确认：`isolated=True`，但 argv 仍包含原工作树路径，因此执行成功时仍会写真实账本/产物。`test_scope_change_absolute` 只断言分类结果，未覆盖执行目标。建议由督导先协调“不改 argv”的派工限制，再将执行路径映射到副本，或明确拒绝无法安全隔离的命令；增加执行层原夹具不变断言。

[P1-2] [src/codist/drawing_task.py:92](/F:/codist/src/codist/drawing_task.py:92) — **测试模块绕过 help/version 拒绝。** 实测 `{python} -m unittest --help`、`{python} -m pytest --version` 均返回允许；这些命令无需执行断言即可成功退出，直接绕过 `#39`。建议在测试模块放行之前统一检查禁用参数，并补上两类命令经 `check_task_contracts` 产生正确 code/path 的反例。

[P1-3] [src/codist/run_debt.py:110](/F:/codist/src/codist/run_debt.py:110) — **债务文件未实现约定的严格拒绝。** 内存探针确认：重复 JSON `due` 键、顶层未知字段，以及相同豁免身份仅修改 `expected` 的重复条目，都得到空 findings 并产生 advisory。重复 `due` 还可用后值覆盖已过期日期。原因是普通 `json.loads` 吞掉重复成员、顶层未检查未知字段、182 行去重身份与豁免身份不一致。建议拒绝重复 JSON 成员、闭集校验顶层字段，并按 `(drawing, rev, task, run, cmd)` 去重，统一报可定位的 `E_RUN_DEBT_MALFORMED`。

[P1-4] [docs/capability-baseline.json:1755](/F:/codist/docs/capability-baseline.json:1755) — **不接受此次基线扩张：它实际绕过新增能力认领门禁。** 实测三个新码在 `repo_capability_claims` 中均不存在；不将它们加入冻结基线时，全部报 `E_DELIVERABLE_NO_REQ`。同步修改冻结摘要只能让测试通过，不能证明真实认领。建议保留原冻结基线和摘要，由督导解决已注册认领缺口；库存测试应核对“冻结存量＋真实认领的新增”，不能把新增直接转成豁免存量。该问题不仅是超出允许改动清单。

[P2-1] [tests/test_run_debt.py:245](/F:/codist/tests/test_run_debt.py:245) — **两个 advisory 集成测试仍依赖墙钟。** `CliAdvisoryTest` 调用 `drawing.main/check_file` 时没有固定日期，却要求截止于 `2026-12-31` 的豁免生效；从次日起会因正确的到期行为失败。建议在这两个测试中固定 `drawing_task` 使用的日期，保留 `ExpiryTest` 单独验证当天与次日边界。

核验说明：独立只读复跑了 13 图 list，全部通过；20 条判据测试及 16 条码表/基线测试通过。`--json` 的 stdout 可解析为单个数组，advisory 正确进入 stderr，此取舍接受。严格要求 `sys.executable` 符合派工 §1 的明确范围，不另列缺陷，但不能宣称覆盖其他解释器写法。

三份 158 文件哈希清单完全一致，且逐项匹配当前文件；账本仍为 174 行，与 HEAD 内容一致，seq165 摘要匹配。日志记载全量 2094 OK、DRW-0014 full 成功；本次未重跑会写盘的检查。两份 closure JSON 完全相同符合确定性输出，不能据此认定复制，也不足以独立证明执行了两次。