# DRW-0059/T02 独立复审 r2（当前工作树）

你是独立只读 reviewer。只读评审，不改仓库，不跑测试套件，不写 Git。

## 背景与评审对象

- 图纸：`drawings/DRW-0059.md` rev2，T02 / REQ-204 / AC-230。
- 原合同：`dispatch/DRW-0059/T02/prompt.md`；督导修复指导：`dispatch/DRW-0059/T02/task_guidance.md`。
- 本轮真实派工：dispatch `D-c73b73e5e6e6459e8186b582e499e3e9`，run `bb87fbf925b84cc3b4aae284a876a942`，`dispatch.ended seq=1719`，终态 `propose_pending`。
- worker 报告：`dispatch/DRW-0059/T02/report.md`。本轮宿主复审 `review-result-1.json` 为 `aborted / host review session closed`，不是有效评审。
- 上轮独立评审：`dispatch/DRW-0059/T02/astra-r1.md`，FAIL 4 P1 + 1 P2。本次直接评审当前工作树，不把旧 bundle 或 aborted 自评当依据。

## 必查：上轮五项是否真正修复

1. **P1-1 事实来源与信封证据**：请求显式 task/drawing、started.run_id、ended 信封路径/摘要是否在生成键前或写入前一致；写入口是否要求证据路径与 SHA-256 同时匹配 ended.excerpt；是否还应核对信封内容中的 dispatch_id/run_id。
2. **P1-2 独立申请**：同轮 continue + repair 两条不同 ID 是否仍保持暂停且零派工；单申请正例、后续申请、未关闭 risk note 是否保留；过滤规则是否可能漏掉或误消费申请。
3. **P1-3 图纸抢占归还**：其它图完整抢占/归还是否允许；原图换版、关闭重开、任务重新激活、抢占未完成是否仍失败；preemptors 与当前任务激活的折叠是否严密。
4. **P1-4 pending 恢复**：pending 已写未落账时若已有冲突拒绝，重试是否在双锁内用当前事件重验并拒绝补写；已落账原事件是否仍幂等重放；证据哈希在锁外计算是否构成竞态。
5. **P2 普通 ID**：`terminal:manual` 是否恢复普通行为；实际六维终态键是否仍只能走 terminal_resume。

## 必查：合同与回归

- AC-230 c1/c2/c3 是否仍由真实账本和假 worker 覆盖；旧 `dispatch.ended` 原始字节、新 dispatch_id/run_id、至多一次后继派工是否仍锁定。
- 不新增事件类型、任务状态或队列 schema；不改变 review.waived/closure 语义。
- `supervisor_wake.py` 全文件 ≤400 且相对 HEAD 净增 0；`supervisor_authority.py`、`supervisor.py` 各 400 行且净增 0；`supervisor_resume.py` ≤400；测试无 skip/expectedFailure/弱化断言。
- 督导已批准的 scope：`supervisor_authority.py` 与 `supervisor.py` 均为实现/恢复所需的最小等量替换；检查是否超出该范围或提前实现 T03。
- 对照 worker 证据 `run/workers/bb87fbf925b84cc3b4aae284a876a942/findings-green.out`、`findings-red.out`、`mutation-C-*.out`、`regression-delta.out`，判断红→绿证据是否支持结论；不得只复述 worker。

## 输入文件

- `src/codist/supervisor_resume.py`
- `src/codist/supervisor_wake.py`
- `src/codist/supervisor_authority.py`
- `src/codist/supervisor.py`
- `src/codist/deferred_resume.py`
- `tests/test_supervisor_resume.py`
- `dispatch/DRW-0059/T02/report.md`
- `dispatch/DRW-0059/T02/run/supervisor-regression-r2.out`
- `run/workers/bb87fbf925b84cc3b4aae284a876a942/` 下上述证据

## 输出

写 `dispatch/DRW-0059/T02/astra-r2.md`，首行 `PASS` 或 `FAIL`，逐条列 P0/P1/P2/P3。每条 finding 给 `file:line`、可复现理由与最小修法。若上轮某项已修复，明确写“已修复”及依据；发现新阻断也必须列出。不要只给总结。
