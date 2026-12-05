VERDICT: fail  
COUNTS: P0=0 P1=1 P2=5 P3=0 advisory=1

**首要阻塞是 W-02：当前段少了完整的末行时，两个 L3 入口都可能以退出码 0 返回不完整历史。** 现有收据证明了修改事件内容会被拒绝，没有证明截断段尾也会被拒绝。本轮仅做静态评审，未修改文件，未运行测试或门禁。

**三透镜**
- **biz — 不通过。** `tests/test_ledger_query.py:211` 确实断言了事件序号、收据路径、四项过滤组合和两个入口的字节一致性；`tests/test_ledger_query.py:194` 同时监控了 `Path.open` 和 `builtins.open`。但与真实生产者对照后，仍有任务历史和归档引用漏项，见 F02–F04。
- **break — 不通过。** `01-red.out` 记录的是缺少 `query` 导致的 `AssertionError`，不是 `ImportError`；C-02 至 C-05 的既有收据均为 `OK`。`tests/test_ledger_view.py:247` 保留了 tier 4 隔离断言，并将越界探针升级为 5。未覆盖的段尾截断、缺失 `actor.id` 和超长非法数值分别见 F01、F05、F06。
- **arch — 通过。** `ledger_query.py` / `ledger_view.py` / `ledger.py` 分别为 **355 / 384 / 143 行**，`ledger_view` 净减 16 行。新增调用方向符合 rev42，未见新增依赖环；L3 在 `src/codist/ledger_view.py:319` 直接转发，读取链无写盘操作。服务使用注入时钟、按 `seq` 排序并规范化输出；CLI 逐项声明参数，五项新增能力均归 `REQ-169`，基线为 486。M8 worker 仍只请求 L1/L2。已知的 ARCH 转正、冻结摘要同步及 c2/c3 均未计入缺陷。

**Findings**
- **F01 · P1｜段尾截断仍返回成功。** `src/codist/ledger_query.py:70` 调用的 `verified_events()` 只验证剩余事件的链，不核对链尾与现存 HEAD 是否一致（`src/codist/ledger_store.py:167`）。例如 HEAD 仍记录第 10 条，当前段却只剩前 9 条完整事件：前 9 条哈希仍有效，两个入口都会输出部分摘要。**契约：W-02 / X-03**（`drawings/DRW-0026.md:285`、`drawings/DRW-0026.md:451`）。**修复：**在 L3 输出前识别稳定、可核实的链尾短缺；不要把缺失 HEAD 当作损坏，也不要改写 HEAD。两入口均应补断言：`E_SEGMENT_TAMPERED`、退出 2、stdout 为空。
- **F02 · P2｜按任务查得到申请，查不到裁定。** `src/codist/ledger_query.py:222` 处理 `proposal.raised`，却不按 `proposal_id` 将 `proposal.decided` 关联回原任务。`tests/test_supervisor_wake.py:429` 和 `tests/test_supervisor_wake.py:444` 已有这种事件对：裁定的对象是 proposal，本身不重复写任务号。因此 `--task` 漏掉裁定，与 `--type proposal.decided` 组合时也查不到。**契约：AC-195/c1、X-01**（`drawings/DRW-0026.md:439`）。**修复：**回放时按申请 ID 继承已确认的任务归属；用两个任务的申请与裁定断言不漏、不串。
- **F03 · P2｜冲突坐标会被当作确定归属。** `src/codist/ledger_query.py:215` 优先取 `payload.drawing_id`。若 `task.completed` 的对象是 `DRW-0001/T01`，负载却写着 `DRW-0002/T01`，查询会把事件归给第二张图；现有领域规则明确规定这种冲突不能作为归属证据（`src/codist/deferred_resume.py:23`）。**契约：AC-195/c1、X-01**（`drawings/DRW-0026.md:439`）。**修复：**复用领域坐标判定；无过滤历史可保留原事件，但冲突事实不得命中任一限定图纸的任务查询。
- **F04 · P2｜真实生产者写出的归档路径被丢弃。** `src/codist/ledger_query.py:262` 只取 `excerpt.path`，而冷启动对账写的是 `excerpt.envelope_path`（`src/codist/supervisor_reconcile.py:318`）；`src/codist/ledger_query.py:268` 只取 `package.path`，而代码评审入口写的是 `package.artifact.path`（`src/codist/submit.py:683`）。夹具手写了 `package.path`，且复用了派工提示路径，未能暴露漏项。**契约：AC-195/c1、X-01**（`drawings/DRW-0026.md:439`）。**修复：**显式提取这两种生产端引用，以互不相同的路径断言单事件和汇总结果，并保留禁止打开正文的监控。
- **F05 · P2｜已验证事件可以使整个查询抛出 `KeyError`。** `src/codist/ledger_query.py:286` 强取 `actor["id"]`，但追加入口和链验证只要求合法 `actor.role`（`src/codist/ledger_store.py:319`、`src/codist/ledger_core.py:958`）。一条只有合法角色、没有 `id` 的事件可以入账并通过验证，却让无过滤 `query` 和 `view --tier 3` 都无法输出。**契约：步骤 2 `expect`、X-01**（`drawings/DRW-0026.md:379`、`drawings/DRW-0026.md:439`）。**修复：**摘要保留角色，仅在源事件含 `id` 时输出该字段；补两个入口的兼容断言，不虚构身份。
- **F06 · P2｜超长零值被错报为账本读取错误。** `src/codist/ledger_query.py:90` 在判正数前直接执行 `int(value)`。默认整数转换限制下，5,000 个 `0` 组成的 `--since-seq` 数值仍是零，却会先抛 `ValueError`，再被 `src/codist/ledger.py:73` 转成 `E_LEDGER_VIEW`、退出 2。**契约：W-01 / X-02**（`drawings/DRW-0026.md:270`、`drawings/DRW-0026.md:445`）。**修复：**在过滤参数边界识别零值并处理转换越界，统一返回 `E_FIELD_OUT_OF_RANGE`、退出 3；对象修订号的同类转换也应共用该处理。

**Advisory**
- **A01｜固定 CLI 夹具时钟。** `tests/test_ledger_query.py:194` 的进程内 CLI 调用未固定 `clock.utc_now()`，而事件日期写死为 2026 年 1 月。服务层已有注入时钟断言；让 CLI 夹具也使用固定时刻，可避免离线回放结果依赖运行机器日期。