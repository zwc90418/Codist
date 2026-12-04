# B32 F-06 最后定向调查：孤立签名基线与累计证据识别

## 结论

1. **Astra r5 表外 P1 已在仓外临时目录动态复现，并确认存在同源的「异身份无标记孤立 `bl-*` 顶替」旁路**：
   - 当 `ca-*` 缺失（`auth is None`）、热实例内存标记为 `None`（如 `other`）且提交记录 `mreg-*` 丢失时，[`HostBundleState.load_persisted_baseline`](../../src/codist/supervisor_bundle_state.py#L323-L327) 在第 `324` 行提前返回 `None`，不读取仍在磁盘上的同身份签名 `bl-*`。[`BundleProducer._snapshot`](../../src/codist/supervisor_bundle.py#L258-L260) 第 `259` 行遂放行普通 `_extract_snapshot`，在工作树存在真实改动时通过 [`publish_bundle`](../../src/codist/supervisor_bundle.py#L230-L233) 覆写原累计 `code-bundle.json` 与 `task.diff`（`bl-*` 带同值 `D`、异值 `"0"*64`、`null` 三例均实跑复现覆写并触发 1 次评审）。
   - 同源衍生缺口：若 `mreg-*` 与 `ca-*` 缺失且当前派工的 `bl-*` 文件名被同仓另一普通派工的合法签名无标记 `bl-*` 覆盖，因未核验孤立 `bl-*` 内部 `(task, dispatch_id, run_id)`，未打补丁实现同样放行覆写；修复时须对孤立 `bl-*` 同步执行 `limit=MAX_BASELINE_BYTES` 验签与三元身份核验。
2. **全量仓外状态与账本审计确认：活跃派工期内唯一绑定 `(task, dispatch_id, run_id)` 的累计证据载体仅有三项 `{内存标记 M, 签名授权 ca-*, 签名基线 bl-*}`**：
   - `md-*` / `mr-*` / `m-*` / `mreg-*`（[`codist/bundle-managed@1`](../../src/codist/supervisor_bundle_state.py#L315)）仅含 `{schema, task, dispatch_id, run_id, repo_id, mac}`，零累计字段；
   - 账本 `dispatch.requested` / `dispatch.started`（[`supervisor_wake.py:383-390`](../../src/codist/supervisor_wake.py#L383-L390)）零累计字段；
   - `pub-*`（[`supervisor_bundle_state.py:380-381`](../../src/codist/supervisor_bundle_state.py#L380-L381)）仅绑定前序发布 `(task, bundle_sha256)`，与同任务后续合法普通增量派工（如 [`test_supervisor_bundle.py:1073-1097`](../../tests/test_supervisor_bundle.py#L1073-L1097)、[`:1970-1978`](../../tests/test_supervisor_bundle.py#L1970-L1978)）逐字节同构；
   - `cs-*`（[`supervisor_bundle.py:157-165`](../../src/codist/supervisor_bundle.py#L157-L165)）按 `(task, expected_head)` 寻址，正式链路在 [`wrap_execute`](../../src/codist/supervisor_bundle.py#L395) 起 worker 前已 `unlink`，直接签发链路从不创建 `cs-*`。
3. **有界故障模型与不可能定理**：
   - 将原真值表中合并的 `P` 拆解为独立的 `R (mreg-I) × B (bl-I) × M × A` 四因子后，只要 `{M, ca-I, bl-I}` **至少存活其一**（覆盖全部非恶意单点丢失/回滚、以及 `{ca-I, mreg-I}` 或 `{M, ca-I}` 或 `{M, mreg-I}` 双点丢失，外加任意签名损坏/异身份篡改），均可 100% 在工作树扫描前 `fail-closed`。
   - 若要求**同时删除全部三项累计载体（`M=None` + 删 `ca-I` + 删 `bl-I`）**仍拒绝，则在冻结 `supervisor_bundle_state.py` 与 `supervisor_wake.py` schema 的前提下**信息论上不可能**：保留 `mreg/md/mr/m` 时与 `register_managed_dispatch(..., baseline_doc=None)` 公开契约逐字节不可区分；连 `mreg/md/mr/m` 一并删除时与既有 10+ 处未持久化注册的普通 `BundleProducer` 路径逐字节不可区分。
4. **推荐方案 A（增强身份与 `MAX_BASELINE_BYTES` 校验版，仅原地替换 [`src/codist/supervisor_bundle.py:259`](../../src/codist/supervisor_bundle.py#L259) 单行，保持 `400/400` 行，`supervisor_bundle_state.py` `398` 行零改动）**；收敛裁定为**有条件 GO（Conditional GO）**：在上述显式有界故障模型前提下可送 **astra r6** 作为最后收敛点，但**不给无条件 GO**（表外三载体全灭等残余边界见末节）。

---

## 动态复现与证据审计

### 1. 仓外临时目录动态复现事实（零触碰仓内文件）

在 `PYTHONDONTWRITEBYTECODE=1`、`python -X utf8 -B` 与仓外 `TemporaryDirectory` 中构造 [`test_supervisor_bundle.py:1383-1394`](../../tests/test_supervisor_bundle.py#L1383-L1394) 同构夹具（注册带标记 `prod`、签发 `ca-*`、原累计 `bundle.changed == ("src/thing.py", "src/undeclared.py")`、原 `code-bundle.json` SHA-256 `6d38be2fab538df2394d912fb999d46a7d9bd43134f47d1c42c8e558839af967`、原 `task.diff` SHA-256 `43cd5fe41417e4f9122c93f94088326a76296945b60701efd3e58eb75541d453`），随后同时 `unlink` 掉 `ca-*` 与 `mreg-*`（保留 `bl-*`、`md-*`、`mr-*`、`m-*`、`pub-*`），写入 `src/new.py` 并在同身份未标记实例 `other = BundleProducer(..., cumulative_bundle_sha256=None)` 上调用 `handle_request`：

| 孤立 `bl-*` 状态（`ca-*` 与 `mreg-*` 均已删除） | `load_persisted_baseline` / `recover()` | 当前 `:259` 实跑结果 | 磁盘副作用实测 |
|---|---|---|---|
| `bl-*` 含同值标记 `D`（Astra r5 P1 原型） | `None` / `None` | **错误放行**（进 `:260` `_extract_snapshot`） | `changed` 被替换为 `("src/new.py",)`；`code-bundle.json` 覆写为 `1114e1f0…`；`task.diff` 覆写为 `57aa2dc1…`；写入 `adm-*`/`rd-*`/`rdc-*`，`review_calls=1` |
| `bl-*` 含异值标记 `"0"*64` | `None` / `None` | **错误放行** | 同上覆写原累计包与 diff，`review_calls=1` |
| `bl-*` 含 `"cumulative_bundle_sha256": null` | `None` / `None` | **错误放行** | 同上覆写原累计包与 diff，`review_calls=1` |
| `bl-*` 被同仓异身份（`run_id="other-run"`）无标记签名 `bl-*` 顶替 | `None` / `None` | **错误放行** | 同上覆写原累计包与 diff，`review_calls=1` |

复现前后核验仓内 `supervisor_bundle.py`（`244889bd…`，400 行）、`supervisor_bundle_state.py`（`9c4de131…`，398 行）及 T02 冻结七项文件 SHA-256 完全未变。

### 2. 仓外签名状态与账本全量证据审计

审计 `src/codist/supervisor_bundle.py` 与 `src/codist/supervisor_bundle_state.py` 中全部 11 类签名记录及账本 `dispatch.*` 事件，当 `ca-*`、内存标记 `M`、`mreg-*` 同时缺失时，各记录对「当前派工 `I = (task, dispatch_id, run_id)` 原属累计派工」的可识别性如下：

| 证据项 | 寻址键与 Schema（`file:line`） | 写入时机与字段内容 | 能否在 `ca-*` / `M` / `mreg-*` 缺失时无误伤识别累计派工 `I` |
|---|---|---|---|
| **`bl-*`** | `state_name("bl", task, did, rid)` · `codist/bundle-baseline@1`（[`supervisor_bundle_state.py:320`](../../src/codist/supervisor_bundle_state.py#L320)、[`supervisor_bundle.py:308`](../../src/codist/supervisor_bundle.py#L308)） | `register_managed_dispatch` 在 `mreg-*` 之前落盘；累计派工必含 `"cumulative_bundle_sha256"` 键，普通派工不含该键 | **能（唯一精确持久证据）**：绑定三元身份 `I` 且带 HMAC 签名，直接区分累计基线与普通基线，零误伤 |
| **`md-*` / `mr-*` / `m-*`** | `md-(did)`、`mr-(rid)`、`m-(task,did,rid)` · `codist/bundle-managed@1`（[`supervisor_bundle_state.py:315-318`](../../src/codist/supervisor_bundle_state.py#L315-L318)） | 注册首步落盘；仅含 `{schema, task, dispatch_id, run_id, repo_id, mac}` | **否（无累计位）**：只证明 `I` 调过 `register_managed_dispatch`，与普通已注册派工及 `baseline_doc=None` 完全同构 |
| **`cs-*`** | `state_name("cs", task, head)` · `codist/bundle-cumulative-stage@1`（[`supervisor_bundle.py:157-165`](../../src/codist/supervisor_bundle.py#L157-L165)） | `stage_cumulative_bundle` 按账本 `head` 写入；[`wrap_execute:389`](../../src/codist/supervisor_bundle.py#L389) 先转写进 `bl-*`，[`:395`](../../src/codist/supervisor_bundle.py#L395) 起 worker 前即 `unlink`；直接签发不写 `cs-*` | **否（活跃期已删除）**：worker 运行及自审请求到达时 `cs-*` 已被 `:395` 删除（[`test_supervisor_bundle.py:870`](../../tests/test_supervisor_bundle.py#L870) 明文断言不存在）；且旧 head 残留未消费 `cs-*` 不能阻塞后续新 head 的普通派工（[`:1448-1462`](../../tests/test_supervisor_bundle.py#L1448-L1462)） |
| **`pub-*`** | `state_name("pub", task, bundle_sha256)` · `codist/bundle-publish@1`（[`supervisor_bundle_state.py:380-381`](../../src/codist/supervisor_bundle_state.py#L380-L381)） | 前序发布落盘；含 `{task, dispatch_id: D_prev, run_id: R_prev, bundle_sha256, request_sha256}` | **否（属前序派工，不绑定 `I`）**：同任务前序已发布累计/普通包后，后续合法普通派工在首次发布前磁盘同样存在 `code-bundle.json` 与 `pub-*`（[`test_supervisor_bundle.py:1074-1096`](../../tests/test_supervisor_bundle.py#L1074-L1096)、[`:1970-1978`](../../tests/test_supervisor_bundle.py#L1970-L1978)），据 `pub-*` 拒绝会直接误杀普通返修/增量派工 |
| **账本 `dispatch.*`** | `ledger/current.jsonl` · `dispatch.requested` / `dispatch.started`（[`supervisor_wake.py:383-390`](../../src/codist/supervisor_wake.py#L383-L390)、[`supervisor_bundle_state.py:171-187`](../../src/codist/supervisor_bundle_state.py#L171-L187)） | 督导派发时落账；仅含 `target`、`worker_type="code"`、`stage="build"`、`runner`、`prompt_sha256`、`config_digest` | **否（无累计位，且未注册单测亦必写账本）**：[`handle_request:301`](../../src/codist/supervisor_bundle.py#L301) 强制校验活跃账本派工，10+ 处未持久化注册的普通单测均写入相同 `dispatch.requested`/`started` |
| **`rb-*` / `adm-*` / `rd-*` / `rdc-*`** | 首绑/准入/轮次声明与完成记录（[`supervisor_bundle_state.py:328-398`](../../src/codist/supervisor_bundle_state.py#L328-L398)） | 首次 `_produce_with_key` 进入后才依次生成 | **首轮准入前均不存在**；若首轮已完成准入，既有 `check_round_consistency`（[`:335-356`](../../src/codist/supervisor_bundle_state.py#L335-L356)）与 `bind_round_request`（[`:372-373`](../../src/codist/supervisor_bundle_state.py#L372-L373)）已锁定首轮重放，而第 2/3 轮仍依赖 `bl-*` / `ca-*` / `M` 拦截 |

---

## 有界故障模型

### 1. 修正后的四因子状态模型（拆解原 `P` 为 `R × B`）

前序矩阵调查（[`investigation-b32-f06-matrix.md:21-22`](../../dispatch/M10/investigation-b32-f06-matrix.md#L21-L22)）以 `load_persisted_baseline` 返回值定义持久化因子 `P`，将 `mreg-I` 缺失统归为 `P0b = 无`，遮蔽了 `(R = 无, B = 含累计标记)` 的组合。修正后对派工身份 `I = (task, dispatch_id, run_id)` 定义独立四因子 `R × B × M × A`：

- **`R`（`mreg-I` 提交记录）**：`R0`（缺失） / `R1`（验签通过且同身份 `I`） / `R_bad`（JSON 损坏、未签名、HMAC 失败、异 schema/repo 或异身份）；
- **`B`（`bl-I` 持久化基线）**：`B0`（缺失） / `B_ord`（验签通过、同身份 `I` 且**不含** `"cumulative_bundle_sha256"` 键） / `B_cum(D)`（同身份且标记 `== D`） / `B_cum(other)`（同身份且含 `"cumulative_bundle_sha256"` 键，值为 `D' != D`、`null` 或非法类型） / `B_bad`（损坏、未签名、HMAC 失败、超 `MAX_BASELINE_BYTES`、`host.key` 丢失或**异身份**）；
- **`M`（内存 `BundleProducer.cumulative_bundle_sha256`）**：`M0`（`None`） / `M(D)` / `M(D')`；
- **`A`（`ca-I` 授权记录）**：`A0`（缺失） / `A(I, D)`（`round == 1` 且验签同身份 `I`、摘要 `D`） / `A_bad`（损坏/HMAC 失败/`round != 1`/异身份/异摘要）。

在此四因子空间中，**全空间仅允许两类合法运行态**，其余全部在 `_scan_worktree` 前拒绝：
1. **普通派工平面**（`A = A0` 且 `M = M0` 且 `R ∈ {R0, R1}` 且 `B ∈ {B0, B_ord}`）：涵盖真正未注册普通实例 `(R0, B0)`、已注册普通派工 `(R1, B_ord)`、`baseline_doc=None` 契约 `(R1, B0)` 及仅丢 `mreg-I` 的普通无标记基线 `(R0, B_ord)`；
2. **累计采纳平面**（`A = A(I, D)` 且 `M = M(D)` 且 `R = R1` 且 `B = B_cum(D)`，且材料/门禁零漂移）：唯一合法累计 round-1 采纳路径（冷恢复 `BundleProducer.recover` 同样维持 `R = R1` 提交门槛）。

### 2. 故障保证边界与三载体全灭的不可能证明

- **保证闭合的故障范围（Fail-Closed 保证域）**：
  1. **任意非恶意单点丢失、截断、回滚或异身份错配**：单删 `ca-I`、单删 `mreg-I`、单删 `bl-I`、单删 `host.key`、单丢热实例内存标记 `M`、或单处记录回滚/损坏，均满足 `{M, ca-I, bl-I}` 至少存活两项（或冷桥因缺 `mreg-I`/`bl-I` 在 [`supervisor_bundle.py:360`](../../src/codist/supervisor_bundle.py#L360) 报 `E_FIELD_MISSING`），**100% 扫描前拒绝**；
  2. **跨两处丢失的高危组合**：包括 Astra r5 的 **`M=None` + 删 `ca-I` + 删 `mreg-I`**（仅剩孤立 `bl-I`），以及 **`ca-I` 在场 + 删 `mreg-I`**、**`M=D` + 删 `ca-I` + 删 `bl-I`** 等，只要 `{M, ca-I, bl-I}` 尚存任一载体，**100% 扫描前拒绝**；
  3. **正式运行态操作系统级防删护栏**：[`wrap_execute`](../../src/codist/supervisor_bundle.py#L384-L395) 在子进程执行全期通过 [`lock_key_for_child`](../../src/codist/supervisor_bundle_state.py#L263-L272) 对 `host.key`（独占 `share=0`）及 `md-*`、`mr-*`、`m-*`、`bl-*`、`mreg-*`、`ca-*`、`pub-*` 持有只读句柄（`share=FILE_SHARE_READ`，不含 `FILE_SHARE_DELETE`），并在内存 `_ACTIVE_PRODUCERS` 中持有带标记 `producer`（`M = digest`）。
- **不可识别边界（为什么现有冻结格式不可能防御「`M` + `ca-I` + `bl-I` 三者同时灭失」）**：
  - **状态不可区分性 ①（保留 `md/mr/m/mreg`，同时抹除 `M`、`ca-I`、`bl-I`）**：此时磁盘状态集合为 `{md-I, mr-I, m-I, mreg-I, pub-(task, D), ledger dispatch.requested/started}`，与调用公开 API `st.register_managed_dispatch(task, did, rid, baseline_doc=None)`（[`supervisor_bundle_state.py:314`](../../src/codist/supervisor_bundle_state.py#L314)）后在已有前序发布包的任务上运行普通 `BundleProducer` 的磁盘与账本字节**逐位完全相等**。在不修改冻结文件 `supervisor_bundle_state.py` 为 `codist/bundle-managed` 增加累计位的前提下，任何判定函数若拒绝后者必破坏 `baseline_doc=None` 契约，若放行前者则无法拦截三载体全灭。
  - **状态不可区分性 ②（连同 `md/mr/m/mreg` 一并抹除，仅剩 `host.key`、`pub-(task, D)` 与账本）**：此时与既有离线套件中未调用 `register_managed_dispatch` 的普通 `BundleProducer`（如 [`test_supervisor_bundle.py:1970-1978`](../../tests/test_supervisor_bundle.py#L1970-L1978) 在前序包存在时执行第二轮普通派工）**逐位完全相等**。在不修改冻结文件 `supervisor_wake.py` 向账本 `dispatch.requested` 注入累计字段且废弃无持久化基线测试路径前，同样不存在无误伤判定器。
  - **可接受边界结论**：要求非恶意故障模型覆盖「全部单点故障 + 任意保留至少一项 `{M, ca-I, bl-I}` 的多点故障 + 冷启动缺失 `mreg-I`/`bl-I` 拒绝 + 运行期句柄防删锁」，将「进程外注入无内存标记热实例 **且** 同时精准抹除 `ca-I` 与 `bl-I` 两份签名文件」显式划归超出单点非恶意故障模型的残余边界，工程与安全口径诚实自洽。

---

## 方案对比与推荐

| 维度 | 方案 A（推荐 · 增强身份与 `MAX_BASELINE_BYTES` 版） | 方案 B（A + 基于 `md/mr/m` 或 ledger 的 managed 拒绝） | 方案 C（改 `MANAGED_SCHEMA` / 账本写累计位） |
|---|---|---|---|
| **核心机制** | 缺 `ca-*` 且 `M is None` 时，先调 `load_persisted_baseline`；若返回 `None`，直接以 `limit=MAX_BASELINE_BYTES` 验签读取同身份 `bl-*`，核验三元身份后若含 `"cumulative_bundle_sha256"` 键即拒 | 在方案 A 基础上，若 `bl-*` 也为 `None`，但存在 `md/mr/m` 或 `classify_managed_dispatch == MANAGED`（含账本 `dispatch.requested`），即按缺失基线拒绝 | 在 `mreg/m/md/mr`（`MANAGED_SCHEMA@2`）或账本 `dispatch.requested` 中冗余写入 `is_cumulative` 布尔位 |
| **孤立 `bl-*` P1（同值/异值/`null`）** | **完全关闭**（扫描前报 `STALE /host-state`） | 完全关闭 | 完全关闭 |
| **异身份/损坏孤立 `bl-*`** | **完全关闭**（`_read_signed` 拦损坏/伪造签名；显式三元核对拦同仓异身份无标记 `bl-*` 顶替） | 完全关闭 | 完全关闭 |
| **普通未注册派工兼容性** | **零误伤**（`st_dir` 不存在或无 `mreg`/`bl` 时两次 `lexists` 均返回 `None`，不建目录、不建 `host.key`） | **严重误伤**：若按 ledger `MANAGED` 判据，直接打挂 [`test_supervisor_bundle.py:249,382,1604,1726,1860,1971`](../../tests/test_supervisor_bundle.py#L249) 与 [`test_supervisor_bundle_state.py:443,604,888,899,942,1019,1042`](../../tests/test_supervisor_bundle_state.py#L443) 共 10+ 处既有测试 | 视实现而定 |
| **`baseline_doc=None` 公开契约** | **完全保留**（`mreg-*` 存在且无 `bl-*` 时放行普通提取；冷 `recover()` 仍返回 `None`） | **破坏契约**：若按 `md/mr/m/mreg` 存在但缺 `bl-*` 拒绝，直接违反 [`register_managed_dispatch(..., baseline_doc=None)`](../../src/codist/supervisor_bundle_state.py#L314)；若仅拦「有 `md/mr/m` 无 `mreg`」，则仍拦不住「留 `mreg` 删 `ca+bl`」的双点删除，收益不闭合且占行 | 需改公开 API 入参 |
| **行数 `≤ 400` 与 state 冻结** | **`supervisor_bundle.py` `400 → 400` 行（净增 0 行）**；`supervisor_bundle_state.py` 零改动 | 增加额外分支与 I/O，且无法在 400 行与契约兼容间两全 | **违反冻结红线**：须改冻结的 `supervisor_bundle_state.py` 和/或 T02 冻结文件 `supervisor_wake.py` |
| **结论** | **唯一满足全部契约与冻结约束的精确解** | **不推荐**（误伤既有路径 / 破坏 `baseline_doc=None`） | **不可行**（触碰冻结文件与 schema 升版） |

> **关键实现避坑说明**：朴素版方案 A 若只写 `st._read_signed(_state_name("bl", ...), expected_schema=_state.BASELINE_SCHEMA)` 会引入两处隐蔽缺陷：① `_read_signed` 默认 `limit=MAX_STATE_BYTES`（64 KiB），大仓基线（如 12,818 文件夹具）会误报超限，**必须显式传 `limit=_state.MAX_BASELINE_BYTES`（16 MiB）**；② `_read_signed` 不校验 `(task, dispatch_id, run_id)`，**必须显式补齐三元身份核验**以防异身份无标记 `bl-*` 顶替。推荐版方案 A 已同时消除这两处隐患。

---

## 最小修复设计

### 1. 精确代码改动（仅改 `src/codist/supervisor_bundle.py:259` 单行）

保持 [`src/codist/supervisor_bundle.py`](../../src/codist/supervisor_bundle.py#L257-L264) 总行数 **`400` 行**（UTF-8 `splitlines()` 净增 `0` 行），第 `263` 行有授权守卫与 [`BundleProducer.recover`](../../src/codist/supervisor_bundle.py#L251-L256) 对 `mreg-*` 的提交门槛原字保留，仅替换第 `259` 行：

```diff
--- a/src/codist/supervisor_bundle.py
+++ b/src/codist/supervisor_bundle.py
@@ -256,8 +256,8 @@
         return cls(resolved, task=task, dispatch_id=dispatch_id, run_id=run_id, baseline=RoundBaseline(resolved, doc["mode"], files, task, snap_dir=st.blob_dir(create=False)), declared=decl, max_rounds=max_rounds, gates=gates, state=st, cumulative_bundle_sha256=doc.get("cumulative_bundle_sha256"))
     def _snapshot(self, st: _state.HostBundleState, round_num: int) -> tuple[tuple[Any, ...], PublishedBundle | None, str]:
         if (auth := st._read_signed(_state_name("ca", self.task, self.dispatch_id, self.run_id), expected_schema=_CUMULATIVE_AUTH)) is None:
-            if self.cumulative_bundle_sha256 is not None or ((doc := st.load_persisted_baseline(self.task, self.dispatch_id, self.run_id)) is not None and "cumulative_bundle_sha256" in doc): raise _err(code_bundle.STALE, "/host-state", "cumulative baseline marker requires dispatch authorization")
+            doc = None if self.cumulative_bundle_sha256 is not None else (doc if (doc := st.load_persisted_baseline(self.task, self.dispatch_id, self.run_id)) is not None else st._read_signed(_state_name("bl", self.task, self.dispatch_id, self.run_id), expected_schema=_state.BASELINE_SCHEMA, limit=_state.MAX_BASELINE_BYTES)); _reject_if(doc is not None and (doc.get("task"), doc.get("dispatch_id"), doc.get("run_id")) != (self.task, self.dispatch_id, self.run_id), "/host-state", "persisted baseline identity mismatch", code_bundle.STALE); _reject_if(self.cumulative_bundle_sha256 is not None or (doc is not None and "cumulative_bundle_sha256" in doc), "/host-state", "cumulative baseline marker requires dispatch authorization", code_bundle.STALE)
             snap = _extract_snapshot(self.root, self.baseline, task=self.task); return snap, None, self._material_key(snap)
         _reject_if(self.root != self.baseline.root, "/root", "baseline root mismatch"); _reject_if(round_num != 1, "/round", "cumulative bundle authorization only admits round 1")
```

### 2. 精确判序、错误码/路径与无副作用保证

在缺 `ca-*` 分支（`:258` `auth is None`，先验签 `ca-*` 损坏情况）：
1. **内存标记短路**：若 `self.cumulative_bundle_sha256 is not None`，零磁盘读取，直接抛 `E_REVIEW_RECORD_STALE: /host-state: cumulative baseline marker requires dispatch authorization`。
2. **已提交基线优先（`mreg-*` 在场）**：调用 `st.load_persisted_baseline(task, dispatch_id, run_id)`（[`supervisor_bundle_state.py:323-327`](../../src/codist/supervisor_bundle_state.py#L323-L327)）：
   - `mreg-*` 损坏/未签名/HMAC 失败 → `E_REVIEW_RECORD_STALE /host-state`；
   - `mreg-*` 异身份 → `E_REVIEW_RECORD_STALE: /host-state: committed managed record identity mismatch`；
   - `bl-*` 在场时返回已核验身份的 `doc`（短路跳过二次读取 `bl-*`）。
3. **孤立 `bl-*` 兜底验签（`load_persisted_baseline` 返回 `None` 时）**：调用 `st._read_signed(_state_name("bl", ...), expected_schema=_state.BASELINE_SCHEMA, limit=_state.MAX_BASELINE_BYTES)`：
   - 若 `st_dir` 或 `bl-*` 不存在（真正未注册普通实例或 `baseline_doc=None`）→ `create=False` 立即返回 `None`，不建目录、不建 `host.key`；
   - 若孤立 `bl-*` 损坏 / 未签名 / HMAC 失败 / 异 schema / 异 `repo_id` / 缺 `host.key` / 超 `16 MiB` → `E_REVIEW_RECORD_STALE /host-state`；
   - 若孤立 `bl-*` 内部 `(task, dispatch_id, run_id)` 不匹配 → `E_REVIEW_RECORD_STALE: /host-state: persisted baseline identity mismatch`（与 `load_persisted_baseline:326` 同码、同路径、同文案）；
   - 若 `doc` 含 `"cumulative_bundle_sha256"` 键（同值 `D`、异值 `D'`、`null` 或任意非法值）→ `E_REVIEW_RECORD_STALE: /host-state: cumulative baseline marker requires dispatch authorization`。
4. **普通放行**：仅当 `M is None` 且 `doc` 为 `None` 或同身份无标记普通 `bl-*` 时，进入 `:260` `_extract_snapshot`（零改动报 `E_FIELD_OUT_OF_RANGE /changed`，真实 delta 正常发布）。
5. **副作用时序**：上述全部拒绝均发生在 `_scan_worktree`、`_materialize_snapshot`、门禁执行、`_claim_admission`（零 `adm-*`）、`publish_bundle`（原累计 `code-bundle.json` 与 `task.diff` 字节不变）、`claim_round_invocation`（零 `rd-*`）与 `invoke_review`（零评审调用）之前。

---

## 测试矩阵与写集

### 1. 离线确定性测试矩阵（已在仓外临时副本实跑全绿）

| 编号 | 场景分类 | 前置状态构造 | 精确断言（复用 [`:1029`](../../tests/test_supervisor_bundle.py#L1029) `_assert_b32_pre_scan_rejection`） |
|---|---|---|---|
| **T-01** | **Astra r5 P1 核心回归**：`mreg-*` 丢失 + 孤立 `bl-*` 含同值 / 异值 / `null` / 非法串标记 | 注册带标记 `prod` 并签发 `ca-*` → 改写 `bl-*` 的 `cumulative_bundle_sha256` 为 `D`、`"0"*64`、`None`、`"not-hex"` → 删除 `ca-*` 与 `mreg-*`（先断言 `load_persisted_baseline is None` 且 `recover() is None`）→ 写入 `src/new.py` → 调用未标记 `other.handle_request` | 抛 `^E_REVIEW_RECORD_STALE: /host-state: cumulative baseline marker requires dispatch authorization$`；`_scan_worktree` 0 次；`adm-*` 为 `None`；`rd-*` 为 `None`；`review_call` 0 次；原累计 `code-bundle.json` 与 `task.diff` 字节不变 |
| **T-02** | **异身份孤立 `bl-*` 回归**（含无标记顶替与有标记异身份） | 同上删除 `ca-*` 与 `mreg-*`，将 `bl-*` 重签为 `run_id="other-run"`（分别测**去掉** `cumulative_bundle_sha256` 的无标记顶替与保留标记两例）→ `other.handle_request` | 抛 `^E_REVIEW_RECORD_STALE: /host-state: persisted baseline identity mismatch$`；扫描 0 次、零 `adm-*`/`rd-*`、评审 0 次、原累计字节不变 |
| **T-03** | **损坏 / 未签名 / 伪造签名 / 异 schema / 缺 `host.key` 孤立 `bl-*`** | 同上删除 `ca-*` 与 `mreg-*`，分别将 `bl-*` 置为截断 JSON、无 `"mac"` JSON、篡改 `"mac":"0"*64`、`MANAGED_SCHEMA` 重签、以及删 `host.key` → `other.handle_request` | 抛 `E_REVIEW_RECORD_STALE /host-state`；扫描 0 次、零 `adm-*`/`rd-*`、评审 0 次、原累计字节不变 |
| **T-04** | **有授权平面补锁**：`ca-*` 合法在场 + `M == D` + 删 `mreg-*`（孤立同值 `bl-*` 仍在） | 在 [`test_b32_authorization_requires_matching_persisted_marker`](../../tests/test_supervisor_bundle.py#L1352-L1378) 增加 `"missing mreg"` 子例：删除 `mreg-*` 保留 `ca-*` 与 `bl-*` → `prod.handle_request` | 抛 `^E_REVIEW_RECORD_STALE: /host-state: cumulative authorization does not match baseline marker$`；扫描 0 次、零 `adm-*`/`rd-*`、评审 0 次 |
| **T-05** | **普通正例无误伤矩阵**（3 类无授权普通路径） | 在已存在前序累计 `pub-*` 与 `code-bundle.json` 的夹具上，分别构造：① **真正未注册普通实例**（不调 `register_managed_dispatch`）；② **`register_managed_dispatch(..., baseline_doc=None)`**；③ **已注册普通派工**（含 `mreg-*` 在场 [`:1073`](../../tests/test_supervisor_bundle.py#L1073) 与删 `mreg-*` 留同身份无标记 `bl-*`） | 零改动报 `/changed: no real workspace changes since round baseline`；写入 `src/delta_ok.py` 后成功提取发布 `("src/delta_ok.py",)`，`adm-*`/`rd-*`/`rdc-*` 完整，`review_call` 精确 1 次 |
| **T-06** | **既有 22 + 7 回归套件** | 仓外临时目录挂载单行补丁实跑 `tests.test_supervisor_bundle`（22 项）与 `tests.test_supervisor_bundle_state`（7 项，含 [`:570-571`](../../tests/test_supervisor_bundle_state.py#L570-L571) `recover()` 缺 `mreg-*` 返回 `None`） | **22 + 7 全部 `OK`**（退出码 `0`） |

### 2. 精确写集与冻结边界

| 文件 / 路径 | 允许改动 | 行数预算 | 约束说明 |
|---|---|---:|---|
| [`src/codist/supervisor_bundle.py`](../../src/codist/supervisor_bundle.py) | **是** | **`400 → 400` 行** | 仅替换第 `259` 行单行，净增 `0` 行；`codist.arch check arch/ARCH-0001.md` 维持 `arch.line_limit: 400` 通过 |
| [`tests/test_supervisor_bundle.py`](../../tests/test_supervisor_bundle.py) | **是** | `2051 → ~2095` 行 | 落入 T-01 至 T-05 子用例，不删改、不弱化既有 22 项断言 |
| [`src/codist/supervisor_bundle_state.py`](../../src/codist/supervisor_bundle_state.py) | **否（冻结）** | `398 → 398` 行 | 维持 SHA-256 `9c4de131…` 零改动 |
| [`tests/test_supervisor_bundle_state.py`](../../tests/test_supervisor_bundle_state.py) | **否（冻结）** | `1155 → 1155` 行 | 维持 SHA-256 `c4347a69…` 零改动，原样复跑 7 项全绿 |
| **T02 冻结七项与禁止写集** | **严禁触碰** | `0` 改动 | `dispatch/DRW-0059/T02/{code-bundle.json,task.diff}`、`supervisor.py`、`supervisor_authority.py`、`supervisor_resume.py`、`supervisor_wake.py`、`test_supervisor_resume.py`、`worker.py`、`ledger/**`、`**/REGISTRY.json`、`drawings/**`、`reviews/**` 零改动 |

---

## go/no-go 与残余风险

### 1. 收敛裁定：**有条件 GO（Conditional GO）—— 不给无条件 GO**

- **裁定结论**：在督导与评审显式采纳上文「**三项绑定累计证据载体 `{内存标记 M, 签名授权 ca-I, 签名基线 bl-I}` 至少存活其一（含全部非恶意单点故障与 `ca-I + mreg-I` 等双点丢失）**」的有界故障模型前提下，按本报告替换 `supervisor_bundle.py:259` 单行并补齐 T-01～T-05 回归后，**可送交 astra r6 作为 F-06 最后收敛点**。
- **不给无条件 GO 的原因**：若评审口径超出上述有界故障模型，要求在**冻结 `supervisor_bundle_state.py` 与 `supervisor_wake.py` schema** 的同时，还能防御「全部累计证据载体被同时抹除」，则存在下述信息论上不可消除的表外反例，强行在 `supervisor_bundle.py` 打补丁只会误伤既有普通派工或违反公开契约。

### 2. 显式残余风险与表外边界清单

1. **R-1（三项累计载体同时灭失：`M=None` + 删 `ca-I` + 删 `bl-I`）**：
   - 若保留 `mreg-I`/`md-I`/`mr-I`/`m-I`，磁盘与账本状态同 `register_managed_dispatch(..., baseline_doc=None)` 逐位一致；若连 `mreg-I`/`md-I`/`mr-I`/`m-I` 一并删除，磁盘与账本状态同未持久化注册的普通 `BundleProducer` 逐位一致。两类子态在现有 schema 下无法无误伤拒绝。
   - **生产缓解**：正式 `wrap_execute` 内存 `_ACTIVE_PRODUCERS` 仅挂载 `M = digest` 实例，子进程运行期 `bl-I`/`mreg-I`/`ca-I` 均由 `lock_key_for_child` 锁定防删；一旦进程重启丢失 `M`，冷桥 `HostReview._wrapped_run` 经账本判为 `MANAGED` 并调 `BundleProducer.recover()`，缺 `bl-I` 或 `mreg-I` 即以 `E_FIELD_MISSING /dispatch` 拒绝。若未来里程碑需闭合此边界，须升版 `MANAGED_SCHEMA` 或在账本 `dispatch.requested` 记录累计模式位。
2. **R-2（绕过 `wrap_execute` 手工暂存 `cs-*` 后直接起未标记实例，或起 worker 前崩溃且同时删 `bl-I`）**：
   - 正式 `start_dispatch` 在写 `dispatch.requested` 前已由 `wrap_execute` 落盘带标记 `bl-I`，且起 worker 前已 `unlink` `cs-*`；仅当完全绕过 `wrap_execute`（手工 `stage_cumulative_bundle` + 手工写账本 + 手工构造无标记未注册 `BundleProducer`）或崩溃窗口内再删 `bl-I` 时，`cs-(task, head)` 才会孤立残留。因 `_snapshot` 普通路径不强依赖账本存在且不能受旧 head 残留 `cs-*` 阻塞，本轮不额外扫账本反查 `cs-*`。
3. **R-3（直接调用 `BundleProducer.produce` / `handle_request` 未经 `HostReview._wrapped_run` 时不扫 `md-*/mr-*/m-*`）**：
   - `HostReview._wrapped_run`（[`:356`](../../src/codist/supervisor_bundle.py#L356)）已调 `classify_managed_dispatch` 拦截 `md-*/mr-*/m-*` 损坏或身份冲突；直接调用 `BundleProducer` 入口仅核验 `ca-*`、`mreg-*` 与 `bl-*`，因 `md/mr/m` 不含累计位，不影响 `{M, ca-I, bl-I}` 存活时的累计保护。
4. **R-4（既有已知时序特性 · 非新增缺口）**：
   - 如 Astra r5 第 4 项已确认：首轮请求 `rb-*` 请求字节首绑（[`:274`](../../src/codist/supervisor_bundle.py#L274)）位于 `_snapshot` 守卫之前；有授权平面下仅磁盘制品摘要被篡改（`#27` 子例）仍在 `_scan_worktree` 之后的 `_verify_cumulative`（[`:266 → :151`](../../src/codist/supervisor_bundle.py#L151)）报 `E_REVIEW_RECORD_STALE /artifact`。
