# DRW-0059/T05 r2 定向独立调查

你是只读独立调查员，不修改仓库任何文件、不写 Git、不写账本/注册表/图纸/正式评审报告。所有动态复现和原型必须在仓外临时目录进行。工作目录 F:\codist。

调查正式报告 `reviews/D-1d295ab81523402488a79b15c9ba795c.json`（SHA-256 f3817125d84886849607bdb1e59f426baad1014556bf0086196a1bbccbac1941）中的 F-01(P1)、F-02(P2)、F-03(P2)。当前累计包 SHA-256 b88bf1664a2eb029dd34e6b175a69218b215e30de580faf16ce7cb2c36165991，diff SHA-256 57d7d426c0bea4a536ff397c2e2a3b026ca094d8820ec2ff4f775a27f66328e8。

必读：`src/codist/supervisor_wake.py`、`supervisor_resume.py`、`supervisor.py`、`supervisor_judge.py`、`tests/test_supervisor_resume.py`、`drawings/DRW-0059.md`。

必须回答：

1. 逐项判真伪与严重度，给 file:line 事实链。F-01 重点：常驻 worker future 已完成时跳过当前可见事件 risk 判断，`_finish_terminal` 重读未按 tick at 过滤的全量账本，未来 note.closed 是否可提前解除当前风险。F-02 重点：`terminal_commit_time` 的 proposal.raised 筛选是否缺本轮 requested.seq 下界，旧 proposal.decided 是否可抬高本轮批准。F-03 重点：pending 恢复锁内 rechecked 产生新因果时间/快照，但提交是否仍用旧 pl['at']/od/rec_at。
2. 在仓外动态复现每个发现，给命令/场景/实际结果；若不能复现，明确反证。
3. 给出仅限 T05 五文件写集的最小修复方案与必须新增的正反回归测试。`supervisor_resume.py` ≤400 行；`supervisor_wake.py`、`supervisor_authority.py`、`supervisor.py` 各 ≤400 行且相对当前净增 0；测试文件不受行数限制。不得建议修改 worker.py、supervisor_judge.py 等禁写模块。
4. 做有界同根边界排查：时间过滤视图/物理账本、请求区间、pending 重验/提交三组接缝，确认是否还有第四处必须同轮修复的真实缺陷。不要预防性扩范围。
5. 评估修复是否会破坏既有 82 项聚焦测试、完整物理头并发保护、终态批准可见性、journal 幂等重放。
6. 最终给 go/no-go、残余风险与推荐最小改动清单。调查结论只是建议，不得代替督导裁决。

只输出调查正文，不写任何文件；宿主会保存你的最终输出。
