# B32 二次独立调查：授权后 delta 绕过与 Windows 持锁签发

你是只读调查 worker。不要修改仓库、账本、注册表、图纸、评审报告或运行状态；只把完整报告写到 `dispatch/M10/investigation-b32-r2.md`。报告用中文，结论先行，附 file:line 与可复核事实。

## 背景

- T02 五文件累计 bundle 已通过正式 @2：`reviews/DRW-0059.T02.cumulative-r2.json`，SHA-256 `fb9d8fb8508c5ca1c7565872d3216eeb8a4ce4b742aa24c058400b4d3518c48d`，pass-with-notes。
- 累计 bundle `dispatch/DRW-0059/T02/code-bundle.json` SHA-256 `0e664055a3d9263dff9e9c2ae902f44b0349798701ed25114c0c15e09ca46152`；diff SHA-256 `10eeebe0b10d2bb80f12015edb702f4c104610d6a7b98ca19e7ca1ec3da09432`；五文件冻结。
- B32 首版两记录方案被 astra r1 判 P1=3；r1 改为单 `ca-*` 绑定 dispatch/run 后，astra r2 关闭原三项，但新增两项 P1：
  - **F-04**：`_snapshot` 发现非空 delta 就立即走普通路径，跳过已签 `ca-*` 的指纹核对；授权后新增/修改文件可重写 task.diff 与 code-bundle.json，使原累计包其余文件退出本轮评审。现有测试在漂移后重拍 baseline，未覆盖同一 producer。
  - **F-05**：正式 Windows 督导在 `wrap_execute` 的整个 worker 执行期以零共享模式持有 `host.key`；外部 orchestrator 在 `dispatch.started` 后调用 `authorize_cumulative_bundle` 时无法重新打开密钥。同进程测试回调命中密钥缓存，掩盖了正式时序。
- 现按“两轮修复后仍出现新 P1”的止损规则转独立调查，不盲派第三轮补丁。

## 必读

- `dispatch/M10/toolfix-b32/astra-r2.md`
- `dispatch/M10/toolfix-b32/design.md`
- `dispatch/M10/toolfix-b32/implementation-r1.md`
- `src/codist/supervisor_bundle.py`
- `src/codist/supervisor_bundle_state.py`
- `src/codist/supervisor_wake.py`（重点 `start_dispatch` 与 `wrap_execute` 调用时序）
- `src/codist/worker.py`（只读理解 `PreparedRun`、guidance、redispatch candidate；本任务禁止修改）
- `tests/test_supervisor_bundle.py`
- `dispatch/M9/redispatch-list.json`
- `dispatch/DRW-0059/T02/task_guidance.md`

## 调查任务

1. **F-04 根因与最小修法**：已存在本派工 `ca-*` 时，任何新增/删除/字节/mode 漂移是否都应在进入普通 delta 发布前 fail-closed？如何可靠定位“本派工的授权”，避免依赖可能已被覆盖的当前 bundle 摘要？比较：
   - A：`ca-*` 键改为只绑 `(task,dispatch_id,run_id)`，bundle 摘要留在签名载荷；`_snapshot` 先查授权再决定是否允许 delta。
   - B：保留现键，扫描并验签本任务/派工的 `ca-*` 记录。
   - C：更优方案。
   必须保持跨派工/跨任务/复制签名拒绝、同派工冷重放幂等。
2. **F-05 根因与最小修法**：给出 Windows 正式派工可在 worker 启动前、持锁宿主内完成签发的最小设计。比较：
   - A：宿主从 supervisor 控制的 guidance/prompt 结构化标记读取累计 bundle 摘要，在 `_wrapped` 内、`execute` 前签发；外部 orchestrator 只转发请求。
   - B：复用 `dispatch/M9/redispatch-list.json` 的 supervisor 控制条目承载摘要，由 `wrap_execute` 读取。
   - C：其它更优方案。
   评估提示词注入、worker 可写性、未知字段 schema、跨任务误用、无需改 `worker.py`/`supervisor_wake.py` 的可行性。
3. 明确最终调用顺序：`dispatch.started → wrap_execute 注册 baseline → 持锁宿主内签 ca → execute worker → worker 写请求 → 外部只转发 → Producer 采纳`。指出每一步在哪进程、哪把锁、哪些字节被绑定。
4. 给出最小写集与行数代价。优先只改 `supervisor_bundle.py` + `tests/test_supervisor_bundle.py`；若必须改其它文件，说明为什么且是否触及 T02 冻结/禁写模块。
5. 给出可执行测试矩阵，必须包含：
   - 同一 producer 在签 ca 后新增文件、修改已有文件：无 admission、评审 0 次、原 bundle/diff 字节不变。
   - 独立进程在 Windows `host.key` 独占持锁期间不能签发，而正式宿主内时序可签发。
   - 无授权普通零改动仍拒绝；跨 dispatch/run/task/复制 ca 拒绝；冷重放仍 1 次评审。
   - 门禁输入、baseline、workspace、declared、drawing pin、bundle/diff 漂移拒绝。
6. 评估是否还存在同类第三处风险；若有，给出 file:line 与最小封闭方法。

## 输出格式

- `结论`：推荐方案与一句话理由。
- `事实链`：F-04/F-05 的精确根因。
- `方案对比`：≤两屏表格。
- `最小修复设计`：记录键/载荷、函数改动、调用顺序、锁归属。
- `测试矩阵`。
- `写集与行数`。
- `go/no-go`：修完后能否恢复官方 T02 证据收尾与验收。
