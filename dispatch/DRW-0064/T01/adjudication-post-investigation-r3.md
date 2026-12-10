# DRW-0064/T01 方案 A r3：adhoc 与真实入口矩阵最后补齐裁决

## 结论

采纳窄调查 `dispatch/M10/investigation-t01-adhoc-r3.md` 的**有条件 GO**，但不把静态走读当作实测事实，也不照抄报告中的示例伪代码。授权一次有界补齐：先建调查 §8.1 的真实生产入口 × 四时序矩阵并复现红测，再只修被真实红测证明的缺陷。全部全绿后由督导只跑一次官方 HostReview；若仍不能闭合，停止并报告精确阻塞，不再盲开修复轮。

当前派工 `D-d780170f9bd3418fbcf6c1bd4a23c6fd` / run `a126774422464d37a4b83613c2dea2d9` 已官方结束于 seq 2008，outcome=`returned`、exit_code=0、terminal_state=`propose_pending`。本裁决不是受理。

## 调查证据边界

- agy Carbon/high 窄调查 job `pwsh-34430c3fca4b4367` 成功返回，conversation `1b6ccc6f-8425-4761-a0ac-718a4892b316`，正文 38,542 B。报告核对了两处已实测 adhoc 问题、生效前三时点契约和 23 个入口的可驱动性。
- B-1/B-2a/B-2b 只有源码静态走读，没有可采信的独立执行探针；报告中的 adhoc 示例还出现五元组返回与原四元组签名不一致等问题。因此这些内容只作为**待复现假设**，不得直接据此改生产。
- 已实测事实仍以 `blocked.md:209`、`R2-adhoc-write-end.out`、`R2-adhoc-matrix.out`、`R2-legacy-contract.out` 与当前源码为准。

## R-1：写集纠正

`src/codist/supervisor_adhoc.py`、`supervisor.py`、`drawing.py`、`ledger_store.py` 均已在 DRW-0064 rev3 T01 的 53 条 `declarations.writes` 内。r2 的“只改调查 §7”限制错误地把实施清单当成写集白名单，现予纠正，无需升图。

本轮生产修改上限为：

1. `src/codist/supervisor_adhoc.py`：只修本裁决 R-2 的时间契约。
2. `src/codist/supervisor.py`：仅当真实矩阵复现 B-1 时，修收敛门隐藏同键 `task.blocked` 的重入去重。
3. `src/codist/drawing.py`：仅当真实矩阵复现 B-2a/B-2b 时，修关图门时/盖章分裂与豁免重入/锁内二次读钟。
4. `src/codist/ledger_store.py`：仅当 B-2b 的真实红测证明必须在此闭合时，修豁免提交的时间来源；不得放宽收据、快照、权限或防篡改校验。

不得修改其他生产文件。测试只改 `tests/test_ledger_time_view.py`；`tests/test_supervisor_resume.py` 的 R-1 迁移已经完成，本轮不得再改。

## R-2：adhoc 必须满足的不变量

1. 生效后写类 adhoc 的最终可见前缀判定与 `dispatch.ended` 追加必须在同一持锁写事务使用同一有效时间；禁止锁外 `end_dt` 裁切前缀、锁内另一时刻盖章。
2. 生效后授权、启动、收尾不得在锁外读取业务时钟；写者时钟每次持锁事务至多读一次。显式 `now` 夹具、租约拒绝审计、`capability.denied` 留痕和错误码保持兼容。
3. 保留仓外 `baseline.json` / `finalize.json` 的 schema、`_fin_result_sha`（含 `end_dt`）防篡改绑定、`LedgerBusy` 延迟收尾、owner handoff、并发 `sync_drain` 与已审计 ended 重放；不得借修时间扩大 F/K 崩溃一致性修改。
4. 不要求照抄调查的代码形状。若采用不同实现，必须由真实四时序测试证明上述不变量，且不增加行数、不压缩多语句、不改变公开签名或异常面。

## R-3：生效前/后矩阵口径

- **生效前**保留 r12/F-05：只读 adhoc 的 `requested.at`、`started.at`、`ended.at` 可按请求、启动、完成三个时点分离；探测回拨必须 `/clock` 零追加拒绝，探测耗时不得计入 worker 预算。矩阵按事件所属阶段门时逐项断言，不得一刀切要求三事件同值。
- **生效后**正常新建 adhoc 的 `requested` 与 `started` 同属一个持锁启动事务，必须同值；r17 崩溃续跑的 `requested` 属前事务，允许 `requested.at <= started.at`，但续跑事务自身仍须锁内单次读钟。
- **生效后收尾**必须满足 `_finish` 可见前缀 cutoff == 本事务门时 == 成功追加事件的 `at`；拒绝或延迟时账本与 HEAD 字节不变、零追加、无重复唤醒包、不重复运行门禁。

## R-4：真实矩阵与候选缺陷处置

将 `test_write_paths_share_gate_view_invariants` 改为表驱动，行必须真实覆盖调查 §8.1 的 8 族 23 个入口：

- `supervisor_wake`：消费终态、静默回收、超时回收、完成、评审登记、受理、任务激活、派工启动。
- `supervisor_loop`：启动对账。
- `supervisor`：裁决、常驻收敛门、CLI/API 收敛门。
- `supervisor_adhoc`：启动、只读收尾、写类收尾。
- `supervisor_preview`：自定义派工。
- `dispatch`：请求/启动、结束、延后。
- `closure`：confirm。
- `drawing`：注册、关图、登记豁免。

每行必须覆盖四列：生效后墙钟回拨、生效前历史屏障、同一截止点重入、锁外准备期间另一写者推进账本头。每格至少证明：锁内读钟至多一次且生效后锁外零次；门时等于成功追加事件 `at`；拒绝零追加且账本/HEAD 不变；重入零追加、无暂停包、不重复运行门禁。`test_hidden_facts_never_unblock` 也必须走真实放行入口，不得只测纯函数。

候选缺陷按以下规则处理：

- **B-1**：先构造真实 `enforce_convergence_gate` 红测。只有复现“隐藏同键 task.blocked 仍重复追加/重复唤醒”才允许改 `supervisor.py`；修后必须保留阻塞、审计与 wake 语义。
- **B-2a**：先构造生效前 `close_drawing(at=None, basis="accepted_task")` 红测。只有复现门时与盖章分裂或锁内二次读钟才允许改 `drawing.py`。
- **B-2b**：先构造生效前 `record_evidence_waiver` 红测，分别证明二次读钟与同截止点重复追加/重跑门禁。未复现的子项不得改；不得削弱宿主收据、快照摘要、finding 绑定或权限校验。
- **B-3 冷重启双派不在本轮范围**：调查 §8.1 要求的是登记入口 `start_dispatch`，不是新建 `WakeService` 的冷启动 tick。不得为此改 `worker.py` 或扩修 `start_dispatch`；若登记入口自身失败，按精确阻塞报告。

先保存未改生产代码前的真实红测，再实施已证明的最小修复并转绿。不得用合成占位行、跳过用例或改变旧契约制造全绿。

## R-5：验收与止损

1. C-01 继续使用同任务真实实施前红测，退出 1；C-02–C-08 全部退出 0，C-06 精确 `Ran 90 tests`，无 skip/expectedFailure。
2. 23×4 矩阵、真实隐藏事实入口、六类隐藏同键重入、写入口登记与事件时间源点登记全部通过；两张登记表精确集合与数量继续钉死。
3. D-3 四组必须仍精确为 28/2/5/3，共 38 项；任何新增、消失或变化即阻断。`arch check`、行数门、denylist 与 965 个保护对象指纹全部通过。
4. `supervisor_adhoc.py`、`supervisor.py` 保持 ≤400 行，`drawing.py` ≤1676，`ledger_store.py` ≤423，单函数 ≤150；不新建模块，不改禁改路径，不写 Git，不手改账本/注册表/图纸机器块/正式评审报告。
5. 写 `repair-post-investigation-r3.md`，逐项列出 23 行 × 4 列的真实证据、先红后绿输出、生产改动与未改候选。若任一格不能在本裁决范围内闭合，terminal=`propose_pending` 并写精确阻塞，不得伪造覆盖。
6. 全绿后由督导重建 bundle，只跑一次官方 HostReview，并按调查 §9.3 处理；worker 不得请求宿主评审。
7. 操作员终点不变：T01 正式 `task.accepted` 并完成强制 GitHub 同步后停止；不派 T02、不继续 M10B。
