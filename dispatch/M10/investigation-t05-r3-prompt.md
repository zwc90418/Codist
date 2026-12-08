# DRW-0059/T05 r3 定向独立调查

你是只读独立调查员，不修改仓库任何文件、不写 Git、不写账本/注册表/图纸/正式评审报告。所有动态复现和原型必须在仓外临时目录进行。工作目录 F:\codist。

调查正式报告 `reviews/D-d6c5ccfafaeb4a83bf82e0f7c925a626.json`（SHA-256 f5f0f87bd0a33ce2f51827c89e0c8e660aedba41b4fb382d53221188334abf8f）中的 F-01(P1)、F-02(P2)、F-03(P2)、F-04(P2)。当前累计包 SHA-256 18da63c0f27a0a37e7846efa747948b33a15fcf23737a1e4cd7dc6d97a0aedb8，diff SHA-256 e6300a7c38cad2aa328c90ea6e1f705814517310de750869acd2e6b41569905f。

必读：`src/codist/supervisor_wake.py`、`supervisor_resume.py`、`supervisor.py`、`supervisor_judge.py`、`tests/test_supervisor_resume.py`、`drawings/DRW-0059.md`、`dispatch/DRW-0059/T05/adjudication-r2.md`、`dispatch/M10/investigation-t05-r2.md`。

必须回答：

1. 逐项判真伪与严重度，给 file:line 事实链。F-01 重点：同图同版 T02 的 task.activated 是否应使 T01 终态批准失效；当前 tests:1019 把它列为无关事件是否与 fold_terminal_disposition:116/119 冲突；正确契约是什么。F-02 重点：terminal_causal_seqs 收集所有历史 worker 请求及 dispatch 事件，旧图版同名任务是否应截断。F-03 重点：常驻 future.done 且终态 propose_pending 时是否漏报当前 risk_note，冷启动与常驻路径优先级应如何统一。F-04 重点：四秒墙钟断言是否真实脆弱，应如何改为可控时钟而不削弱断言。
2. 在仓外动态复现每个发现，给场景和实际结果；若不能复现，明确反证。
3. 给出仅限 T05 五文件写集的最小修复方案与必须新增正反回归。supervisor_resume.py ≤400 行；supervisor_wake.py、supervisor_authority.py、supervisor.py 各 ≤400 行且相对当前净增 0；测试文件不受行数限制。不得建议修改 worker.py、supervisor_judge.py 等禁写模块。
4. 做有界同根边界排查：任务切换/图版因果截断、常驻与冷启动信号优先级、测试时钟三组接缝，确认是否还有第四处必须同轮修复的真实缺陷。不做预防性扩范围。
5. 评估修复对既有 90 项聚焦测试、完整物理头并发保护、终态批准可见性、journal 幂等重放及历史图纸回归的影响。
6. 最终给 go/no-go、残余风险与推荐最小改动清单。调查结论只是建议，最终由督导裁决。

只输出调查正文，不写任何文件；宿主会保存最终输出。若使用工具，保持 plan/sandbox 只读。
