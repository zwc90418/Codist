P0: 0  
P1: 0  
P2: 0  
P3: 0  

## 六问裁定
1. 五条判据：**通过**。`_historical_close_basis` 逐项检查已注册、无关联 `task.*`/`dispatch.*`、所属里程碑已关闭、当前图未重开、授权有效且绑定清单路径与 SHA-256。清单行通过字典等值比较，额外键或字段不一致都会拒绝（`src/codist/drawing.py:1015`）。实际清单 21 行与对应账本注册/里程碑/关闭证据复算为 0 个字段不匹配。`historical_pre_ledger` 只进入 waiver，不被当作无破坏签署；仅 `accepted_task` 进入 `verified`（`src/codist/closure.py:151`）。
2. 只写合法事件：**通过**。真实账本 `seq 1335` 为授权，`seq 1336–1356` 恰为连续 21 条 `drawing.closed`；该 21 图全账本扫描未发现关联 `task.*`、`dispatch.*` 或 `drawing.reopened`。21 条均使用 `grant_seq=1335`、`basis.kind=historical_pre_ledger`（`ledger/current.jsonl:1335`、`ledger/current.jsonl:1336`、`ledger/current.jsonl:1356`）。
3. 三类 basis 与核数：**通过**。形状表只登记 `accepted_task`、`superseded_chain`、`historical_pre_ledger`（`src/codist/ledger_shapes.py:369`）；缺省旧事件按 `accepted_task` 处理，后两类进入 `closed_with_waiver`。报告按当前每图状态折叠，重开会移除旧关闭，不重复计数（`src/codist/closure.py:138`）。
4. 替代链：**通过**。从本图收口任务开始，只沿 `task.skipped(kind=superseded)` 追踪，必须最终命中已注册继任任务的 `task.accepted`；链断、非 skipped、成环、终点未受理均拒绝（`src/codist/drawing.py:981`）。
5. 测试诚实性：**通过**。7 个测试方法分别覆盖 C-01–C-07，C-08 运行完整模块；C-07 直接读取真实 `ROOT` 账本，断言 21 条真实关闭、唯一授权、清单摘要、报告逐项和总数一致（`tests/test_m10_close_basis.py:254`）。未见删除既有断言、把 red 改 green 或以夹具冒充真实销账；同名测试文件在 `HEAD` 中不存在，因此没有可见的旧文件删改差异。
6. 副作用：**通过**。`next`、计划投影和重开路径按 `drawing.closed`/`drawing.reopened` 的通用状态消费，不依赖 basis（`src/codist/next.py:73`）。历史关图重开后禁止再次伪装为 `historical_pre_ledger`，但可在取得新 `task.accepted` 后按普通依据重新收口；没有不可恢复的独占状态。未见 T02 修改 arch 基线、审批记录或关闭 `arch check`；T02 声明只修改 `drawing.py`/`closure.py`（`drawings/DRW-0048.md:922`），`arch_ratchet` 属于其他任务。

## Findings
- 无。

## 结论
pass