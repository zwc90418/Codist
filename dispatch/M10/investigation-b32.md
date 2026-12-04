# B32 独立调查：零改动受管派工如何合法采纳宿主累计 bundle

## 结论

**推荐方案 A（`BundleProducer` 增加宿主独占签名的“显式宿主累计包采纳”路径）**：仅改 `src/codist/supervisor_bundle.py`（维持 `400 → ≤400` 行硬顶）与 `tests/test_supervisor_bundle.py`（与 `toolfix-b26` 提交 `e1119a0f` 同构，无需改 `supervisor_bundle_state.py` 或 `DRW-0059.md`），即可在完整保留材料键八维绑定、隔离只读门禁复核、旧报告 `stale` 判定、同请求字节幂等、未知轮次禁重跑及真实桥/worker 自动收据的前提下，合法放行零改动证据收尾轮并保持当前五文件累计 `code-bundle.json`（`0e664055…`）逐字节不变。

---

## 事实链

### 1. 现场已核实事实与失败回执字段

| 对象 | 实测事实 / SHA-256 / 关键字段 | 可复核位置 / 命令 |
|---|---|---|
| 累计正式报告 | `reviews/DRW-0059.T02.cumulative-r2.json`（`13,446 B`，SHA-256 `fb9d8fb8508c5ca1c7565872d3216eeb8a4ce4b742aa24c058400b4d3518c48d`）：`conclusion="pass-with-notes"`，`F-01`(P1)/`F-02`(P2) `resolved`，`F-03`/`F-04`(P2) `open`（未声明接线披露）；但 `at="unspecified"` 且 `rubric.lenses.dispatch_id="D-349f462a398b4233a251f54da86706c1"`，不能直接过新派发的 `submit._release_basis`（[submit.py:195-199](file:///F:/codist/src/codist/submit.py#L195-L199)）与 `dispatch_id` 校验（[cross_dispatch_prior.py:184-186](file:///F:/codist/src/codist/cross_dispatch_prior.py#L184-L186)）。 | `python -X utf8 -c "import hashlib,pathlib; print(hashlib.sha256(pathlib.Path('reviews/DRW-0059.T02.cumulative-r2.json').read_bytes()).hexdigest())"` |
| 宿主累计产包与发布记录 | `dispatch/DRW-0059/T02/code-bundle.json`（`1,492 B`，SHA-256 `0e664055a3d9263dff9e9c2ae902f44b0349798701ed25114c0c15e09ca46152`），绑定 `task.diff`（`110,451 B`，SHA-256 `10eeebe0b10d2bb80f12015edb702f4c104610d6a7b98ca19e7ca1ec3da09432`）与冻结五文件（`declared=3`、`changed=5`、`undeclared=["src/codist/supervisor.py","src/codist/supervisor_authority.py"]`）；发布记录 [host-cumulative-publish-r2.json:1-66](file:///F:/codist/dispatch/DRW-0059/T02/run/host-cumulative-publish-r2.json#L1-L66)（SHA-256 `c94da811c8c6575fffac7aebe5cd28fda58a561a8483bfbb90582b1e77b97656`），宿主状态目录中已落签名记录 `pub-f4a721b10be5f01e8263e36ac1e4c36d.json`（`schema="codist/bundle-publish@1"`, `task="DRW-0059/T02"`, `bundle_sha256="0e664055…"`, `request_sha256=""`）。 | `python -X utf8 -c "from codist import code_bundle; print(code_bundle.verify_bundle('.', 'dispatch/DRW-0059/T02/code-bundle.json')[1])"` |
| 零改动收尾轮请求与失败回执 | 派工 `D-f1e67c04e7824004ac8f09c496f8670c` / run `5f3c01c169964e5c86f1ca3646e97690`（账本 `seq=1741..1743`，终态 `propose_pending`，`seq=1744` `decision="denied"`）。请求 [review-request-1.json:1-7](file:///F:/codist/dispatch/DRW-0059/T02/review-request-1.json#L1-L7)（SHA-256 `a89b35c08a8dcf08f9d91c2ffe396353300e8f6da3f3c68a6588f194e24e0369`）；回执 [review-result-1.json:1-32](file:///F:/codist/dispatch/DRW-0059/T02/review-result-1.json#L1-L32)（SHA-256 `b8f8e0401d3d5370299fcee891cc2b7e0a3ad2a56c47865c1bd543af97069d97`）：`schema="codist/review-bridge-result@1"`, `ok=false`, `status="failed"`, `code="E_FIELD_OUT_OF_RANGE"`, `error_kind="input_error"`, `reason="input_incomplete"`, `exit_code=2`, `message="no real workspace changes since round baseline"`, `report=null`, `report_sha256=null`, `round=1`。 | [review-result-1.json:2-31](file:///F:/codist/dispatch/DRW-0059/T02/review-result-1.json#L2-L31)、[report.md:18-24](file:///F:/codist/run/workers/5f3c01c169964e5c86f1ca3646e97690/report.md#L18-L24) |
| 当前宿主门禁与测试基线 | 实测 `supervisor_bundle._collect_default_facts` 在当前仓返回 `{'arch_check': {'exit': 0}, 'tests': {'exit': 0}}`（`C-04`/`C-05`/`C-06` 全绿）；既有离线套件 `tests.test_supervisor_bundle` + `tests.test_supervisor_bundle_state` 14 项实跑 `OK`（70.95s）；源码行数：`supervisor_bundle.py` `400/400`、`supervisor_bundle_state.py` `399/400`（`HostBundleState` `22/24` 成员）、`supervisor_wake.py` `400/400`、`worker.py` `464/464`。 | `python -X utf8 -m unittest tests.test_supervisor_bundle tests.test_supervisor_bundle_state` |

### 2. 零改动被拒的精确代码链路

1. **派工启动按脏工作树拍基线**：`start_dispatch`（[supervisor_wake.py:384](file:///F:/codist/src/codist/supervisor_wake.py#L384)）调用 `wrap_execute`（[supervisor_bundle.py:383-391](file:///F:/codist/src/codist/supervisor_bundle.py#L383-L391)）→ `capture_baseline`（[supervisor_bundle.py:127-130](file:///F:/codist/src/codist/supervisor_bundle.py#L127-L130)）→ `_scan_worktree`（[supervisor_bundle.py:118-125](file:///F:/codist/src/codist/supervisor_bundle.py#L118-L125)）。T02 已修改/新建的 5 个文件在派工启动前已在脏工作树中，被悉数写入 `bl-1792789c4adba0937bf566abcc114530.json`（`13,304` 个文件）的 `RoundBaseline.files`；而 `dispatch/DRW-0059/T02/{code-bundle.json,task.diff}` 被 `_is_excluded` + `_PROTO_FILE_RE`（[supervisor_bundle.py:14,39](file:///F:/codist/src/codist/supervisor_bundle.py#L14)）排除在工作树扫描之外。
2. **准入前置检查其实已全部通过**：`HostReview._process_request`（[review_channel.py:1303-1356](file:///F:/codist/src/codist/review_channel.py#L1303-L1356)）进入 `_wrapped_run`（[supervisor_bundle.py:356-381](file:///F:/codist/src/codist/supervisor_bundle.py#L356-L381)）：
   - `classify_managed_dispatch`（[supervisor_bundle_state.py:292-314](file:///F:/codist/src/codist/supervisor_bundle_state.py#L292-L314)）判 `ManagedState.MANAGED`；
   - `check_round_consistency`（[supervisor_bundle_state.py:353-357](file:///F:/codist/src/codist/supervisor_bundle_state.py#L353-L357)）验过磁盘 `code-bundle.json` 与宿主签名 `pub-f4a721b1…json`（`request_sha256=""` 不触发旧请求反查）——**未报 `E_REVIEW_RECORD_STALE`**；
   - `check_active_dispatch_ledger`（[supervisor_bundle_state.py:359-371](file:///F:/codist/src/codist/supervisor_bundle_state.py#L359-L371)）验过在飞派工与活动图 pin，`bind_round_request`（[supervisor_bundle_state.py:372-374](file:///F:/codist/src/codist/supervisor_bundle_state.py#L372-L374)）已落盘 `rb-52592ac1e0e27555018b02ade2015796.json`。
3. **唯一阻断点**：`_produce_with_key`（[supervisor_bundle.py:280](file:///F:/codist/src/codist/supervisor_bundle.py#L280)）调用 `_extract_snapshot`（[supervisor_bundle.py:160-172](file:///F:/codist/src/codist/supervisor_bundle.py#L160-L172)）：第 `167` 行将全部未改动文件跳过，第 `171` 行命中 `if not changed: raise _err("E_FIELD_OUT_OF_RANGE", "/changed", "no real workspace changes since round baseline")`；`_wrapped_run` 第 `381` 行转为 `_fail_tuple(2, ...)`，再经 `_parse_review_failure`（[review_channel.py:968](file:///F:/codist/src/codist/review_channel.py#L968)，`E_FIELD_OUT_OF_RANGE ∈ _BRIDGE_INPUT_CODES`）落成 `status="failed" / reason="input_incomplete"` 回执。此过程未写 `adm-*`、`rd-*`、`rdc-*`。

### 3. 五道不可破坏的安全边界（`file:line`）

1. **宿主密钥与状态仓外隔离**：状态目录位于仓外 `%TEMP%/codist-host-bundle-state/<repo_id>`（[supervisor_bundle_state.py:140-151](file:///F:/codist/src/codist/supervisor_bundle_state.py#L140-L151)）；子进程环境剥离 `CODIST_BUNDLE_STATE_DIR` / `CODIST_HOST_KEY`（[supervisor_bundle_state.py:132-136](file:///F:/codist/src/codist/supervisor_bundle_state.py#L132-L136)），运行期 `lock_key_for_child`（[supervisor_bundle_state.py:264-273](file:///F:/codist/src/codist/supervisor_bundle_state.py#L264-L273)、[supervisor_bundle.py:397](file:///F:/codist/src/codist/supervisor_bundle.py#L397)）在 Windows 上独占锁定 `host.key` 并只读钉住受管记录；全部状态文件带 `repo_id` + HMAC-SHA256（[supervisor_bundle_state.py:274-291](file:///F:/codist/src/codist/supervisor_bundle_state.py#L274-L291)）。
2. **First-binding 与只读快照门禁复核**：`rb-*` 锁死同轮首个 `request_sha256`（[supervisor_bundle_state.py:372-374](file:///F:/codist/src/codist/supervisor_bundle_state.py#L372-L374)）；`adm-*` 首次绑定 `(task, dispatch_id, run_id, request_sha256) → (material_key, at, code_facts)`，缺失或回滚一律判 `E_REVIEW_RECORD_STALE`（[supervisor_bundle_state.py:336-357](file:///F:/codist/src/codist/supervisor_bundle_state.py#L336-L357)，测试 `C-14`）；`code_facts` 只能由宿主在只读物化快照内执行 `_collect_default_facts` 产出（[supervisor_bundle.py:214-227,281-285](file:///F:/codist/src/codist/supervisor_bundle.py#L214-L227)，测试 `C-01/6`、`C-17`）。
3. **八维材料键（`MATERIAL_KEY_VERSION=2`）**：`compute_material_key`（[supervisor_bundle_state.py:199-215](file:///F:/codist/src/codist/supervisor_bundle_state.py#L199-L215)）绑定 `baseline_mode`、`baseline_digest`、`snapshot_digest`、`changes`、`diff_sha256/diff_len`、`drawing_pin`、`declared_sha256`、`gate_inputs_digest`（含 5 个配置文件与 7 类账本前缀事件）；任一漂移重放即拒 `E_REVIEW_RECORD_STALE`（测试 `C-15`）。
4. **单轮调用 claim 与未知结果禁重跑**：`claim_round_invocation` 调评审前写 `rd-*`（[supervisor_bundle_state.py:391-397](file:///F:/codist/src/codist/supervisor_bundle_state.py#L391-L397)），仅在 `_verify_consumer_report` 与外层桥回执落盘核对通过后才由 `_finalize_bridge_completion` 写 `rdc-*`（[supervisor_bundle.py:335-339](file:///F:/codist/src/codist/supervisor_bundle.py#L335-L339)）；有 `rd-*` 无 `rdc-*` 重试一律拒 `E_REVIEW_RECORD_STALE`，已完成轮次冷重启零二次评审调用（[supervisor_bundle.py:293,310-329,372-375](file:///F:/codist/src/codist/supervisor_bundle.py#L293)，测试 `C-16`）。
5. **真实桥回执与 worker 自动收据闭环**：`HostReview` 实跑 `codist.review run`（带 `--at <started>` 与 `--dispatch-id <did>`，[review_channel.py:1353-1371](file:///F:/codist/src/codist/review_channel.py#L1353-L1371)）生成 `review-result-<N>.json` 并登记 `_state["confirmed"]`；`worker._round_report` 经 `bridge_report_allowed`（[worker.py:324](file:///F:/codist/src/codist/worker.py#L324)、[review_channel.py:1003-1016](file:///F:/codist/src/codist/review_channel.py#L1003-L1016)）校验后，由 `_release_evidence` → `worker_receipt.code_receipt`（[worker.py:353-358](file:///F:/codist/src/codist/worker.py#L353-L358)、[worker_receipt.py:311-328](file:///F:/codist/src/codist/worker_receipt.py#L311-L328)）自动签发 `receipt.json`，最终由 `WakeService._advance`（[supervisor_wake.py:273-324](file:///F:/codist/src/codist/supervisor_wake.py#L273-L324)）依次落 `task.completed → review.requested → P2-DEBT + task.accepted`。

---

## 方案对比

| 维度 | **方案 A：显式宿主累计包采纳（推荐）** | **方案 B：改为 repair/amend 造“真实 delta”** | **方案 C1：`capture_baseline` 自动按 Git HEAD 拍基线** | **方案 C2：宿主注入合成 HEAD 基线重算产包** |
|---|---|---|---|---|
| **是否根治 B32** | **根治**：宿主显式授权 + 零改动精确采纳，同时保持普通零改动拒绝（`C-01`）。 | **否（纯规避）**：且重犯 `B30`（微改 1 文件会覆盖并丢掉其余 4 个生产文件绑定）。 | **否（破坏契约）**：直接打红已受理 `T01` 冻结门禁 `C-02`。 | 半根治，但每次重算生成新 `at` 冲掉既有累计包哈希。 |
| **旧报告与累计包绑定** | **完全保留**：门禁事实一致时复用被采纳包 `at`，`code-bundle.json` 保持 `0e664055…` 逐字节不变，`cumulative-r2.json` 与新 `@2` 报告共绑同一哈希。 | **破坏**：覆盖 `code-bundle.json` 与 `task.diff`，使 `cumulative-r2.json` 立即变 `E_REVIEW_RECORD_STALE`。 | **污染**：把工作树无关脏文件（实测含 `status.md`、`defect-log.md`、`SUPERVISOR.md`、`redispatch-list.json`）全卷入 `changed/undeclared`。 | **破坏**：新 `at` 改变 `code-bundle.json` 字节，使 `cumulative-r2.json` 变 `E_REVIEW_RECORD_STALE`。 |
| **T02 范围与冻结影响** | **零污染**：T02 五文件（含 3 个 `400/400` 顶格文件）字节零改动，不耗 `REQ-39` 修图额度。 | **污染范围**：强改已冻结 400 行顶格生产/测试文件，或耗 `amend_budget` + `repair_amend@1` 授权。 | 违反 [test_supervisor_bundle.py:969-972,1040-1041](file:///F:/codist/tests/test_supervisor_bundle.py#L969-L972)“脏工作树并行文件不进 changed”断言。 | 需额外维护路径白名单过滤仓内其它脏文件，复杂度更高。 |
| **写集与行数代价** | **最小（2 文件）**：仅 `supervisor_bundle.py`（`400 → ≤400`）+ `tests/test_supervisor_bundle.py`；不改 `supervisor_bundle_state.py`、不改图纸。 | 改 T02 业务/测试文件乃至 `DRW-0059.md`，引发新一轮代码回归风险。 | 改 `supervisor_bundle.py` 并被迫改冻结测试断言（违规）。 | 需跨 `supervisor_bundle.py` 与 `supervisor_bundle_state.py`（`399/400` 行、`22/24` 成员）扩结构。 |

---

## 最小修复设计

### 1. 修复落点与写集裁定

- **只改两个文件**：`src/codist/supervisor_bundle.py`（保持 `≤400` 行、单函数 `≤150` 行、类成员 `≤24`，当前文件内短包装函数有充足折行余量可净增 `≤0` 行完成）+ `tests/test_supervisor_bundle.py`。
- **不改 `src/codist/supervisor_bundle_state.py`**：该文件已 `399/400` 行、`HostBundleState` 已 `22/24` 个方法；其现有 `_write_signed`、`_read_signed`、`state_name`、`store_blob`、`blob_dir`、`lock_key_for_child(protected_files=...)`、`register_managed_dispatch(**baseline_doc)`、`load_persisted_baseline`、`check_round_consistency`（第 `353-357` 行已放行 `request_sha256=""` 的签名 `pub-*`）与 `compute_material_key` 原语已 100% 满足需求。
- **不改图纸 `drawings/DRW-0059.md`、不改 `review_channel.py` / `worker.py` / `code_bundle.py`**：按 `toolfix-b26`（提交 `e1119a0f`）先例作为独立工具链修复提交，严禁手造任何收据或 `task.*` 事件。

### 2. 新增宿主独占签名记录（均落仓外 `HostBundleState.state_dir`，由 `host.key` HMAC 认证并绑 `repo_id`）

| 记录名（`state_name`） | Schema 常量 | 写入时机与职责 | 关键字段与防误用边界 |
|---|---|---|---|
| `cstage-<hash>.json` `state_name("cstage", task, expected_head_hash)` | `codist/bundle-cumulative-stage@1` | 常驻督导起跑前（未知新 `dispatch_id` 时）由宿主调用 `authorize_cumulative_bundle(..., dispatch_id=None)` 写入。 | 绑定 `(repo_id, task, expected_head_hash, drawing_pin, declared, baseline_mode, ws_fp, bundle_sha256, bundle_bytes, diff_sha256, diff_bytes)`；账本推进后 `expected_head_hash` 自动失效。 |
| `cclaim-<hash>.json` `state_name("cclaim", task, bundle_sha256, expected_head_hash)` | `codist/bundle-cumulative-claim@1` | `wrap_execute` 匹配到同任务、同 `HEAD` 的 `cstage` 时以 `exclusive=True` 原子抢占。 | 一次性消费锁，绑定抢占成功的唯一 `(task, dispatch_id, run_id)`，杜绝跨派发二次认领。 |
| `cadm-<hash>.json` `state_name("cadm", task, dispatch_id, run_id)` | `codist/bundle-cumulative-adopt@1` | ① `authorize_cumulative_bundle` 显式指定 `(dispatch_id, run_id)` 时直写；或 ② `wrap_execute` 抢占 `cclaim` 后写入，并同步塞入 `bl-*` 的 `baseline_doc["adopted"]` 及 `lock_key_for_child(protected_files=...)`。 | 严格绑定三元组 `(task, dispatch_id, run_id)`；跨任务、跨 `dispatch_id`、跨 `run_id`（含同密钥拷贝篡改文件名）均因载荷身份比对失败报 `E_REVIEW_RECORD_STALE` / `E_FIELD_OUT_OF_RANGE`。 |
| `cadmu-<hash>.json` `state_name("cadmu", task, dispatch_id, run_id)` | `codist/bundle-cumulative-used@1` | `_produce_with_key` 首次完成 `_claim_admission`（写 `adm-*`）后紧跟写入（`exclusive=True, pin_lock=True`）。 | 弥补累计包预置 `pub-*`(`request_sha256=""`) 不随 `D_new` 改写的边界：一旦 `adm-*` 被删/回滚，`prior is None` 但 `cadmu-*` 存在，立即 fail-closed 抛 `E_REVIEW_RECORD_STALE`（守住 `C-14`）。 |

### 3. 核心函数与调用顺序

1. **`authorize_cumulative_bundle(root, *, task, at, dispatch_id=None, run_id=None, source_dispatch_id="", source_run_id="", state=None) -> PublishedBundle`**（仅宿主进程可调；worker 无 `host.key` 且运行期句柄被锁，无法伪造）：
   - 校验 `(dispatch_id is None) == (run_id is None)`；读取已验证账本事件 `events = _state.verified_ledger_events(resolved)`（`dispatch_id is None` 时强制非空以取 `expected_head_hash = events[-1]["hash"]`），解析权威 `drawing_pin` 与 `declared = resolve_declared_paths(resolved, task, events=events)`；
   - 调 `verified, binding = code_bundle.verify_bundle(resolved, code_bundle.task_path(task))`：强制 `verified.task == task`、`bool(verified.changed)`、`verified.declared == declared`、`verified.code_facts["diff_path"] == f"dispatch/{task}/task.diff"`，且 `changed` 不含 `_is_excluded` 路径；
   - 扫描当前工作树 `current = _scan_worktree(resolved, task, git_mode=...)`，核对 `verified.changed` 每项 `(sha256, size)` 与 `current` 一致，计算全树指纹 `ws_fp = _ws_fp(current)`；
   - 调 `st.store_blob(binding.sha256, bundle_bytes)` 与 `st.store_blob(verified.diff_hash, diff_bytes)` 备份至仓外 `blobs/`（供 `C-16` 删盘后冷重启精确重建），调 `st.record_published_bundle(task, ..., binding.sha256, request_sha256="")` 登记 `pub-*`，最后签名写入 `cadm-*`（显式派发）或 `cstage-*`（锚定 `expected_head_hash` 待下一次常驻派发认领）。
2. **`wrap_execute` 与 `BundleProducer.recover` 派发绑定**：
   - `wrap_execute` 在 `capture_baseline` 后调用 `_bind_cumulative_for_dispatch`：若存在匹配 `(target, dispatch_id, run_id)` 的 `cadm-*`，或存在匹配 `(target, events[-1]["hash"])` 且满足 `drawing_pin` / `declared` / `ws_fp` / `verify_bundle` 的未消费 `cstage-*`（先原子写 `cclaim-*`，再写 `cadm-*`），则将该 `adopted` 元数据一并写入 `_persist_baseline_doc`（落入 `bl-*`），并把 `cadm-*` 加入 `lock_key_for_child(protected_files=...)`。
   - `BundleProducer.__init__` / `recover` 仅按自身 `(self.task, self.dispatch_id, self.run_id)` 加载 `cadm-*`（或 `bl-*` 内的 `adopted` 并双向核验 `cadm-*`）。
3. **`BundleProducer._produce_with_key(admitted)` 执行顺序**：
   - **Step 1（身份与轮次锁）**：原样执行 `AdmittedRequest` 身份校验、HMAC `verify_admit_token`、`st.check_round_consistency` 与 `st.bind_round_request`（写 `rb-*`）。
   - **Step 2（零改动采纳提取 `_extract_adopted_snapshot`）**：当本派发绑有 `adopted` 时：
     - 若 `prior is None` 且（`admitted.round_num != 1` 或 `cadmu-*` 已存在）：若 `cadmu-*` 存在报 `E_REVIEW_RECORD_STALE`（首绑被删），若 `round_num > 1` 无真实改动报 `E_FIELD_OUT_OF_RANGE`；
     - 核验 `adopted` 的 `(task, dispatch_id, run_id)`、`baseline_mode == self.baseline.mode`、`ws_fp == self._baseline_digest`、`tuple(adopted["declared"]) == self.declared`、`adopted["drawing_pin"] == _state.drawing_pin_info(self.root, self.task)`，任一漂移抛 `E_REVIEW_RECORD_STALE`；
     - 扫描实时工作树 `current`，若出现删除/权限位变化或 `_ws_fp(current) != adopted["ws_fp"]`（含零改动轮内意外改文件），一律抛 `E_REVIEW_RECORD_STALE`（绝不退回单文件增量而重犯 `B30`）；
     - `prior is None` 时强制调用 `code_bundle.verify_bundle` 校验磁盘 `code-bundle.json` 与 `task.diff` 匹配 `(bundle_sha256, diff_sha256)`；`prior is not None`（已完成轮冷重建）时若磁盘文件仍在则同样严验字节，仅当文件被删（如 `C-16`）时从 `st.blob_dir()` 取回 `diff_bytes` 并校验哈希；
     - 构造 `change_rows = [[rel, "adopted", None, 0, None, None, e.sha256, e.size, e.fs_mode, e.git_mode] for rel in verified.changed]`，送入原 `_material_key`（完整覆盖基线、快照、diff、pin、declared、gate inputs）。
   - **Step 3（只读快照门禁复跑与字节保持发布）**：
     - `prior is None` 时原样进入 `_materialize_snapshot(..., full=True, readonly=True)`，在 `lock_key_for_child` 下实跑 `_collect_default_facts(snap_root, gates=self.gates, ...)`；
     - 核对宿主实跑 `facts` 与被采纳包除 `diff_path`/`undeclared` 外的 `code_facts` 完全一致（若门禁或 `arch_check` 现已变红/不一致，抛 `E_REVIEW_RECORD_STALE` 拒绝准入，绝不盲信预置 `code_facts`）；
     - 以 `at_iso = verified.at` 调用 `_claim_admission`（写 `adm-*`）→ 写 `cadmu-*` → 调 `publish_bundle(..., at=winner["at"], code_facts=winner["code_facts"], ...)` 原子落盘并回读校验，产出与原宿主累计包**逐字节相等**的 `code-bundle.json`（`0e664055…`）。
   - **Step 4（下游零改动衔接）**：外层 `handle_request` / `_wrapped_run` 原样执行 `_verify_before_consumer`、`check_active_dispatch_ledger`、`claim_round_invocation`（写 `rd-*`）、`orig_run`（真实 `codist.review run`）、`_verify_consumer_report` 与 `_finalize_bridge_completion`（写 `rdc-*`）。

---

## 测试矩阵

全部作为离线单元测试加入 `tests/test_supervisor_bundle.py`（禁 socket，复用现有 `FakeAdapter` 与内存 `review.main` runner）：

| 编号 | 类别 | 场景构造 | 预期断言（错误码 / 副作用 / 字节不变量） |
|---|---|---|---|
| **M-01** | **正例** | **同任务零改动采纳累计包（含端到端 `WakeService` + `HostReview` + `worker.execute_prepared` + `submit.accept_code`）**：工作树含已声明+未声明共 2 处历史未提交改动，宿主发布累计 `task.diff` + `code-bundle.json` 并调 `authorize_cumulative_bundle`（测齐“显式 `dispatch_id/run_id`”与“按 `expected_head_hash` 预授权”两态）；新派工零改动投递 `review-request-1.json`。 | 评审通道精确调用 **1** 次；`code-bundle.json` 字节与 SHA-256 与预发布包 **100% 相等**；`undeclared` 原样保留；生成真实 `review-result-1.json`(`completed`)、`reviews/<did>.json`、`run/workers/<rid>/receipt.json`；`submit.accept_code` 返回 `accepted`。 |
| **M-02** | **反例** | **无宿主累计授权的普通零改动派工**：工作树零改动，未调 `authorize_cumulative_bundle`（即使磁盘残留旧普通轮 `pub-*`）。 | 抛 `E_FIELD_OUT_OF_RANGE`（`/changed: no real workspace changes since round baseline`），评审调用 **0** 次（锁住既有 `C-01` 不退化）。 |
| **M-03** | **反例** | **跨任务误用**：为 `DRW-0001/T01` 授权累计包后，对 `DRW-0001/T02` 发起零改动派工（含手工将签名 `cadm-*` 拷贝到 `T02` 文件名的篡改反例）。 | 分别拒 `E_FIELD_OUT_OF_RANGE`（未授权零改动）与 `E_REVIEW_RECORD_STALE`（签名载荷 `task` 不匹配），评审调用 **0** 次。 |
| **M-04** | **反例** | **跨派发 / 跨 run 身份不符**：① 显式绑定 `(D-1, run-1)` 后由 `(D-2, run-1)` 或 `(D-1, run-2)` 请求；② 按 `expected_head_hash` 预授权被 `D-1` 消费（或账本追加新事件改变 `HEAD`）后，`D-2` 再次零改动派工。 | 全部被拒（`E_FIELD_OUT_OF_RANGE`；拷贝签名文件伪造身份则拒 `E_REVIEW_RECORD_STALE`），`cstage` 至多被消费 **1** 次，评审新增调用 **0** 次。 |
| **M-05** | **反例** | **bundle / diff / 源码字节漂移**：`authorize_cumulative_bundle` 后，分别改动 1 字节的：① 受审源码、② 未改动基线文件、③ `task.diff`、④ `code-bundle.json`（含伪造合法自洽的新 `code-bundle.json`）。 | 全部在通道调用前抛 `E_REVIEW_RECORD_STALE`，评审调用 **0** 次，且既有 `reviews/` 报告过 `verify_bundle` 同样判 `E_REVIEW_RECORD_STALE`。 |
| **M-06** | **反例** | **gate / drawing pin / 宿主门禁结果漂移**：采纳后分别触发：① `.codist/agents.json` 改动、② `gates` 定义变化、③ 账本追加 `drawing.activated`（pin/门禁账本事件漂移）、④ 预发布包写 `tests.exit=0` 但真实只读快照门禁退出 `1`。 | ①–④ 全部抛 `E_REVIEW_RECORD_STALE`；子测试 ④ 额外证明宿主不会采信预置 `code_facts` 的假绿。 |
| **M-07** | **反例** | **同请求重放幂等 vs 重复投递拒绝**：① `produce(admitted)` 在时钟推进 `+2d`、新 `BundleProducer` 实例下重放；② 删盘 `code-bundle.json`/`task.diff` 后冷重启 `HostReview.poll_once()`；③ 同轮再次 `handle_request` 或换请求字节投递；④ 删 `adm-*` 后重放。 | ①② 产出逐字节相同 `code-bundle.json`，通道新增调用 **0** 次；③ 同字节 `handle_request` 拒 `E_FIELD_OUT_OF_RANGE`（生成 `.rejected.json`），换字节拒 `E_REVIEW_RECORD_STALE`；④ 命中 `cadmu-*` 拒 `E_REVIEW_RECORD_STALE`。 |
| **M-08** | **反例** | **未知轮次结果（崩溃在 `rd-*` 后、`rdc-*` 前）与超限/跳轮请求**：采纳路径在 `invoke_review` 抛异常留下 `rd-*` 无 `rdc-*` 后，分别经 `handle_request` 与冷 `HostReview` 重试；另测 `round=2` / `round=99`。 | 崩溃未知结果重试一律拒 `E_REVIEW_RECORD_STALE`（`refusing auto-reinvoke`），通道新增调用 **0** 次；非法/跳轮请求拒 `E_FIELD_OUT_OF_RANGE`。 |

### 推荐方案的风险与代价

1. **`supervisor_bundle.py` 行数贴顶（`400/400`）风险**：文件已在 400 行硬顶。缓释：合并文件内现有的多行薄包装（如 `_make_state`、`_norm_at`、`_validate_root`、`_collect_default_facts` 局部空行/折行）即可腾出 ~45 行空间，在不触碰单函数 150 行上限和可读性的前提下保持 `≤400` 行，并用 `arch check` 硬门验证。
2. **工具修复改动自身未提交会污染工作树风险**：若 `supervisor_bundle.py` 修改后停留在未提交工作树，后续重算累计 diff 会把工具修复混入 T02 未声明改动。缓释：`toolfix-b32` 评审复跑通过后、重启 T02 前，**只精确暂存并提交 `src/codist/supervisor_bundle.py` 与 `tests/test_supervisor_bundle.py`（加 `dispatch/M10/toolfix-b32/**`）**，不动 T02 五文件；T02 五文件相对新 `HEAD` 的 diff 与 `0e664055…` 产包哈希保持逐字节不变。

---

## go/no-go

**判定：修完 B32 后为 `CONDITIONAL GO`——可以走完 100% 官方受管 T02 证据收尾与验收生命周期（零手工伪造收据、零手补 `dispatch.*`/`task.*`），但启动收尾派工前必须同时清掉本次顺带核实出的 3 个现场操作阻断点（均无需再改生产代码）：**

1. **【必清阻断 ①】修正 `dispatch/DRW-0059/T02/task_guidance.md:15` 的 `terminal` 指令（代码证据：[worker_notifier.py:27,61-73](file:///F:/codist/src/codist/worker_notifier.py#L61-L73)、[worker.py:401-415](file:///F:/codist/src/codist/worker.py#L401-L415)）**：
   - 现状：[task_guidance.md:15](file:///F:/codist/dispatch/DRW-0059/T02/task_guidance.md#L15) 写有“若 pass/pass-with-notes……`terminal 写 ready_to_accept`”。
   - 后果：`worker_notifier.declared_pause` 仅允许 `PENDING_STATES = {"argue_pending", "propose_pending", "max_rounds_reached"}`；一旦 worker 真往 `run/workers/<run_id>/terminal.json` 写入 `"ready_to_accept"`，宿主收尾第 `401` 行会直接抛 `NotificationInputError("terminal result does not declare a pending state...")`，导致连 `.done.json` 与 `receipt.json` 都无法生成！
   - 处置：用 `supervisor_preview.write_task_guidance` 更新指导书——**成功时只写运行目录 `gate-results.json` 与 `report.md`（首行 `STATUS: done`），严禁创建 `terminal.json`，正常以退出码 `0` 结束**（由 `worker.py:406-415` 自动判定 `READY_TO_ACCEPT`、签发 `receipt.json` 并绑定 `reviews/<did>.json`）。
2. **【必清阻断 ②】Orchestrator 在 `review-result-1.json` 落盘后恢复 `reviews/<did>.json` 继承读权限（代码与实测证据：[review.py:930](file:///F:/codist/src/codist/review.py#L930)、`icacls` 实测）**：
   - 现状：实测 `icacls F:\codist\reviews\D-349f462a398b4233a251f54da86706c1.json` 仅含 `SYSTEM:(F)` / `Administrators:(F)` / `OWNER RIGHTS:(F)`（因 `review.py:930` 的 `tempfile.TemporaryDirectory` 剥离了父目录继承 ACE，缺少 `CodexSandboxUsers:(I)(M)`），导致沙箱 worker 在 `D-349f462a`（[report.md:35](file:///F:/codist/dispatch/DRW-0059/T02/report.md#L35)）与 `5f3c01c1`（[report.md:23](file:///F:/codist/run/workers/5f3c01c169964e5c86f1ca3646e97690/report.md#L23)）读取正式报告均报 `PermissionError`。
   - 处置：宿主转发器在观测到 `reviews/<new_did>.json` 发布后立即执行一次只读权限恢复 `icacls reviews/<new_did>.json /inheritance:e`（不改文件字节、不改单硬链接属性 `st_nlink==1`），使沙箱 worker 能自行读回核验 `conclusion` 与未决 P0/P1 计数。
3. **【必清阻断 ③】退役 `seq=1744` 已拒终态后再锚定 `HEAD` 登记累计采纳（账本证据：`seq=1743..1744`、对标 `seq=1735..1736`）**：
   - 现状：实测 `ConvergenceAuthorityGate.guard_dispatch` 当前为 `PASS`，但 `D-f1e67c04…` 在 `seq=1744` 已落 `decision="denied"`（按 `AC-230/c2` 不可再批 `continue`）。
   - 精确恢复顺序：① 独立提交 `toolfix-b32`（仅 `supervisor_bundle.py` + `test_supervisor_bundle.py`）；② 校验 T02 五文件与 `code-bundle.json`（`0e664055…`）哈希未变；③ 按 `seq=1736` 同款受管流程追加一条 `task.activated(DRW-0059/T02, rev=2)` 退役 `D-f1e67c04…`；④ 在该最新账本 `HEAD` 上调用 `supervisor_bundle.authorize_cumulative_bundle(root, task="DRW-0059/T02", at=...)` 写入 `cstage-*`；⑤ 启动 `supervisor_watch.py`（配合请求转发 + 报告继承 ACL 恢复），即可由官方督导自动跑通 `dispatch.requested → started → HostReview(@2 pass-with-notes) → worker receipt.json → dispatch.ended(ready_to_accept) → task.completed → review.requested → P2-DEBT(F-03/F-04) + task.accepted`，并在 `T02 accepted` 后立即停表提交五文件再进 `T03`。
