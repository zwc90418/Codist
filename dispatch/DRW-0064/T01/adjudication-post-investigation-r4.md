# DRW-0064/T01 方案 A r4：实测静默回收阻塞闭合裁决

## 结论

r3 已按约定停止补丁循环并返回精确阻塞。督导复核探针后，允许**再一次有界、实测驱动的闭合修复**：一次性建完整 23×4 矩阵并收集全部红格，再修本裁决授权范围内的真实缺陷。本轮不扩图、不缩 AC、不放宽门禁；若出现新的写集外阻塞，停止并交操作员决定，不自动再派。

当前派工 `D-0105da0f2a6049128a9071d7219dbc78` / run `6018d7f25d3a4edda9059280861ee617` 已官方结束于 seq 2012，outcome=`returned`、exit_code=0、terminal_state=`propose_pending`。本裁决不是受理。

## 证据裁定

- **真实缺陷，成立。** `R3-resident-reclaim.py::test_silent_reclaim_defers_existing_hidden_terminal` 走真实常驻 `WakeService`、静默回收、临时账本与 CAS：未来屏障后的同轮 `dispatch.ended` 在截止点不可见，再次 tick 仍尝试追加，最终发出 `E_SUPERVISOR_WAKE_INVALID`。这违反“隐藏同键事实零追加延后、无唤醒包”，属 T1/B/C 时间契约族。
- **探针口径错误，不成立为生产缺陷。** `test_silent_reclaim_uses_the_time_that_authorizes_reclamation` 把 `reclaim_if_stalled(now=10:05:01)` 的进程决策时刻当成最终账本写门。另一写者先把链头推进到 10:05:03 后，最终持锁写事务使用 10:05:03 是正确行为；矩阵不得要求追加事件回到早先的进程决策时刻。
- r3 未修改任何产品或测试草稿；adhoc、B-1、B-2 的候选修复尚未执行，不能视为已完成。

## R-1：生产写集与唯一新增点

保留 r3 已授权的 `supervisor_adhoc.py`、`supervisor.py`、`drawing.py`、`ledger_store.py` 条件修复，并新增唯一生产路径 `src/codist/supervisor_wake.py`，只用于静默回收写链的同锁门时与物理后缀分类。

- `supervisor_wake.py` 已在 DRW-0064 rev3 T01 的 53 条声明写集内，无需升图。
- 静默回收的实际追加必须在持锁写事务内取得 `gate_view`，按 `classify_suffix` 处理物理后缀：无关事实放行；隐藏同键 `dispatch.ended` 零追加延后；相关事实否决。
- 延后或否决不得清空 `active`、不得增加 stall 计数、不得写 `dispatch.ended`、不得生成 invalid 唤醒包；成功追加后才执行既有预算收尾与 stall 更新。
- 不改变 `reclaim_if_stalled` 的进程决策时刻、超时阈值、取消语义或 worker 退出等待协议。
- 矩阵“锁外准备期间另一写者推进链头”列应观察实际持锁 `gate_view` 时刻，并断言成功追加事件 `at` 等于该时刻；不得绑定早先的回收决策钟。

除上述五个生产文件外，不得修改其他生产文件。测试只改 `tests/test_ledger_time_view.py`。

## R-2：先完整盘点，再一次性修复

1. 先把 `test_write_paths_share_gate_view_invariants` 建成调查 §8.1 的 8 族 23 个真实入口 × 四列表驱动矩阵，并让 `test_hidden_facts_never_unblock` 走真实放行入口。
2. 在未改生产代码前运行完整矩阵，保存全部失败子用例与原始输出；不得遇到首个失败就停派，也不得只交孤立探针。
3. 修正静默回收探针的过严期望：进程回收决策与最终账本写门是不同事实；只断言实际写门、可见前缀、盖章与 CAS 一致。
4. 取得完整红测清单后，只修真实红测证明的 adhoc、B-1、B-2 与静默回收缺陷；未复现的候选不得改生产。
5. 不得用合成占位行、跳过用例、改旧契约或减少入口制造全绿。若完整矩阵发现五个生产文件之外的精确阻塞，保存全部证据并 `propose_pending`，不得自行扩权。

## R-3：旧契约与行数口径

- 生效前 adhoc 保留 requested/started/ended 三时点及探测回拨零追加拒绝；生效后正常新建 request/start 同值，收尾同锁同门时同盖章。
- 保留 r6–r21 的公开错误面、90 项 C-06、六类重入、D-3 的 38 项封闭集、adhoc 崩溃恢复与宿主收据防篡改协议。
- `supervisor_adhoc.py`、`supervisor.py`、`supervisor_wake.py` ≤400 行，`drawing.py` ≤1676，`ledger_store.py` ≤423。
- 单函数不得新增或恶化超过 150 行；`drawing.py:main` 当前 252 行且 T01 前基线同为 252 行，属既有基线，不要求本轮拆分，但不得继续增长。不得靠压缩多语句规避行数。

## R-4：验收与止损

1. C-01 沿用同任务真实实施前红测并退出 1；C-02–C-08 全部退出 0，C-06 精确 `Ran 90 tests`，无 skip/expectedFailure。
2. 完整 23×4 矩阵、真实隐藏事实入口、六类隐藏同键重入、写入口登记与事件时间源点登记全部通过；登记表精确集合与数量继续钉死。
3. D-3 四组仍精确为 28/2/5/3，共 38 项；任何新增、消失或变化即阻断。`arch check`、行数门、写权红线与 965 个保护对象指纹全部通过。
4. 写 `repair-post-investigation-r4.md`，列完整矩阵逐格证据、全部先红后绿输出、生产改动与未修改候选；若仍不能闭合，terminal=`propose_pending` 并写精确阻塞。
5. 全绿后由督导重建 bundle，只跑一次官方 HostReview，并按调查 §9.3 处理；worker 不得请求宿主评审。
6. 不写 Git、不手改账本/注册表/图纸机器块/正式评审报告。操作员终点不变：T01 正式 accepted 并完成强制 GitHub 同步后停止，不派 T02、不继续 M10B。
