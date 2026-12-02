STATUS: blocked
PROPOSE: repair

# DRW-0059 rev2 / T04 阻塞回执（宿主准入凭证与生产桥单次调用接缝）

## 结论

- 本轮已完成 `DRW-0059 rev2 / T04` 写集内的全部实现与 `astra-r1.md` 中 **12 条写集内 findings（F01、F02、F04 孤立记录与回滚检查、F05、F07、F08 失败回滚、F10、F11、F12、F13、F14、F15）的修复**；6 条验收测试（`C-12…C-17`）与 3 条原有 `tests/test_supervisor_bundle.py` 业务测试**全部通过**，目标文件行数满足硬顶（`399 / 396 / 400`，`supervisor_wake.py` 净增 `0`），`git diff --check` 为 `0`，`arch check` 对本任务文件 0 报错。
- 阻塞原因：Astra R1（`dispatch/DRW-0059/T04/astra-r1.md`，`verdict: fail`，`P0=0 P1=12 P2=4 P3=0`）中有 **4 条 findings（F03、F06、F09、F16）直接触及 `DRW-0059 rev2 / T04` 的 `forbidden`、`must_not` 或 `declarations.writes` 边界**。按硬规矩（worker 不得改禁止文件、不得自裁改图、`pass` 前只写 `blocked.md`），提交 `PROPOSE: repair` 请督导裁定并在 `DRW-0059 rev3` 调整写集/禁令或确认边界。

---

## 起点（换机续跑快照复述）

开工前在 `HEAD = e4d5fc45` 执行 `git status --short` 与 `git diff --stat`，工作树相对于 `HEAD` 干净，但 `git log` 已含前序未受理的 WIP 提交（无 `report.md`，未过 astra 自评审）：

1. **`c3b2d678`（T01 未受理 WIP）**：
   - `src/codist/supervisor_bundle.py`（398 行）：已含基线捕获、diff/manifest 构建与原子发布、首绑记录与 `HostReview` hook 初版。
   - `src/codist/supervisor_wake.py`（400 行）：已挂接 `supervisor_bundle.ensure_host_review_hook()` 与 `wrap_execute(...)`。
   - `tests/test_supervisor_bundle.py`（1098 行）：含 3 条 AC-229 业务测试（直接构造 `produce(code_facts=...)` 等实现耦合调用）。
2. **`93d35d70`（三线暂停未受理 WIP）**：
   - `src/codist/supervisor_bundle_state.py`（339 行）：含初版宿主状态存储与三态分类草稿，未跑测试、未过审。
   - `src/codist/review_checks.py`（1817→1893 行，属无关任务 `DRW-0056/T02` WIP，导致 `arch check` 存在 1 条既知无关红；本任务禁止触碰 `review*.py`）。
3. **`tests/test_supervisor_bundle_state.py`**：起点不存在，本轮按 T04 新建。

---

## 阻塞点（4 条图纸/禁令边界冲突）

| ID | 级别 | 卡在哪个对象的哪条规则 | 事实与证据（`file:line`） | 可执行的下一步（`DRW-0059 rev3` 建议） |
| --- | --- | --- | --- | --- |
| **F03** | P1 | `DRW-0059 rev2 T04` `forbidden` 禁止修改 `worker.py`、`channel_adapter.py`、`process_tree.py`；`must_not` 禁止新增账本事件类型 | 1) 真实 worker 环境清洗入口在 `src/codist/worker.py:388` 与 `src/codist/channel_adapter.py:49`（均在 `forbidden` 内），无法在不改这两文件的情况下清洗 worker 子进程环境。<br>2) 同 UID/Administrator 子进程在 POSIX 上对 `0o600/0o700` 文件仍有属主权限；跨平台强隔离宿主密钥或冷启动防全目录回滚（亦关联 F04 的独立外部锚点）需要独立低权 OS 身份/受限令牌（需改 `process_tree.py`）或督导专属账本准入事件（触碰 `must_not` 禁增事件类型）。 | 二选一：<br>A. 放开 `worker.py`、`channel_adapter.py` 清洗 worker 环境变量 + 在图纸明确同机单用户离线测试下的 OS 隔离边界（或引入独立受限令牌/外部守护进程方案并放开 `process_tree.py`）；<br>B. 允许新增督导独占账本准入/首绑锚点事件，彻底摆脱同 UID 本地密钥隔离。 |
| **F06** | P1 | `DRW-0059 rev2 T04` `forbidden` 禁止修改 `process_tree.py`；单用户离线测试环境无独立低权 OS 账号 | `supervisor_bundle_state.py:103-113` 在 Windows 通过 `icacls /deny *S-1-1-0:(OI)(CI)(WD,AD,WEA,WA,DC,DE)` 阻止门禁写/建/删，在 POSIX 通过 `0o555`/`~0o222` 只读；但同属主/管理员身份子进程仍可执行 `chmod u+w` 或 `icacls /remove:d` 解除只读保护。要让子进程无法修改 ACL/权限本身，必须在受限令牌或不同 OS 身份下拉起子进程（涉及 `src/codist/process_tree.py` 且依赖运行环境具备降权能力）。 | 在 `rev3` 放开 `process_tree.py` 引入受限子进程令牌/低权身份执行门禁，或由督导明确离线单用户环境对“门禁输入只读副本”的验收深度（禁止直接写入 vs 防主动提权改 ACL）。 |
| **F09** | P1 | `DRW-0059 rev2 T04` `forbidden` 禁止修改 `src/codist/review*.py`（`review.py`、`review_channel.py`） | `supervisor_bundle.py:378-383` 已在 `claim_round_invocation` 前后均执行 `_verify_before_consumer`，并在通道返回后复核报告绑定；但 `src/codist/review.py:810`（`code_bundle.verify_bundle(args.root, args.artifact)`）不接受宿主传入的预期 `(path, sha256, bytes_len)` 参数，且 `review_channel.py` 无法透传该参数或改传不可替换的只读快照视图，因此 `claim_round_invocation` 之后到 `review.py:810` 首次打开文件之间仍存在理论替换窗口。 | 在 `rev3` 放开 `src/codist/review.py` 与 `src/codist/review_channel.py`（增加只读预期绑定参数如 `--expected-bundle-sha256` / `--expected-bundle-bytes` 或由桥交付不可变副本路径），让消费者在首次读取时直接核对宿主预期摘要（与 `investigation-supervisor-bundle.md` §2/第 6 条一致）。 |
| **F16** | P2 | `drawings/DRW-0059.md:856-861` `declarations.writes` 仅登记 4 个文件，未包含 `tests/test_supervisor_bundle.py` | `dispatch/DRW-0059/T04/prompt-repair.md` 允许修改 `tests/test_supervisor_bundle.py` 中的实现耦合断言，且 T04 移除 `produce(code_facts=...)` 并强制宿主令牌 `AdmittedRequest` 后必须适配该文件；但 rev2 注册写集未列出它，导致 `declared` 与真实修改集不一致。 | 在 `rev3` 将 `tests/test_supervisor_bundle.py` 加入 T04 `declarations.writes`。 |

> 说明：F08 涉及“最后一次全树扫描与 `os.replace` 清单提交之间同用户并发写入”的 OS 级竞态窗口——本轮已在 `publish_bundle` 补齐发布前备份与异常回滚（`prev_diff` + `prev_bundle` 逐字节恢复），但彻底消除同用户并发写入窗口同样依赖工作区只读/隔离边界（与 F06/F09 同源）。

---

## 本轮已完成的写集内改动（保留在工作树，未 commit）

1. **三态识别与宿主凭证权威（`src/codist/supervisor_bundle_state.py`，396 行；`src/codist/supervisor_bundle.py`，399 行）**
   - `ManagedState(UNMANAGED | MANAGED | CONFLICT)`：`verified_ledger_events()` 校验整条事件链并比对 `HEAD.json` 链尾；账本缺失（即使已有宿主标记）、损坏或与 `HEAD.json` 不一致、同 `dispatch_id`/`run_id` 与 task 冲突均返回 `CONFLICT`，零通道调用且不回退 `orig_run`（闭环 **F01**）。
   - `HostBundleState` 独占位于工作区外的宿主状态目录，使用 HMAC-SHA256 对所有状态文件（`md`/`mr`/`m`/`mreg`/`bl`/`rb`/`adm`/`pub`/`rd`/`rdc`）签章并绑定 `repo_id`；`register_managed_dispatch` 增加 `mreg-*` 最终提交点，支持中断后一致重试并拒绝冲突（闭环 **F13**）。
   - `AdmittedRequest` 增加宿主私有令牌 `host_token`（`_ADMIT_TOKEN`），`_make_state` 校验 `state.root`，`_produce_with_key` 严格校验宿主签发令牌、`round_num <= max_rounds`、`path` 归属（闭环 **F05**）。
   - `assert_not_rolled_back` 核对已知密钥指纹、已首绑记录、`rd`/`rdc`、回执、报告、账本 `review.requested` 与磁盘清单 `pub-*`；`claim_round_invocation` 拒绝无 `rd-*` 的孤立 `rdc-*`（返回 `E_REVIEW_RECORD_STALE`）（闭环 **F04** 代码层）。
2. **材料键完整字段与冻结副本一致性（`compute_material_key` / `drawing_pin_info` / `gate_inputs_digest`）**
   - 覆盖：`baseline_mode`、`baseline_digest`、全树 `snapshot_digest`、排序后的逐文件变更记录（`path, kind, before_sha256/size/fs_mode/git_mode, after_sha256/size/fs_mode/git_mode`）、`diff_sha256`、`diff_len`、`drawing_pin`、`declared_sha256`、`gate_inputs_digest`（含 `.codist/agents.json`、`arch/ARCH-0001.md`、`arch/ratchet.json`、`arch/clock-allowlist.json`、`prd/REGISTRY.json`、门禁定义以及过滤后的门禁相关账本事件序列，排除 `note.recorded` 等无关事件）。
   - 材料键直接从门禁与 `build_bundle` 共用的冻结副本 `snap_root` 计算，并在门禁前后与 live root 交叉比对（闭环 **F07**）；`_materialize_snapshot` 保留 POSIX `0o755` 可执行位（闭环 **F15**）；门禁执行使用 `_run_watched` 监控 `MAX_GATE_OUT_BYTES` 并有界读取输出（闭环 **F14**）。
   - 先判旧请求再判材料，材料漂移或还原统一返回 `E_REVIEW_RECORD_STALE`。
3. **生产桥与独立入口共用单轮授权、绑定与持久 claim**
   - `handle_request` 与 `HostReview._wrapped_run` 共用 `check_active_dispatch_ledger`（校验 `dispatch.requested` + `dispatch.started`，排除 `ended`/`reconciled`，并核对 `supervisor_judge.resident_attempts` 的 `IN_FLIGHT` 状态与当前 pin，闭环 **F02**）、`bind_round_request`（发布前排他写 `rb-*` 防止败者覆盖胜者清单，闭环 **F10**）和 `claim_round_invocation` / `complete_round_invocation`（`rd-*` / `rdc-*`）。
   - `HostReview._wrapped_proc` 增加 `_cold_replay_proc`：冷重启即使保留 `review-result-1.json`，也能在 `orig_proc` 短路前查宿主记录，验证材料键/请求摘要/报告绑定后零评审调用地逐字节重建 `task.diff` 与 `code-bundle.json`（闭环 **F11**）。
   - `handle_request(..., invoke_review=None)` 仅记 `outcome="built_only"`（不伪造 `completed`），非零返回不写 `rdc-*`，成功返回前核验报告绑定（闭环 **F12**）。
   - `publish_bundle` 在写入 `task.diff` 前备份既有 `prev_diff`/`prev_bundle`，任一提交前/读回漂移异常时恢复原对文件（闭环 **F08** 回滚逻辑）。
4. **薄挂接（`src/codist/supervisor_wake.py`，400 行，净增 0）**
   - 仅保留 `ensure_host_review_hook()` 与 `wrap_execute(...)` 挂接，净增 0 行。

---

## 自证命令、退出码与结果

> 环境说明：本机无 `py` 启动器，全部命令以单一解释器 `python -X utf8`（Python 3.12.9）执行。

### 1. 六条 T04 验收测试（`C-12…C-17`，全绿）

| 用例 | 命令 | 退出码 | 结果 |
| --- | --- | --- | --- |
| C-12 | `python -X utf8 -m unittest tests.test_supervisor_bundle_state.BundleState.test_known_dispatch_wrong_run_never_falls_back` | `0` | `Ran 1 test in 0.186s OK` |
| C-13 | `python -X utf8 -m unittest tests.test_supervisor_bundle_state.BundleState.test_cold_managed_bridge_without_producer_calls_no_review` | `0` | `Ran 1 test in 0.075s OK` |
| C-14 | `python -X utf8 -m unittest tests.test_supervisor_bundle_state.BundleState.test_missing_or_rolled_back_first_binding_fails_closed` | `0` | `Ran 1 test in 0.316s OK` |
| C-15 | `python -X utf8 -m unittest tests.test_supervisor_bundle_state.BundleState.test_same_diff_different_baseline_or_drawing_pin_is_stale` | `0` | `Ran 1 test in 0.336s OK` |
| C-16 | `python -X utf8 -m unittest tests.test_supervisor_bundle_state.BundleState.test_real_bridge_restart_rebuilds_without_second_review` | `0` | `Ran 1 test in 1.474s OK` |
| C-17 | `python -X utf8 -m unittest tests.test_supervisor_bundle_state.BundleState.test_gate_input_is_read_only_with_separate_output` | `0` | `Ran 1 test in 0.797s OK` |

### 2. 回归测试

- `python -X utf8 -m unittest tests.test_supervisor_bundle`：退出码 **`0`**，`Ran 3 tests in 104.983s OK`（3 条原有业务断言全部保留且通过）。
- `python -X utf8 -m unittest tests.test_supervisor_wake`：退出码 **`1`**，`Ran 30 tests in 13.698s FAILED (failures=25, errors=2)`。
  - 说明：失败全部集中在 `DirectDispatch` 旧 M9 夹具（该夹具在无宿主准入记录的情况下直接向工作区预写伪造 `code-bundle.json` 且其最小 `ARCH-0001.md` 缺 `clock.py`，触发 T04 宿主准入校验拒绝 `E_REVIEW_RECORD_STALE: existing bundle unaccounted for by host admission state`）；`tests/test_supervisor_wake.py` 不在本任务写集内，未触碰，Astra R1（`astra-r1.md:44`）亦明确排除该既有夹具。

### 3. 架构检查、行数与差异卫生

- `python -X utf8 -m codist.arch check arch/ARCH-0001.md --root .`：退出码 **`2`**，**仅有 1 条既知无关红**：
  ```text
  E_ARCH_RATCHET_GROWTH /ratchet/src/codist/review_checks.py: src/codist/review_checks.py 从 1817 增到 1893，无足额增长审批
  arch.line_limit: 400
  W_ARCH_PLANNED_MATERIALIZED /modules: src/codist/gate_pairing.py 已落盘但 ARCH 仍标 planned（施工期告警；转正前禁止 arch register 与收口）
  W_ARCH_PLANNED_MATERIALIZED /modules: src/codist/supervisor_bundle_state.py 已落盘但 ARCH 仍标 planned（施工期告警；转正前禁止 arch register 与收口）
  W_ARCH_BUDGET_UNCALIBRATED /drivers/7/calibrated: 预算尚未校准
  ```
  `src/codist/review_checks.py` 为 `DRW-0056/T02` 既知 WIP（非本任务写集且禁止修改）；本任务 3 个源码文件 **0 条 arch error**。
- 三个目标文件行数：
  - `src/codist/supervisor_bundle.py`：**399** 行（≤400）
  - `src/codist/supervisor_bundle_state.py`：**396** 行（≤400）
  - `src/codist/supervisor_wake.py`：**400** 行（相对基线净增 **0**）
- `git diff --check`：退出码 **`0`**（无输出）。

### 4. 自评审记录

- R1 命令：`python -X utf8 scripts/review.py --prompt-file dispatch/DRW-0059/T04/review-task-r1.md --out dispatch/DRW-0059/T04/astra-r1.md --model gpt-6.2-astra --effort high --timeout 2400`
- 退出码：`0`；结论：`verdict: fail`（`P0=0 P1=12 P2=4 P3=0`），全文见 `dispatch/DRW-0059/T04/astra-r1.md`。
- 因 F03/F06/F09/F16 四条阻塞项在 `DRW-0059 rev2` 写集与禁令下必然继续被 astra 判 `fail`，未重复空转 R2，先修完其余 12 条并全量自证后按规程写 `blocked.md` 申请 `PROPOSE: repair`。

---

## 纪律核对

- 未执行 `git commit`。
- 未修改任何禁止文件（`review*.py`、`closure*.py`、`drawing*.py`、`worker.py`、`channel_adapter.py`、`process_tree.py`、`code_bundle.py`）。
- 未修改账本、图纸、PRD、ARCH、reviews。
- 未写 `report.md`（仅在 astra `verdict: pass` 后方可写入）。
