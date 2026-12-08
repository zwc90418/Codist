# DRW-0059/T05 r4 督导裁决

## 结论

督导本人只读调查 `dispatch/M10/investigation-t05-r4.md` 已动态确认正式报告 `reviews/D-8b7f8c5f6682402aa3db3314671dafb8.json` 的 F-01/F-02/F-03 均真，维持 P1。采纳仓外原型方案：

1. **F-01**：`_terminal` 从 visible 计算 disposition；approved 时用 `terminal_signal_history(visible, requested, ended)` 消费已批准终态的唯一 continue，与冷启动一致。独立 repair/fix-only 不得被吞。
2. **F-02**：`_causal_scope_seqs` 在请求到达时纳入所有激活序号晚于目标图当前激活的图纸状态，解释“B 关闭后 A 恢复活跃”的请求归属；激活早于目标的图不得纳入。
3. **F-03**：`_terminal` 将同一 visible 事件交给 `_advance`，未来 finding.adjudicated 不得清除当前争议。物理头 no-drift 复核保持完整账本 fail-closed。
4. 修改现有错误测试 `test_completed_ready_worker_can_use_visible_risk_closure_and_keeps_physical_head`：不再断言 `_advance` 收物理全量，改为断言只收 visible；物理头保护由 no-drift 既有测试覆盖。
5. 新增 F-01/F-02/F-03 正反回归，至少包含：批准后不重复暂停且独立 repair 仍暂停；B 晚于 A 激活并关闭纳入因果、B 早于 A 激活不纳入；未来 finding 裁决不改变当前分类。

## 写集与门禁

仅允许修改 `src/codist/supervisor_resume.py`、`src/codist/supervisor_wake.py`、`tests/test_supervisor_resume.py`。`supervisor.py`、`supervisor_authority.py` 冻结。resume ≤400 行，wake ≤400 行且净增 0；不得改禁写模块。

terminal.json 只允许 `dispatch_id/run_id/terminal_state` 三键；proposal 写 report.md。修复轮仍先等绑定 HostReview 回执 ≥1020 秒，再以 propose_pending 交回；宿主重建累计包并正式 @2。

## 硬止损

r4 正式 @2 若再出现任何新 P1，停止同五文件补丁链，转架构/图纸层重新裁定，不再盲修。

## r4 结果（2026-12-05T04:20-05:00）

正式报告 `reviews/D-786cf1ff82774c3da522726c2033091d.json`（SHA-256 `16aa0768937d2e18510bed389bd0a693bd03fe6e906f68eda85a61ce9cb5efe1`）结论 **pass-with-notes**：P0=0 / P1=0 / P2=1。F-01/F-02/F-03 均关闭；硬止损未触发。

唯一 F-01（P2）经督导仓外动态复现成立：B 的旧关闭记录把 commit 从 t 抬到 t+30，但两种视图的活动图纸均为 A；影响是恢复延迟，不是误派。登记 `T05-R4-P2-CAUSAL-CLOCK`，due=M10C 开工前。r2 的 `T05-R2-P3-ADVANCE-PHYSICAL-VIEW` 已由同一 visible 视图修复，予以关闭。

督导独立复跑：98 项聚焦、C-19/C-20/C-21、wake 三触发器、当前 ARCH、rev3 图纸、账本全验、规则、doctor、编译、行数与 diff check 全绿；`plan-segments` 仍为 B25 既有 1 条失败（7 处引用，added=0）。证据 `dispatch/DRW-0059/T05/run/r4-supervisor-*`。准许重建五文件累计包并派正式收尾轮；P0/P1 保持 0 后方可受理 T05 与同批结清 T02。
