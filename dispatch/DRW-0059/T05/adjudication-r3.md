# DRW-0059/T05 r3 督导裁决

## 结论

独立调查 `dispatch/M10/investigation-t05-r3.md`（SHA-256 `049351d3c26ebe44e2777a7697ef6778f0b46b6e70298f514cfc429b04b5604a`）仓外复现并确认正式报告 `reviews/D-d6c5ccfafaeb4a83bf82e0f7c925a626.json` 的 F-01/F-02/F-03/F-04 均真实，严重度维持 P1/P2/P2/P2。督导采纳最小修复方向：

1. **F-01（P1）**：终态因果集合必须覆盖所有会改变 `fold_terminal_disposition` 结果的事实。请求之后、同图同版的任意 `task.activated` 纳入因果；现有把同图 T02 激活列为无关事件的测试是错误契约，改为 causal 并期望批准时点后移、旧批准被拒且零追加。
2. **F-02（P2）**：派工因果从本轮 `requested.seq` 开始；任务事实从当前任务最近一次激活开始。旧图版/旧轮次同名派工与激活前任务历史不得推迟本轮批准；本轮之后的新请求仍计因果。
3. **F-03（P2）**：常驻终态路径对任何终态都先用本 tick 可见视图、携带 disposition/ended 执行与冷启动相同的 `_dispatch_signal`；无信号再按终态暂停。冷启动非 ready 终态不重复检查。
4. **F-04（P2）**：旧提案回归在 `start_paused` 期间冻结 `supervisor.clock` 与 `ledger_store.clock`，保留严格时间断言，不靠放大超时削弱测试。
5. 补测 pending 恢复期间出现同图同版任务切换：必须重规划后拒绝、pending 字节不变、零追加。人工切任务导致旧终态无法裁决属既有停机语义，登记 P3 待办，本轮不扩。

## 写集与验收

仅允许修改 `src/codist/supervisor_resume.py`、`src/codist/supervisor_wake.py`、`tests/test_supervisor_resume.py`；`src/codist/supervisor.py` 与 `src/codist/supervisor_authority.py` 保持冻结字节。`supervisor_resume.py` ≤400 行，`supervisor_wake.py` 400 行净增 0；不得改禁写模块。

运行 C-18..C-21、90 项聚焦及新增回归、wake 三触发器、当前 ARCH、rev3 图纸、行数与 diff check。轮内自审只作诊断；交回 `propose_pending` 后宿主重建五文件累计包并重新正式 @2，P0/P1=0 方可受理。
