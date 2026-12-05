# B32 二次独立调查：授权后 delta 绕过（F-04）与 Windows 持锁签发（F-05）

## 结论

**推荐组合方案 `1-A + 2-C`（单文件核心改动 `src/codist/supervisor_bundle.py` ≤400 行 + `tests/test_supervisor_bundle.py`）**：将 `ca-*` 文件键改为仅绑不可变派工身份 `_state_name("ca", task, dispatch_id, run_id)`（`bundle_sha256` 保留在 HMAC 签名载荷内）并在 `BundleProducer._snapshot` 进入任何 delta 分支前先查验 `ca-*`、一旦存在授权即对任意新增/删除/字节/mode 漂移一律 `fail-closed`（根治 F-04）；同时新增宿主仓外 `head_hash` 锚定预授权 `stage_cumulative_bundle`（写 `cs-(task, pre_head)`），由 `wrap_execute` 的 `_wrapped` 在进入 `lock_key_for_child` 持锁后、确认账本 `dispatch.started` 且 `dispatch.requested.prev_hash == pre_head` 后、`execute` 启动 worker 前在宿主进程内完成 `ca-*` 签发与只读钉锁，外部转发进程零密钥接触、只搬运请求字节（根治 F-05，且零提示词注入、零 worker 写面、零触碰 T02 冻结/禁写模块）。

---

## 事实链

### 1. 现场可复核基线事实

| 对象 | 实测值 / 事实 | 可复核位置 |
|---|---|---|
| T02 正式累计评审报告 | `reviews/DRW-0059.T02.cumulative-r2.json`，SHA-256 `fb9d8fb8508c5ca1c7565872d3216eeb8a4ce4b742aa24c058400b4d3518c48d`，`pass-with-notes` | [DRW-0059.T02.cumulative-r2.json](file:///F:/codist/reviews/DRW-0059.T02.cumulative-r2.json) |
| T02 冻结累计包与 diff | `code_bundle.verify_bundle` 实测通过：`1,492 B`，SHA-256 `0e664055a3d9263dff9e9c2ae902f44b0349798701ed25114c0c15e09ca46152`；`task.diff` `110,451 B`，SHA-256 `10eeebe0b10d2bb80f12015edb702f4c104610d6a7b98ca19e7ca1ec3da09432`；五文件（`supervisor.py`、`supervisor_authority.py`、`supervisor_resume.py`、`supervisor_wake.py`、`test_supervisor_resume.py`）哈希未变；宿主状态目录已存签名 `pub-f4a721b1…json` | [code-bundle.json:1](file:///F:/codist/dispatch/DRW-0059/T02/code-bundle.json#L1) · [host-cumulative-publish-r2.json:1-66](file:///F:/codist/dispatch/DRW-0059/T02/run/host-cumulative-publish-r2.json#L1-L66) |
| 受审文件与非豁免行数硬顶 | `supervisor_bundle.py` `400/400` 行、`supervisor_bundle_state.py` `399/400` 行（均不在 `arch/ratchet.json` 豁免表内，受 `LINE_LIMIT = 400` 硬门约束）；`supervisor_wake.py` `400/400` 行（属 T02 冻结五文件兼 `_BASE_FORBIDDEN`）；`worker.py` `464/464` 行（属 `DRW-0059` `forbidden`） | [supervisor_bundle.py:400](file:///F:/codist/src/codist/supervisor_bundle.py#L400) · [arch_review.py:275](file:///F:/codist/src/codist/arch_review.py#L275) · [ratchet.json:206-214](file:///F:/codist/arch/ratchet.json#L206-L214) |

### 2. F-04 精确根因（两处耦合缺陷）

1. **非空 delta 抢先短路，绕过 `ca-*` 核验**：[supervisor_bundle.py:266-267](file:///F:/codist/src/codist/supervisor_bundle.py#L266-L267) 在 `BundleProducer._snapshot` 首行执行 `if (snap := _extract_snapshot(..., allow_empty=True))[0]: return snap, None, self._material_key(snap)`。在同一活动 `BundleProducer` 已获签 `ca-*` 后，若工作树发生**普通文件新增**或**已有文件字节修改**，`_extract_snapshot`（[supervisor_bundle.py:150-158](file:///F:/codist/src/codist/supervisor_bundle.py#L150-L158)）不会像删除/mode 变更那样在 `:152` 抛错，而是返回非空 `changed`（`snap[0]` 非空）。`:267` 立即以 `adopted=None` 返回普通快照；只要快照门禁仍绿，[supervisor_bundle.py:294-296](file:///F:/codist/src/codist/supervisor_bundle.py#L294-L296) 就会写 `adm-*` 并调用 `publish_bundle(..., _adopted=None)`（[supervisor_bundle.py:241-244](file:///F:/codist/src/codist/supervisor_bundle.py#L241-L244)），用单文件增量直接覆写 `dispatch/<task>/task.diff` 与 `code-bundle.json`，导致原累计包其余文件全部退出本轮受审范围（重演 B30）。现有测试 [test_supervisor_bundle.py:1060-1064](file:///F:/codist/tests/test_supervisor_bundle.py#L1060-L1064) 在改文件后调用 `self._b32_producer(fx, pub)` 重拍了新 baseline，使 `snap[0]` 重新变空，漏掉了同 producer 生产路径。
2. **`ca-*` 查找键依赖可变工作树 `code-bundle.json` 字节**：[supervisor_bundle.py:178](file:///F:/codist/src/codist/supervisor_bundle.py#L178) 与 [:268-269](file:///F:/codist/src/codist/supervisor_bundle.py#L268-L269) 用 `_state_name("ca", task, digest, dispatch_id, run_id)` 寻址，其中 `digest` 取自实时工作树 `dispatch/<task>/code-bundle.json`（该路径被 `_is_excluded` + `_PROTO_FILE_RE` 排除在工作树扫描外，见 [supervisor_bundle.py:12,38](file:///F:/codist/src/codist/supervisor_bundle.py#L12)）。若 `code-bundle.json` 在请求前被删除（此时 `check_round_consistency` [supervisor_bundle_state.py:353](file:///F:/codist/src/codist/supervisor_bundle_state.py#L353) 因 `os.path.lexists` 为假而放行）或被替换为同任务历史 `pub-*` 包，再用磁盘 `digest` 拼键就会**漏检本派工已签发的 `ca-*`**；若同时伴随源码改动，甚至会直接滑入普通 delta 发布。因此 `ca-*` 的文件键绝不能包含可变 `bundle_sha256`。

### 3. F-05 精确根因（Windows 零共享锁与正式进程边界冲突）

1. **正式启动时序无外部签发窗口**：`WakeService._launch`（[supervisor_wake.py:189](file:///F:/codist/src/codist/supervisor_wake.py#L189)）调 `start_dispatch`（[supervisor_wake.py:377-393](file:///F:/codist/src/codist/supervisor_wake.py#L377-L393)）：`:384` 先执行 `wrap_execute` 拍基线并写 `md/mr/m/bl/mreg`；`:386-390` 在账本锁内连续写入 `dispatch.requested` 与 `dispatch.started`；`:393` 立即把 `wrapped` 提交到线程池。
2. **整轮 `dwShareMode=0` 独占锁阻断外部进程读 `host.key`**：工作线程进入 `_wrapped`（[supervisor_bundle.py:397](file:///F:/codist/src/codist/supervisor_bundle.py#L397)）后，在整个 `execute(...)`（worker 全生命周期）外层持有 `st.lock_key_for_child(...)`（[supervisor_bundle_state.py:264-273](file:///F:/codist/src/codist/supervisor_bundle_state.py#L264-L273)），在 Windows 上通过 `_win_open_exclusive_handles`（[supervisor_bundle_state.py:155-156](file:///F:/codist/src/codist/supervisor_bundle_state.py#L155-L156)）执行 `CreateFileW(key_path, 0x80000000, 0, 0x00200000)`——以**零共享模式（`share=0`）**打开 `host.key`（用于防止同机 worker 子进程窃取密钥伪造签名状态，**安全上不可放宽**）。
3. **跨进程必败与同进程测试假象**：按 [design.md:67](file:///F:/codist/dispatch/M10/toolfix-b32/design.md#L67)，外部 orchestrator 进程在观测到 `dispatch.started` 后调用 `authorize_cumulative_bundle`；因独立进程的进程内字典 `_KEY_LOCKS`（[supervisor_bundle_state.py:17,248](file:///F:/codist/src/codist/supervisor_bundle_state.py#L17)）为空，`BundleProducer.recover` → `_read_signed` → `host_key`（[supervisor_bundle_state.py:256](file:///F:/codist/src/codist/supervisor_bundle_state.py#L256)）必须重新 `os.open("host.key", O_RDONLY)`，在 Windows 内核层必撞 `ERROR_SHARING_VIOLATION`（`winerr=32` / `PermissionError`），转为 `E_REVIEW_RECORD_STALE`。而现有端到端测试 [test_supervisor_bundle.py:861-864](file:///F:/codist/tests/test_supervisor_bundle.py#L861-L864) 把 `_b32_authorize` 写在同进程 `FakeAdapter` 回调内，直接命中 `_KEY_LOCKS[st_dir]` 内存缓存（`:248-250`），掩盖了跨进程失败。

---

## 方案对比

### 表 1：F-04 候选方案对比（如何定位本派工授权并封死授权后漂移）

| 维度 | **1-A（推荐）：`ca-*` 键只绑 `(task, did, rid)`，载荷绑 `bundle_sha256`，`_snapshot` 先查 `ca-*`** | **1-B：保留四元键，扫描目录全部 `ca-*.json` 验签匹配** | **1-C：不落独立 `ca-*`，仅改写 `bl-*` 内嵌授权** |
|---|---|---|---|
| **免疫磁盘 `code-bundle.json` 覆盖/删除** | **完全免疫**：文件名仅由 producer 不可变身份 `(task, did, rid)` 唯一定位，不读工作树。 | 免疫，但依赖全目录枚举。 | 免疫，但丧失运行时再授权能力。 |
| **复杂度与历史记录隔离** | **O(1) 单文件读取**（守住 `R2-12` 521+ 派工常数开销）；无关任务坏文件零波及。 | **劣：O(N) 扫描 + 逐个验签**；任一历史任务残留损坏 `ca-*.json` 会波及当前无关派工。 | O(1)，但耦合基线与授权职责。 |
| **防跨派工/跨任务/复制签名与同键冲突** | **严格**：复制签名到另一 `(task,did,rid)` 因载荷 `_CUMULATIVE_ID` 不符拒 `STALE`；同派工签不同 `bundle_sha256` 直接撞单键拒冲突；Windows `pin_lock` 启动即知精确文件名。 | 同派工可并存多个不同 `bundle_sha256` 的 `ca-*` 文件，需额外扫描去重；启动前未知精确键名。 | 破坏既有 `authorize_cumulative_bundle` 单测契约（`test_supervisor_bundle.py:917-1128` 显式测 `bl-*` 与 `ca-*` 分离）。 |

### 表 2：F-05 候选方案对比（如何在持锁宿主内、`execute` 前完成签发）

| 维度 | **2-A：`task_guidance.md` / `prompt` 结构化标记** | **2-B：`dispatch/M9/redispatch-list.json` 扩展字段** | **2-C（推荐）：仓外 `HostBundleState` 预签 `cs-(task, pre_head)` 票据** |
|---|---|---|---|
| **worker 可写性（权限提升风险）** | **高危（不合格）**：`dispatch/<DRW>/<T>/task_guidance.md` 在仓内且**不在** `worker._protected`（[worker.py:52-55](file:///F:/codist/src/codist/worker.py#L52-L55)）保护集中！前序失败/超时 worker 可植入标记指向旧 `pub-*`，诱使自动重试时宿主用 `host.key` 代签。 | **高危（不合格）**：`redispatch-list.json` 同样在仓内且**不在** `worker._protected` 保护集中（DRW-0048 甚至允许 worker 写该文件），存在同等代签提权面。 | **零风险**：落盘于仓外 `%TEMP%/codist-host-bundle-state/<repo_id>/`（[supervisor_bundle_state.py:150](file:///F:/codist/src/codist/supervisor_bundle_state.py#L150)），子进程剥离环境变量且 `host.key` 零共享锁死，须持 `host.key` HMAC 才可生成。 |
| **提示词注入与跨派工误用** | 混入 LLM 提示词文本；且文件跨派工常驻，若 `D-1` 失败，`D-2` 会静默再次自动签发。 | 文件跨派工常驻，`D-1` 结束后未手工清理会让后续重试继续自动签发；且非 redispatch 普通派工根本无此文件。 | **零注入、严格单次**：不进 prompt；绑定当前账本尾哈希 `expected_head`，`D-1` 一旦写 `dispatch.requested`（校验 `prev_hash == expected_head`）账本即推进，即使不删文件也**数学上不可能被任何后续派工或他任务二次匹配**（根绝 r1 F-01 消费记录丢失窗口）。 |
| **未知字段 schema 与存量测试兼容** | 受 [supervisor_preview.py:11-19,68-82](file:///F:/codist/src/codist/supervisor_preview.py#L68-L82) 元字段/路径正则严格限制。 | **破坏存量测试**：[test_m10_redispatch.py:353](file:///F:/codist/tests/test_m10_redispatch.py#L353) 对条目做 `redispatch_brief` 精确字典相等断言。 | **完全正交**：私有 schema `codist/bundle-cumulative-stage@1` 仅在 `supervisor_bundle.py` 内闭环，外部 schema 零改动。 |
| **免改 `worker.py` / `supervisor_wake.py`** | 可行（读 `exec_run.prompt` 尾部）。 | 可行（`wrap_execute` 自行读盘）。 | **100% 可行**：`start_dispatch`（[supervisor_wake.py:384,393](file:///F:/codist/src/codist/supervisor_wake.py#L384)）已向 `wrap_execute` 传入 `store` 并向 `wrapped` 传入 `started`。 |

---

## 最小修复设计

### 1. 签名记录键与载荷契约（均位于仓外 `HostBundleState.state_dir`，带 `repo_id` + `host.key` HMAC-SHA256）

1. **新增一次性预授权记录 `cs-*`（起督导前写，`host.key` 未锁时签发）**
   - **键名**：`_state_name("cs", task, expected_head)`（`expected_head = events[-1]["hash"]`）。
   - **Schema**：`_CUMULATIVE_STAGE = "codist/bundle-cumulative-stage@1"`。
   - **载荷**：`{schema, repo_id, task, bundle_sha256, expected_head, workspace_fp, declared, drawing_pin, config_inputs_digest, mac}`，其中 `config_inputs_digest = _state.gate_inputs_digest(root, gates=(), events=events)` 锁死 `.codist/agents.json`、`ARCH-0001.md`、`ratchet.json` 等全部 5 个门禁配置文件与 7 类门禁账本事件。
2. **修订派工级采纳授权记录 `ca-*`（持锁宿主内签发，`pin_lock=True` 只读钉死）**
   - **键名**：`_ca_name(task, dispatch_id, run_id) = _state_name("ca", task, dispatch_id, run_id)`（**移除键名中的 `bundle_sha256`**）。
   - **Schema**：保持 `_CUMULATIVE_AUTH = "codist/bundle-cumulative-authorization@2"`。
   - **载荷**：保持 `{schema, repo_id, task, bundle_sha256, dispatch_id, run_id, baseline_digest, workspace_fp, declared, drawing_pin, gate_inputs_digest, mac}`（`_CUMULATIVE_ID = ("task", "bundle_sha256", "dispatch_id", "run_id")` 完整保留在签名体内校验）。

### 2. `src/codist/supervisor_bundle.py` 函数级最小改动

1. **新增 `stage_cumulative_bundle(root, *, task, bundle_sha256, state=None) -> str`**（插在 `:172` 前）：
   - 校验 `root`、`task`、`64-hex bundle_sha256`；调 `_state.verified_ledger_events(root)` 取非空事件链，校验 `resident_attempts(events)` 中 `task` 当前为 `"active"` 且无任何 `IN_FLIGHT` 派工（否则拒 `E_FIELD_OUT_OF_RANGE`）；
   - 读取 `dispatch/<task>/code-bundle.json` 核对 `sha256 == bundle_sha256`，调 `_cumulative_scope` + `_scan_worktree` + `_verify_cumulative` 严格验包、验 `task.diff`、验宿主 `pub-*`；
   - 以 `head = events[-1]["hash"]` 签名写入 `cs-(task, head)`（同键同体幂等，异体抛 `E_REVIEW_RECORD_STALE`），返回 `head`。
2. **修改 `authorize_cumulative_bundle`（`:172-179`）**：
   - 参数签名与校验完全不变（保留直调单测兼容）；仅将 `:178` 的 `name = _state_name("ca", *identity)` 改为 `name = _ca_name(task, dispatch_id, run_id)`。
3. **修改 `BundleProducer._snapshot(self, st, *, round_num=1)` 与 `_produce_with_key` / `handle_request`（`:266-274, :283, :291, :304`）**：
   - **第 1 步（先查本派工 `ca-*`）**：`auth = st._read_signed(_ca_name(self.task, self.dispatch_id, self.run_id), expected_schema=_CUMULATIVE_AUTH)`（若文件损坏/篡改直接抛 `STALE`）。
   - **第 2 步（无授权走原路径）**：仅当 `auth is None` 时才调用 `_extract_snapshot(self.root, self.baseline, task=self.task)`（无改动抛原 `_NO_CHANGES`，有改动走普通 delta，`_extract_snapshot` 的 `allow_empty` 参数可直接移除）。
   - **第 3 步（有授权彻底封死普通 delta）**：当 `auth is not None` 时：
     - 核对签名载荷身份 `(auth.get("task"), digest := str(auth.get("bundle_sha256") or ""), auth.get("dispatch_id"), auth.get("run_id")) == (self.task, digest, self.dispatch_id, self.run_id)` 且 `_HEX64_RE.fullmatch(digest)`，不符抛 `STALE`；
     - 核对 `round_num == 1`，否则抛 `E_FIELD_OUT_OF_RANGE("/round", "cumulative bundle authorization only admits round 1")`（顺手封闭第三处风险 6.1）；
     - 调 `_scan_worktree(self.root, self.task, git_mode=(self.baseline.mode == "git"), baseline_files=self.baseline.files)` 计算 `fingerprint = _ws_fp(current)`（`_ws_fp` 覆盖全集 `[path, sha256, size, fs_mode, git_mode]`，**任何新增、删除、字节改动、FS 执行位或 Git index mode 变化**都会使 `fingerprint != auth["workspace_fp"]` 或在 git 缺失文件时直接抛错），与 `(self._baseline_digest, fingerprint, list(declared), pin)` 比对，失配即抛 `E_REVIEW_RECORD_STALE`；
     - 读取 `code-bundle.json` 核对 `raw is not None and sha256_hex(raw) == digest`，缺失或被替换抛 `E_REVIEW_RECORD_STALE`，随后走原 `_verify_cumulative` 与 `_material_key(snap, authorization=auth)`。
   - **第 4 步（更新 `:291` 钉锁键名）**：`protected_files` 中的 `_state_name("ca", ...)` 同步改为 `_ca_name(self.task, self.dispatch_id, self.run_id)`。
4. **修改 `wrap_execute` 与 `_wrapped`（`:384-400`）**：
   - 在 `wrap_execute` 外层（`dispatch.started` 落账前，`:388-391`）：当 `events` 非空时取 `pre_head = str(events[-1]["hash"])`，读取 `staged = st._read_signed(_state_name("cs", target, pre_head), expected_schema=_CUMULATIVE_STAGE)`；若存在则立即校验 `(task, expected_head, workspace_fp, declared, drawing_pin, config_inputs_digest)` 与当前 `producer._baseline_digest` / `run.head_hash` 一致，漂移则在落账前直接抛 `E_REVIEW_RECORD_STALE`（守住 `F10` 基线失败零账本写入）；并将 `_state_name("pub", target, staged["bundle_sha256"])` 加入外层 `protected_files`（顺手封闭第三处风险 6.2）。
   - 在 `_wrapped` 内层（`:397`）：进入 `with st.lock_key_for_child(allow_create=True, protected_files=prot):` **之后**、调用 `execute(...)` **之前**，若 `staged is not None`：
     1) 校验 `isinstance(started, Mapping)` 且 `st.check_active_dispatch_ledger(target, dispatch_id, run_id, require_present=True)` 通过；
     2) 从已验证账本读取该 `dispatch_id` 的 `dispatch.requested` 事件，强制核对 **`req_ev["prev_hash"] == pre_head == staged["expected_head"]`**；
     3) 在持锁宿主进程内直接调用 `authorize_cumulative_bundle(resolved, task=target, bundle_sha256=staged["bundle_sha256"], dispatch_id=dispatch_id, run_id=run_id, state=st)` 签发并只读钉住 `ca-*`，随后 `unlink(missing_ok=True)` 清理 `cs-*`；
     4) 再执行 `return execute(exec_run, now_fn, started=started, control=control)`。
5. **顺手消除 astra P3（`:335-337`）**：将 `_cold_recover_host` 单行列表推导拆为显式轮次排序循环（+4 行，在总预算内）。

### 3. 最终端到端调用顺序、进程边界、锁归属与绑定字节

> **代码时序说明**：在不修改冻结文件 [supervisor_wake.py:384-393](file:///F:/codist/src/codist/supervisor_wake.py#L384-L393) 的前提下，`wrap_execute` **外层注册 `bl-*`** 位于 `:384`（先于 `:389-390` 的 `dispatch.requested / dispatch.started`，以满足 `F10` 预检失败零落账），而 `_wrapped` **进入 `lock_key_for_child` 并签发 `ca-*`** 位于 `:393` 线程池任务内（严格在 `dispatch.started` 落账之后、`execute` 启动 worker 之前）。

| 步骤 | 阶段与动作 | 所在进程 / 线程 | 持有的锁 | 绑定的关键字节与记录 |
|---|---|---|---|---|
| **0** | `stage_cumulative_bundle` 预授权 | 起督导前的宿主准备进程 | `pin_dir(state_dir)` 目录租约（此时无 `host.key` 独占锁） | 验 `code-bundle.json`(`0e664055…`)、`task.diff`(`10eeebe0…`)、`pub-*`、五文件与配置；写 HMAC `cs-(task, pre_head)` 绑 `expected_head` + `workspace_fp` + `config_inputs_digest` |
| **1** | `wrap_execute` 外层拍基线并验 `cs-*` | `codist.supervisor` 主线程 | `supervisor.lock` + `_ACTIVE_LOCK` + `pin_dir(state_dir)` | 拍实时 `RoundBaseline` 存 `blobs/`，验 `cs-*` 与 `baseline_digest/run.head_hash` 零漂移，写 HMAC `md/mr/m/bl/mreg` |
| **2** | 落账 `dispatch.requested` + `dispatch.started` | `codist.supervisor` 主线程 | `supervisor.lock` + `Ledger.locked()`（`ledger/.lock`） | 核对 `store.last()["hash"] == pre_head`；追加 `dispatch.requested`（**`prev_hash == pre_head`**）与 `dispatch.started`（绑 `did, rid, prompt_sha256, config_digest`） |
| **3** | `_wrapped` **持锁宿主内签发 `ca-*`** | `codist.supervisor` 池工作线程 | `_ACTIVE_LOCK` + `_STATE_LOCK` + **Windows `host.key` `dwShareMode=0` 独占锁** + `md/mr/m/bl/mreg/pub/ca` `share=0x01` 只读锁 | 命中进程内 `_KEY_LOCKS` 缓存取密钥；验账本 `started` 活跃且 `requested.prev_hash == pre_head`；调 `authorize_cumulative_bundle` 以真实 `bl.gates` 签发并只读钉死 `ca-(task, did, rid)`，删 `cs-*` |
| **4** | `execute` 启动 `HostReview` 与 worker | `codist.supervisor` 池线程 → worker 子进程树 | 持续持有 `host.key` `share=0` 独占锁及 7 个状态文件只读锁 | 写 `denylist-before.json`；剥离 `HOST_ENV_SCRUB` 派生沙箱 worker；起同进程 `HostReview` 守护线程 |
| **5** | worker 跑门禁并在运行目录写请求 | 沙箱 worker 子进程 | 无宿主锁（访问 `host.key` 会被内核拒 `winerr=32`） | 产 `run/workers/<rid>/gate-results.json` 与输出；写 `run/workers/<rid>/review-request-1.json`（绑 `task, did, rid, round=1`） |
| **6** | 外部转发器**只搬运请求字节** | 独立外部转发子进程 | **零宿主密钥操作**；仅目标目录原子替换写 | 校验 `(task, did, rid, round=1)` 后原样复制字节至 `dispatch/<task>/review-request-1.json`（保持 `request_sha256`） |
| **7** | `HostReview` → `BundleProducer` 采纳并出收据 | `codist.supervisor` 内 `HostReview` 线程 + 隔离门禁/`review` 子进程 | `_req_lock` + `_PUBLISH_LOCKS` + `pin_dir(dispatch/<task>)` + 重入 `lock_key_for_child` + 快照 `icacls` 只读锁 | 写 `rb-*` 首绑 `req_sha` → 验 `ca-*` 零漂移 → 快照隔离 `PYTHONPATH` 实跑门禁核对 `code_facts` → 写 `adm-*` → 零改写核对原包 `0e664055…` → 写 `rd-*` → 跑 `@2` 产 `reviews/<did>.json` → 验报告绑定写 `review-result-1.json` 与 `rdc-*` → worker 退 `0` 自动签发 `receipt.json` |

---

## 测试矩阵

全部作为离线确定性测试加入 `tests/test_supervisor_bundle.py`（禁外网 socket）：

| 编号 | 覆盖目标 | 执行构造与关键断言 |
|---|---|---|
| **T-01** | **F-04 核心反例（同 producer 签 `ca-*` 后新增/改文件/删 `code-bundle.json`）** | 构造单一 `prod` 注册 `bl-*` 并签 `ca-*`，**不重建 producer / 不重拍 baseline**，依次测试：① 新增普通文件 `src/sneaky.py`（门禁仍退 `0`）；② 修改已有文件 `src/thing.py` 或 `src/unbound.py` 1 字节（门禁仍退 `0`）；③ 删除或覆盖 `dispatch/<task>/code-bundle.json` 同时新增文件。断言：全部抛 `E_REVIEW_RECORD_STALE`、`load_admission(...) is None`、评审调用 **0** 次、原 `code-bundle.json` 与 `task.diff` 字节不变。 |
| **T-02** | **F-05 核心正反例（Windows 独立进程锁隔离 + 正式宿主时序签发 + 独立转发进程）** | 起督导前调 `stage_cumulative_bundle(root, task=TASK, bundle_sha256=pub.binding.sha256)`，随后走真实 `WakeService.tick` → `start_dispatch` → `worker.execute_prepared`。在模拟 worker 执行期内（宿主正持 `lock_key_for_child`）用 `subprocess.Popen([sys.executable, "-c", ...], env={..., "CODIST_BUNDLE_STATE_DIR": str(state_tmp)})` 启动**真实独立子进程**：① 子进程尝试调 `authorize_cumulative_bundle` / `HostBundleState.host_key()`，在 Windows 上断言必败（`E_REVIEW_RECORD_STALE` / `PermissionError` / `winerr=32`）；② 同一独立子进程仅读取 `run/workers/<rid>/review-request-1.json` 原样转发到 `dispatch/<task>/review-request-1.json`。断言：宿主内已提前签好 `ca-*`，桥回执 `completed`，评审精确 **1** 次，产真实 `receipt.json`（`artifact.hash == pub.binding.sha256`），原包字节不变。 |
| **T-03** | **无授权零改动、跨身份、复制签名、`cs-*` 防重放与冷重放幂等** | ① 无 `cs-*`/`ca-*` 普通零改动仍抛 `E_FIELD_OUT_OF_RANGE: /changed: no real workspace changes since round baseline`（评审 **0** 次）；② 跨 `dispatch_id`、跨 `run_id`、跨 `task`、把 A 的 `ca-*` 复制到 B 的 `_ca_name` 键均拒绝（评审 **0** 次）；③ `cs-*` 即使手工保留或复制到新 `head` 键，派工 B 因 `dispatch.requested.prev_hash != expected_head` 必拒；④ 同派工冷 `HostReview._process_request` 与新实例 `produce` 重放成功，累计评审仍为 **1** 次。 |
| **T-04** | **全维度漂移拒绝（预授权后 & 签 `ca-*` 后）** | 覆盖：① `stage_cumulative_bundle` 后、`start_dispatch` 前修改工作树或 `.codist/agents.json`，`wrap_execute` 在落账前拒 `STALE`（账本零新增 `dispatch.*`）；② 签 `ca-*` 后、首次 `adm-*` 前修改 `.codist/agents.json` 或 `gates`（门禁仍退 `0`）、篡改 `bl-*`、改 `declared`、改 `drawing_pin`、改 `task.diff`、改 `code-bundle.json`、预置绿实跑红，全部拒 `E_REVIEW_RECORD_STALE`，无 `adm-*`，评审 **0** 次。 |
| **T-05** | **第三处风险回归（累计采纳禁 `round >= 2`）** | 同派工第 1 轮累计采纳完成后，保持工作树不变投递 `review-request-2.json`（`round=2`）。断言：拒 `E_FIELD_OUT_OF_RANGE`（`/round`），无第 2 轮 `adm-*`/`rd-*`，评审累计仍为 **1** 次。 |

---

## 写集与行数

| 文件 | 是否属于 T02 冻结五文件 / `DRW-0059` `forbidden` | 行数变化与上限核算 | 说明 |
|---|---|---|---|
| `src/codist/supervisor_bundle.py` | **否 / 否** | `400 → ~397` 行（硬上限 `≤ 400` 行） | 新增 `stage_cumulative_bundle`、`wrap_execute/_wrapped` 预授权消费签发、`_snapshot` 前置查 `ca-*` + `round==1` 守卫及 P3 显式循环共约 `+27` 行；折叠文件内现有短包装函数（`_norm_at`、`_validate_root`、`_git`、`_format_file_diff` 等）约 `-30` 行，净减 ~3 行，单函数远低于 150 行上限。 |
| `tests/test_supervisor_bundle.py` | **否 / 否** | `1687 → ~1790` 行（测试文件无 400 行限制） | 更新 `_b32_record` 辅助键名，新增 T-01..T-05 用例（含真实 `subprocess` 跨进程锁隔离与独立转发器验证），保留全部存量用例通过。 |
| 其它仓库文件（含 `supervisor_bundle_state.py`、`supervisor_wake.py`、`worker.py`） | `supervisor_wake.py` 属 T02 冻结五文件；`worker.py` 属 `DRW-0059` `forbidden` | **0 行改动（完全不碰）** | 核心 B32 修复**无需修改任何第 3 个生产文件**。下述风险 6.3 若督导决定一并消除，仅需合并 `supervisor_bundle_state.py` 既有两把锁块（`399 → 397` 行，该文件同样不属于 T02 冻结五文件或 `forbidden`）。 |

---

## 第三处同类风险排查（Task 6）

除 F-04、F-05 外，逐行核查共发现 **3 处同类边界风险**（前 2 处在 `supervisor_bundle.py` 内零额外文件即可一并封闭，第 3 处给出精确 `file:line` 供督导裁决）：

1. **风险 6.1 · 累计包授权派工可无改动连续发起 `round=2..3` 重复抽签评审（建议在 B32 内直接封闭）**
   - **位置**：[supervisor_bundle.py:268-274](file:///F:/codist/src/codist/supervisor_bundle.py#L268-L274) · [supervisor_bundle.py:296](file:///F:/codist/src/codist/supervisor_bundle.py#L296) · [supervisor_bundle_state.py:353-357](file:///F:/codist/src/codist/supervisor_bundle_state.py#L353-L357)。
   - **机理**：累计包 `pub-*` 的 `request_sha256` 为 `""` 且 `:296` 在 `adopted` 时不改写 `pub-*`。第 1 轮完成后若结论为 `fail`，worker 不改任何文件直接投递 `review-request-2.json`，`check_round_consistency`（`:357`）不会拦截，`_snapshot` 会再次命中同一 `ca-*` 对**完全相同的零改动制品**发起第 2、3 轮 delta 评审。
   - **最小封闭**：在 `_snapshot` 验过 `ca-*` 后加一行 `if round_num != 1: raise _err("E_FIELD_OUT_OF_RANGE", "/round", "cumulative bundle authorization only admits round 1")`。
2. **风险 6.2 · Windows 上 worker 启动后至首次请求前 `pub-*` 未纳入只读句柄钉锁（建议在 B32 内直接封闭）**
   - **位置**：[supervisor_bundle.py:397](file:///F:/codist/src/codist/supervisor_bundle.py#L397) vs [supervisor_bundle.py:291](file:///F:/codist/src/codist/supervisor_bundle.py#L291)。
   - **机理**：`:397` 外层 `lock_key_for_child` 只钉住了 `md/mr/m/bl/mreg`（`ca-*` 由 `_write_signed(..., pin_lock=True)` 自动钉住），而预置的 `pub-*` 要等到 `:291` 收到请求跑门禁时才被钉住，存在启动至请求间的未钉锁窗口。
   - **最小封闭**：在 `wrap_execute` 中当 `staged is not None` 时，把 `_state_name("pub", target, staged["bundle_sha256"])` 一并并入 `:397` 的 `protected_files`。
3. **风险 6.3 · 同进程多线程下 `HostBundleState.host_key()` 释放 `_STATE_LOCK` 导致的 Windows `winerr=32` 竞争（已在 r1 实测暴露）**
   - **位置**：[supervisor_bundle_state.py:247-262](file:///F:/codist/src/codist/supervisor_bundle_state.py#L247-L262) vs [:266-268](file:///F:/codist/src/codist/supervisor_bundle_state.py#L266-L268)；实证见 [20-r1-unittest-bundle-attempt1.out:49](file:///F:/codist/dispatch/M10/toolfix-b32/run/20-r1-unittest-bundle-attempt1.out#L49)。
   - **机理**：`host_key()` 在 `:251` 提前释放 `_STATE_LOCK`，随后在锁外（`:255-256`）用 `O_RDONLY` 打开 `host.key`；若同进程另一线程（如 `HostReview` 轮询线程与 `_wrapped` 线程，或并发测试线程）恰在此微秒进入 `lock_key_for_child`（`:268`）执行 `CreateFileW("host.key", ..., share=0)`，Windows 因存在未关闭同进程读句柄而报 `winerr=32`。
   - **最小封闭**：将 `supervisor_bundle_state.py:247-262` 合并进同一个 `with _STATE_LOCK:` 块（文件从 `399` 行降至 `397` 行，不触及任何 T02 冻结五文件或 `DRW-0059` `forbidden` 模块）。若本轮严格限定 2 文件写集，可单独登记或由督导授权并入第 3 文件。

---

## go/no-go

**结论：`GO`（B32 按 `1-A + 2-C` 修完并通过复审提交后，可 100% 恢复官方受管 T02 证据收尾与验收链路，零手造收据、零手补账本事件；起跑前需按序执行以下 3 项非代码运行准备）**：

1. **先独立提交 `toolfix-b32` 写集并复核五文件冻结哈希**：仅暂存提交 `src/codist/supervisor_bundle.py`、`tests/test_supervisor_bundle.py`（及若并入风险 6.3 的 `supervisor_bundle_state.py`），复跑 `code_bundle.verify_bundle('.', 'dispatch/DRW-0059/T02/code-bundle.json')` 确认 `0e664055…` 与 `10eeebe0…` 未变。
2. **修正 `dispatch/DRW-0059/T02/task_guidance.md:15` 的终态指令**：当前 [:15](file:///F:/codist/dispatch/DRW-0059/T02/task_guidance.md#L15) 仍写有“若 pass/pass-with-notes……`terminal 写 ready_to_accept`”，但 `declared_pause`（[worker_notifier.py:27,61-73](file:///F:/codist/src/codist/worker_notifier.py#L61-L73)）仅接受 `PENDING_STATES`，写入 `"ready_to_accept"` 会使 `worker.py:401` 直接抛 `NotificationInputError` 阻断 `.done.json` 与 `receipt.json` 生成。须通过 `supervisor_preview.write_task_guidance` 改为：**通过时只写运行目录 `gate-results.json` 与 `report.md`（首行 `STATUS: done`）、不创建 `terminal.json` 并以退出码 `0` 正常结束**。
3. **退役 `seq=1744` 已拒终态 → 调 `stage_cumulative_bundle` → 起官方督导与纯转发器**：当前账本尾 `seq=1744` 为 `D-f1e67c04…` 的 `proposal.decided(denied)`；按 `seq=1736` 同款受管流程追加 `task.activated(DRW-0059/T02, rev=2)` 退役旧尝试后，在该最新账本 `HEAD` 上执行一次 `supervisor_bundle.stage_cumulative_bundle(root, task="DRW-0059/T02", bundle_sha256="0e664055…")`，再启动 `scripts/supervisor_watch.py` 与外部纯转发脚本（仅原样搬运 `run/workers/<rid>/review-request-1.json → dispatch/DRW-0059/T02/review-request-1.json`，并在 `reviews/<did>.json` 落盘后执行 `icacls reviews/<did>.json /inheritance:e` 恢复沙箱继承读权限），即可由官方 `WakeService` 自动走完 `dispatch.started → 宿主内签 ca-* → @2 评审 → worker receipt.json → task.completed → review.requested → P2-DEBT + task.accepted`。
