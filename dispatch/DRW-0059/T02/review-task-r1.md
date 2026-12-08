# DRW-0059/T02 独立评审（当前工作树）

你是独立只读 reviewer。只读评审，不改仓库，不跑测试套件，不写 Git。

## 背景

- 图纸：`drawings/DRW-0059.md` rev2，T02 / REQ-204 / AC-230。
- 合同：`dispatch/DRW-0059/T02/prompt.md`。
- worker：`dispatch/DRW-0059/T02/report.md`，状态 blocked，提案 continue；其宿主自评 `review-result-1.json` 为 aborted，不能当评审。
- 督导已在真实宿主复跑 C-04/C-05/C-06，三条均 exit 0，证据在 `dispatch/DRW-0059/T02/run/supervisor-C-*.out`。
- 当前工作树在首轮清单后有过改动，旧 `code-bundle.json` 已 stale；本次直接评审当前文件，不把旧清单当有效输入。

## 评审输入

- `src/codist/supervisor_resume.py`
- `src/codist/supervisor_wake.py`
- `src/codist/supervisor_authority.py`
- `tests/test_supervisor_resume.py`
- `dispatch/DRW-0059/T02/run/supervisor-C-*.out`
- worker 证据目录 `run/workers/b59914c20ee940ebb283a7e00ae52bd3/` 下的 `resume-fake-temp.out`、`mutations-fake-temp.out`、`regression-*.out`

## 必查判据

1. 六维终态坐标是否完整绑定 dispatch_id/run_id/ended_seq/drawing_id/revision/task_id；错任务、错图版、错派发、错运行、错结束序号是否都不能放行。
2. 无匹配裁决、拒绝裁决是否继续暂停且零新派工；获准后是否只产生一个新 dispatch_id；重复请求、冷启动、后继中断/对账是否幂等。
3. 旧 `dispatch.ended` 是否逐字节不变；是否不新增事件类型、任务状态或队列 schema。
4. `supervisor_wake` 的 `_tick/_settle/_terminal/_finish_terminal` 改动是否保持既有语义；`terminal_signal_history` 过滤 proposal.raised 的范围是否过宽或泄漏风险信号。
5. `supervisor_authority` 的 `terminal_resume` 动作是否只允许 supervisor；租约、锁、证据、幂等与坐标复核是否都在写入前完成；通用 adjudication 路径是否被改变。
6. 测试是否真实覆盖 AC-230 c1/c2/c3，是否使用真实账本与假 worker；是否有 skip/expectedFailure/弱化断言。
7. 范围问题：合同写“其它文件不得因本任务增长”，但 worker 改了 `supervisor_authority.py`。请判断该改动是否为实现 AC-230 所必需、是否有更小的合规落点；同时检查它是否保持 400 行与既有行为。督导会据此裁定 scope，不需要 reviewer 代替签字。
8. 行数：`supervisor_resume.py` 208、`supervisor_wake.py` 400、`supervisor_authority.py` 400、测试 149；是否满足图纸/合同。

## 输出

写 `dispatch/DRW-0059/T02/astra-r1.md`，首行 `PASS` 或 `FAIL`，逐条列 P0/P1/P2/P3。每条 finding 给 `file:line`、可复现理由与最小修法。不要只复述 worker 结论。
