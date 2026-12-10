# DRW-0059/T05 r4 收敛与三项新 P1 独立调查

你是只读独立调查员，不修改仓库任何文件、不写 Git、不写账本/注册表/图纸/正式评审报告。所有动态复现和原型必须在仓外临时目录。工作目录 F:\codist。

背景：T05 已历多轮修复，正式 @2 `reviews/D-8b7f8c5f6682402aa3db3314671dafb8.json`（SHA-256 04dd33e516eee78b7eaf9672b4e3f26958657c4332fb0e4e509623d57ac50cf3）仍 fail，含 3 条 P1。当前累计包 6810e8577c7fef9dfd3e36f8136f3300370ce492df293cc28e3dd17bb4c6d324，diff 395d4e76111405dc02c0695ffc4798981db62a458728139d4f0c1271f7d44c0c。

必读：`src/codist/supervisor_wake.py`、`supervisor_resume.py`、`supervisor.py`、`supervisor_judge.py`、`supervisor_reconcile.py`、`deferred_resume.py`、`tests/test_supervisor_resume.py`、`drawings/DRW-0059.md`、`dispatch/DRW-0059/T05/adjudication-r3.md`、`dispatch/M10/investigation-t05-r3.md`。

必须回答：

1. 逐项核实 F-01/F-02/F-03 真伪与严重度，给 file:line 事实链。
   - F-01：常驻 _finish_terminal 在合法批准已落账时，是否仍用未消费 continue 的 signal_events 发 propose_pending；如何与冷启动 terminal_signal_history 统一，且不重新引入未来 note.closed 提前解除风险。
   - F-02：B 关闭使 A 重新活跃的因果链为何遗漏；如何让 terminal_attempt 的请求归属与 terminal_commit_time 使用同一截止视图，避免合法批准被拒。
   - F-03：常驻 _advance 使用物理全量 events，未来 finding.adjudicated 是否可提前解除当前争议；此前 P3 因何被评审升为 P1，正确修复边界是什么。
2. 在仓外动态复现每项，给场景/实际结果；若不能复现，明确反证。
3. 评估多轮不收敛根因：是局部代码质量、双路径（常驻/冷启动、物理/可见）架构分裂，还是 400 行硬顶导致补丁链。给出能在 T05 五文件内根治的最小设计，不靠继续加特例。
4. 给出仅限 T05 五文件写集的最小修复与必须新增正反回归。supervisor_resume.py、supervisor_wake.py、supervisor.py、supervisor_authority.py 各 ≤400 行且相对当前净增 0；测试文件不受行数限制。不得建议改 worker.py、supervisor_judge.py、review_channel.py 等禁写模块。若五文件内无法根治，明确 no-go 与改图/新任务方案，不强行设计。
5. 有界排查三组同根边界：终态信号消费、图纸活跃归属时间投影、验收 findings 时间投影；确认是否还有第四处必须同轮修的真实缺陷。
6. 评估对 95 项聚焦、历史图纸、完整物理头并发保护、journal 幂等、冷启动/常驻一致性的影响。
7. 给 go/no-go、收敛判据与残余风险。调查只是建议，不代替督导裁决。

另记录一个工具缺陷（不纳入 T05 代码修复）：run e429d431f85c4b8e991aa2e99c6401dd 的 terminal.json 含 dispatch_id/run_id/terminal_state/proposal 四键，worker_notifier.declared_pause 只接受恰好三键，导致 orchestrator 崩溃；正式报告已完成，派工已由官方 startup reconciled seq1824。判断安全影响与最小修复归属。

只输出调查正文，不写任何文件；保持 plan/sandbox 只读。
