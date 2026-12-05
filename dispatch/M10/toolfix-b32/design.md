# B32 最终修复设计（r2 独立调查后督导裁定）

## 1. 督导裁定

采纳独立调查 `dispatch/M10/investigation-b32-r2.md` 推荐的 **`1-A + 2-C`**：

- **F-04**：`ca-*` 文件键只绑不可变派工身份 `(task, dispatch_id, run_id)`，`bundle_sha256` 保留在 HMAC 签名载荷；`BundleProducer._snapshot` 在进入任何普通 delta 分支前先查本派工授权。授权存在时，任何新增、删除、字节或 mode 漂移均 fail-closed。
- **F-05**：新增仓外、签名、按账本头单次消费的 `cs-*` 预授权票据。督导进程在 `wrap_execute` 的 `_wrapped` 内、`dispatch.started` 已落账且 `execute` 启动 worker 前，于持锁宿主进程内签发 `ca-*`；外部 orchestrator 只原样转发请求，不接触 `host.key`。
- **额外 fail-closed 裁定**：把累计包摘要写入已签名的 persisted baseline。即使 `ca-*` 被删除，只要本派工 baseline 标记为累计采纳，就不得回退普通 delta 发布。
- **同类风险**：累计采纳只允许 round 1；预授权存在时把 `pub-*` 一并纳入 worker 执行期只读钉锁；修复 `HostBundleState.host_key()` 在 Windows 下释放 `_STATE_LOCK` 后重新打开 `host.key` 的已实测锁竞争。

调查建议是建议而非命令；本设计在其基础上增加 baseline 持久标记，理由是仅依赖 `ca-*` 存在性无法覆盖“授权已签发但记录丢失且同时出现真实 delta”的失败路径。该改动仍只落在 `supervisor_bundle.py` 与测试，不新增模块。

## 2. 写集

允许修改：

- `src/codist/supervisor_bundle.py`（≤400 行）
- `src/codist/supervisor_bundle_state.py`（≤400 行；仅合并 `host_key` 锁临界区）
- `tests/test_supervisor_bundle.py`
- `tests/test_supervisor_bundle_state.py`
- 证据只写 `dispatch/M10/toolfix-b32/`

禁止修改 T02 冻结五文件、`worker.py`、`supervisor_wake.py`、图纸、账本、注册表、`.codist/` 与 `reviews/`。不写 Git、不跑全仓套件、不自评审。

## 3. 记录契约

所有记录均在仓外 `HostBundleState.state_dir()`，带 `repo_id` 与 `host.key` HMAC-SHA256。

### 3.1 一次性预授权 `cs-*`

- 键：`_state_name("cs", task, expected_head)`。
- schema：`codist/bundle-cumulative-stage@1`。
- 载荷：`task`、`bundle_sha256`、`expected_head`、`workspace_fp`、`declared`、`drawing_pin`、`config_inputs_digest`。
- `expected_head` 为签名时已验证账本尾哈希；下一次 `dispatch.requested.prev_hash` 必须逐字相等。
- 同键同体幂等，异体冲突拒绝。
- 签发前严格验累计 bundle、diff、`pub-*`、当前工作树、活动图版与门禁配置；要求目标任务 active 且无 in-flight。

### 3.2 派工级采纳授权 `ca-*`

- 键：`_state_name("ca", task, dispatch_id, run_id)`，不再包含 bundle 摘要。
- schema：`codist/bundle-cumulative-authorization@2`。
- 载荷仍完整绑定 `task/bundle_sha256/dispatch_id/run_id/baseline_digest/workspace_fp/declared/drawing_pin/gate_inputs_digest`。
- 同键同体幂等，异体冲突拒绝；复制到其它派工键必须因载荷身份不符拒绝。

### 3.3 persisted baseline 标记

- `_persist_baseline_doc` 在存在有效 `cs-*` 时增加 `cumulative_bundle_sha256`。
- `BundleProducer` 与 `BundleProducer.recover` 保留该只读标记。
- 标记存在时，`_snapshot` 必须找到匹配的 `ca-*`；缺失即 `E_REVIEW_RECORD_STALE`，不得回退普通 delta。

## 4. 调用顺序与锁归属

1. **预授权**：外部准备进程在起督导前调用 `stage_cumulative_bundle(root, task=..., bundle_sha256=...)`，返回并记录 `expected_head`。此时无 worker、无 `host.key` 整轮独占锁。
2. **宿主拍基线**：`wrap_execute` 读取当前账本头与 `cs-(task, pre_head)`，核对 task、head、workspace、declared、drawing pin、config inputs 与 bundle 摘要；漂移则在 `dispatch.requested` 前拒绝。拍 baseline 时把 `cumulative_bundle_sha256` 写入签名 `bl-*`。
3. **正式派工**：既有 `supervisor_wake.start_dispatch` 原样写 `dispatch.requested` 与 `dispatch.started`，不改 `supervisor_wake.py`。
4. **持锁宿主内签发**：`_wrapped` 进入 `st.lock_key_for_child(...)` 后、`execute(...)` 前，验证 `dispatch.started` 活跃且 `dispatch.requested.prev_hash == expected_head`，调用 `authorize_cumulative_bundle(...)` 签发并钉锁 `ca-*`，然后清理 `cs-*`。
5. **worker 执行**：worker 在运行目录写复审请求；外部 orchestrator 只校验身份并原样转发到 canonical 请求路径。
6. **累计采纳**：`_snapshot` 先读 `ca-*` 并核对 baseline 标记；授权存在时只允许零漂移累计包，重新严格验包、在只读快照实跑门禁、核对原 `at/code_facts` 与 bundle 字节，再走原 admission/round/receipt 链。

## 5. 安全边界

- 无 `cs-*`/无 `ca-*` 的普通零改动派工仍返回原 `no real workspace changes since round baseline`。
- `cs-*` 不进 prompt、不进 worker 可写目录；绑定账本头，后续派工即使保留旧文件也不能再次匹配。
- `ca-*` 存在时，任何工作树或 bundle/diff 漂移都在写 admission 前拒绝；原 bundle/diff 不得被普通发布覆盖。
- 累计采纳只允许 round 1，禁止零改动连续抽签 round 2/3。
- 门禁子进程继续从只读快照导入，不能继承宿主绝对 `PYTHONPATH`。
- 原请求首绑、material key、`adm/rd/rdc`、未知结果禁重跑、真实桥回执与 worker 自动 receipt 链全部保留。
- 不伪造 worker receipt、bridge receipt 或手工补 `task.*`。

## 6. 测试矩阵

- 同一 producer 签 `ca-*` 后新增文件、修改已有文件、删除/覆盖 bundle：无 admission、评审 0 次、原 bundle/diff 字节不变。
- 删除 `ca-*` 后同时制造真实 delta：因 baseline 持久标记仍存在而拒绝。
- Windows 独立子进程在宿主持锁期间不能读取 `host.key`/调用授权 API；正式宿主内时序可签发，独立转发进程只搬请求字节。
- 无授权零改动仍拒绝；跨 dispatch/run/task、复制 `ca-*`、重放 `cs-*` 到新账本头均拒绝。
- 同派工冷重放成功且评审累计 1 次；round 2 累计采纳拒绝。
- baseline、workspace、declared、drawing pin、gate inputs、bundle/diff 漂移与预置假绿全部拒绝。
- `host_key` 锁临界区回归覆盖 Windows 共享违规风险；bundle/state 既有套件保持通过。

## 7. T02 使用顺序

1. 先提交并复核 B32 精确写集，确认 T02 五文件与累计 bundle/diff 字节不变。
2. 通过 `supervisor_preview.write_task_guidance` 修正终态指导：成功只写 `report.md` 首行 `STATUS: done`、不创建 `terminal.json`、退出 0；失败才 `STATUS: blocked` + `terminal.json` 的 `propose_pending`。
3.  supervised `task.activated` 退役旧 denied attempt 后，在最新账本头调用 `stage_cumulative_bundle`。
4. 启动官方督导与纯转发 orchestrator；T02 accepted 后立即暂停，禁止 T03 抢先派工。

## 8. astra r3 后的 F-06 定向修复裁定

`dispatch/M10/investigation-b32-r2.md` 的最终设计已关闭 F-04/F-05 与风险 6.1/6.2/6.3；astra r3 仅新增 **F-06 P1**：公开签发入口可接受未标记 baseline 并创建 `ca-*`，授权丢失后真实 delta 可回退普通发布。定向调查 `dispatch/M10/investigation-b32-f06.md` 已在仓外临时目录动态复现该覆写链。

督导采纳调查推荐的 **方案 B**，而非只补单点：

1. `authorize_cumulative_bundle` 前置校验 `bundle_sha256` 为 64 位小写 hex，并要求已验签 persisted baseline 的 `cumulative_bundle_sha256` 非空且逐字等于待授权摘要；不满足时在扫描工作树和创建 `ca-*` 前以 `E_REVIEW_RECORD_STALE /host-state` 拒绝。
2. `BundleProducer._snapshot` 删除“内存实例无标记则跳过摘要核对”的豁免；存在 `ca-*` 时，任何未标记或异值内存实例都必须拒绝。
3. 形成双向不变量：成功签发 `ca-*` 当且仅当签名 baseline 带同一累计摘要；可采纳 `ca-*` 的热/冷 producer 也必须带同一标记。无 `ca-*` 的普通派工仍按原逻辑处理零改动或真实 delta。

选择方案 B 的理由：比方案 A 多消除一个“磁盘带标记、内存实例无标记”的分裂窗口，代码反而更短；不新增记录、不改 state schema、不触碰 T02 冻结文件。写集仅 `src/codist/supervisor_bundle.py`（保持 400 行）与 `tests/test_supervisor_bundle.py`；`supervisor_bundle_state.py` 保持 398 行且本轮不改。

## 9. astra r4 后的 F-06 全矩阵闭合裁定

定向调查 `dispatch/M10/investigation-b32-f06-matrix.md` 穷举 persisted baseline 标记、内存 producer 标记与 `ca-*` 状态共 27 格，并动态复现两类剩余反例：

- 缺授权平面：persisted 有标记、内存无标记、`ca-*` 丢失，仍可普通回退覆盖累计包（astra r4 P1）。
- 有授权平面：`ca-*` 与内存标记同值，但 persisted baseline 被去掉标记、改异值、删除或改异身份，热实例仍可采纳，造成冷热分裂。

督导采纳 **方案 B（双向对称守卫）**：

1. 缺 `ca-*` 分支：内存标记非空，或 `load_persisted_baseline` 返回的记录含 `cumulative_bundle_sha256` 键，即在普通提取前拒绝。用“键存在”而非 `get(...) is not None`，兼防 `null` 篡改；`doc is None` 的普通未注册路径保持放行。
2. 有 `ca-*` 分支：在 root、round、identity 判序之后，要求内存标记等于授权摘要，且 persisted baseline 存在并带同一摘要；否则在扫描前拒绝。
3. 仅替换 `supervisor_bundle.py:259/:263` 两行，保持 400 行；state 两文件、T02 五文件与累计 bundle/diff 冻结。测试必须覆盖缺授权平面的未标记热实例与 persisted 同值/异值/null，及有授权平面的 persisted 无标记/异值/缺失/异身份，同时保留普通派工正例。

调查已在仓外临时目录预演两行补丁与 28 项回归全绿；本裁定结束后不再开第三轮独立调查，施工复跑后直接送 astra r5 终审。

## 10. astra r5 后的孤立 `bl-*` 修复与有界故障模型

astra r5 发现 `mreg-*` 丢失时 `load_persisted_baseline` 提前返回 `None`，掩盖同身份孤立 `bl-*` 的累计标记。最后审计 `dispatch/M10/investigation-b32-f06-orphan.md` 动态复现该路径，并确认活跃期唯一绑定派工身份的累计证据载体为 `{内存标记 M, 签名授权 ca-*, 签名基线 bl-*}`；`md/mr/m/mreg`、`pub-*`、`cs-*` 与账本 dispatch 事实均不能无误伤地区分后续合法普通派工。

督导采纳 **有条件 GO**：

1. 缺 `ca-*` 且内存无标记时，先读已提交 baseline；若返回 `None`，以 `MAX_BASELINE_BYTES` 直接验签同身份 `bl-*`，核对 `(task,dispatch_id,run_id)`。含 `cumulative_bundle_sha256` 键即拒绝；损坏、异身份同样拒绝。
2. 仅替换 `supervisor_bundle.py:259` 单行，保持 400 行；`:263`、state 两文件、T02 五文件与累计 bundle/diff 冻结。
3. 有界保证：`{M, ca-*, bl-*}` 至少存活其一时，累计派工不得回退普通发布。三者同时灭失且无内存标记时，现有冻结 schema 与 `baseline_doc=None` 普通契约信息论不可区分；该残余风险显式接受，不在本轮改 schema 或误伤普通派工。
4. 施工后补齐孤立 baseline 同值/异值/null/非法串、异身份无标记顶替、损坏签名、缺 key、有授权缺 mreg、普通未注册/`baseline_doc=None`/已注册普通派工回归，再送 astra r6 作为最后收敛点。
