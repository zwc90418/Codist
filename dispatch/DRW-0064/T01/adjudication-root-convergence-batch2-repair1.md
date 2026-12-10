# DRW-0064/T01 Batch 2 第一次修复裁决

> 时间：2026-12-10T09:00:04+08:00  
> 状态：Batch 2 首次实施未通过督导/独立复审；允许第一次修复。不是 T01 受理，不是正式 HostReview。  
> 授权：`operator@2026-12-10T02:34:56+08:00:t01-root-convergence-implementation-and-supervision#DRW-0064/T01`  
> 写集自主权：`operator@2026-12-10T07:34:03+08:00:t01-file-and-writeset-autonomy#DRW-0064/T01`

## 结论

Batch 2 attempt 27 的 12 项新测试、212 项 Batch 1 回归、290 项受影响套件与 C-02–C-08 全部通过，19 份证据哈希、34 份源码/测试哈希、1,109 个受保护对象与官方账本后缀均核验一致。但督导独立复现与 `gpt-6.2-sol/xhigh` 只读复审共同确认：当前实现仍有 1 个 P0、8 个 P1 与 2 个 P2，不能标记 Batch 2 完成。

本裁决接受并合并下列问题，允许第一次修复。修复只关闭这些已确认问题，不提前迁移 Batch 3–5 的其它生命周期，不受理 T01、不请求正式 HostReview、不写 Git、不启动 T02。

## 已确认问题与必修要求

### R-01（P0）文档评审策略跨生效点时复用旧批准

- 位置：`registration_transaction.py:152,269-299`。
- 复现：`run/t01-supervisor-verify-batch2-20261210/probe_p0_policy_cutover.py`。Phase A `effective_at_prep=False, gate_checked=True`，Phase B 同一 HEAD 下策略已生效，当前代码仍返回空 findings 并设置 `_approved`。
- 必修：`PreparedReceipt` 必须绑定 Phase A 实际核验过的策略与收据证明指纹；Phase B 用当前 `WriteView.visible` 复算并精确比较。策略、作者绑定、可信 exec 或收据证明任一变化，返回 `E_REVIEW_RECORD_STALE`，零事件、零投影，要求重新准备。相同策略的普通重放仍须成功。

### R-02（P1）注册路径仍有锁内普通 I/O 或完整快照解析

- 位置：`supervisor.py:149-153`、`arch_register.py:372-421,471-480`、`drawing_rituals.py:342-353`、`drawing.py:858-861`、`prd.py:469-470`、`milestones.py:852-855`。
- 复现：`probe_arch_supervisor_lock_io.py` 记录督导 ARCH 路径锁内两次候选读取；`probe_amend_apply_projection_recovery.py` 记录 amend 快照写入时锁深度为 1。
- 必修：
  1. supervisor ARCH 代签改走 `arch_register.register_file` 的锁外准备/锁内提交入口，sign 在 Phase A 使用同一可见视图；不得先开 `registration_transaction.begin` 再读候选、跑评审门、测树或写快照。
  2. amend 的 `drawing.validated` 新快照必须在 Phase A 锁外写入；Phase B 只做有界 `stat+SHA-256`、CAS 与中央提交。
  3. PRD/milestones 可见重放不得在锁内调用完整 `verify_snapshot_artifact` / `verify_plan_snapshot` 解析；锁内只做有界哈希，完整解析移到 Phase C。
- 范围边界：`amend_apply` 的候选重验、正本替换与 task/drawing activation 属于裁决明确留给 Batch 3 的 amend 生命周期，本修复不提前迁移；但本批新增的注册快照写边必须在锁外。

### R-03（P1）Phase C 可用旧事件前缀覆盖新投影

- 位置：`plan_inputs.py:236-264`、`prd_registry.py:169-219`、`arch_snapshot.py:231-257`、`drawing_archive.py:300-377`。
- 复现：`probe_stale_projection_prefix.py` 先用 rev2 发布，再用陈旧 rev1 前缀发布，当前 plan 从 rev2 回退到 rev1。
- 必修：投影锁内必须无写锁地重读当前已验证物理账本与当前可见前缀，再发布最新可见投影；截止点不得早于本次提交视图。传入的旧前缀只能用于证明本次事件已提交，不能作为覆盖新投影的权威。plan 发布不得强制 `latest_rev == target_rev` 而回退或拒绝更新；应确认 target 已在当前可见前缀中并发布最新版本。

### R-04（P1）drawing 投影重建未 fail-closed，且 OWNERS 不确定

- 位置：`drawing_archive.py:315-377`、`ownership.py:1152-1205`。
- 复现：`probe_drawing_snapshot_fail_closed.py` 删除非 target 历史快照后新发布器仍成功；既有 `drawing_registry.rebuild_entries` 返回 `E_REGISTRY_ARTIFACT`。`probe_amend_apply_projection_recovery.py` 删除 `OWNERS.json` 后 amend 重放返回 0 但不补表。
- 必修：
  1. 发布器复用 `drawing_registry.rebuild_entries` 的权威条目重建与 orphan/drift 检查；任何可见事件快照缺失、篡改、重复冲突或 registry orphan/drift 均拒绝发布。
  2. OWNERS 必须从全部可见已核快照按事件顺序确定性重建，不读取现有 OWNERS 作为输入；历史版本独有的属主条目按“只增不减、后版覆盖同 path”的规则保留。
  3. amend 可见重放必须进入幂等 publish 路径，零新增事件地补齐 registry、OWNERS 与事件绑定归档。

### R-05（P1）普通图纸注册未绑定 Markdown 归档字节

- 位置：`drawing_rituals.py:122-137`、`drawing_archive.py:289-297,359-368`。
- 必修：普通 `drawing register` 的新事件 actor 必须绑定归档字节 SHA-256（可新增 `archive_sha256` 字段，并纳入 `bound_archive_sha`）；发布前校验归档存在且哈希匹配。缺失/篡改 fail-closed，获准补写时只能写与事件摘要匹配的字节。signed/amend 既有 `signed_archive_sha256` / `apply_source_sha256` 语义不变。
- 兼容：历史事件没有任何归档摘要时保持显式 legacy 语义，不得伪造历史摘要；新事件必须严格绑定。

### R-06（P1）PRD 快照可被改写首签事实

- 位置：`prd_registry.py:138-166`、`prd.py:284-309`。
- 必修：PRD 快照校验必须绑定首注册事件的 `confirmed_by`、`confirmed_at`、`authorization`，并把原始快照字节与 canonical `artifact_bytes(machine, prd_hash, digest)` 精确比较；只改 signature 字段或 JSON 字节形态均拒绝。重放只使用首注册事件与首注册快照，不得用后到 confirmation 覆盖。

### R-07（P1）图纸重放把历史事件与自身比较

- 位置：`drawing_rituals.py:202-207`、`drawing.py:854-863`、`registration_transaction.py:214-220`。
- 必修：以**当前请求**的 actor、payload、`cause_seq` 构造 central plan；只有 `replayed_visible` 后才使用历史事件恢复投影。请求 actor 来源摘要或 cause 不同必须冲突。R-05 新增归档摘要的兼容规则仅适用于明确缺少该字段的历史事件，且其余字段必须全部匹配。

### R-08（P1）ARCH 重放把新签名时间当成同版改写

- 位置：`arch_register.py:388-419`、`arch_ratchet.py:180-213`、`supervisor_queue.py:147-156`。
- 必修：同 revision 同 `arch_hash` 时，验证首注册快照；仅允许候选 `confirmation` 变化，正文与 ratchet marker 漂移仍拒绝。棘轮重放使用首注册快照字节，不用新签名全文哈希误判 `E_ARCH_REVISION_REWRITTEN`；事件与投影保留首注册事实。

### R-09（P1）PRD 重签隐藏重试与正文发布竞态

- 位置：`prd.py:534-579`、`prd_registration.py:403-417`。
- 必修：
  1. `prd.resigned` 的 central semantic match 将 `confirmed_at` 视为写者赋值字段；比较签名意图（`confirmed_by`、`superseded`、`validator`、`authorization`、hash/digest），重放复用首个事件的有效签名时间。未来屏障后的同意图重试应 `LedgerBusy`/deferred，不应因时钟推进判冲突。
  2. PRD 确认正文发布使用稳定 sidecar 锁下的比较—原子替换；`_resign_prd` 与 `write_confirmation` 必须合作。目标字节在比较后被他人改变则 `E_HEAD_MISMATCH`，不得覆盖；临时文件唯一并 fsync。
- 本裁决明确批准修改 `prd_registration.py`，但仅限上述串行化发布接缝；签署身份、授权与注册门判据不得改变。

### R-10（P1）RUN-DEBT 到期判断停留在 Phase A

- 位置：`drawing.py:389-425`、`drawing_rituals.py:182-217`、`run_debt.py:254`。
- 必修：Phase A 准备债务数据；Phase B 按 `tx.moment.date()` 重算到期阻塞项与精确可豁免 `finding_hash`。跨日新出现的阻塞不得提交；已精确豁免的项仍按 N-05 放行。拒绝路径必须零事件、零投影。

### R-11（P2）AST 与锁内 I/O 证据未覆盖真实提交边

- 位置：`tests/test_registration_write_tx.py:692,908`、`tests/test_ledger_write_tx.py:98`。
- 必修：AST/触发集测试必须观测真实 `_commit_raw` 提交边，而非只记录 `write_tx` 调用；覆盖可见首写、可见重放、隐藏/延期、冲突/拒绝、督导 ARCH 代签与 amend 快照边。锁内 I/O 探针覆盖 `Path.open/read_bytes`、全树扫描、子进程与投影写，断言拒绝路径零事件、零投影和具体错误码。

### R-12（P2）milestones rev43 缺切换接续证据

- 事实：seq 2023 的 `PLAN rev43` 事件摘要 `59cb307ddbfaab0c3a1108021eb6d1ec233764de363f8ed45621ceab0cb8c97b` 与当前 `docs/plan.milestones.json` canonical digest 完全一致；`docs/plan.milestones.rev43.json` 不存在。
- 必修：实现严格的已上线版本补档函数/入口：只从指定可见事件与当前投影读取，核 event seq/type/object、canonical `plan_digest`、PRD/ARCH pin 与计数后，写不可变 `docs/plan.milestones.rev43.json`；任一不符即拒，已有异字节拒绝。允许本次为 rev43/seq2023 生成该快照并记录 SHA-256。不得据此猜造其它历史版本，不改历史账本。

## 生产写集

允许修改以下既有文件：

- 中央/注册：`registration_transaction.py`、`supervisor.py`、`arch_register.py`、`arch_ratchet.py`、`prd.py`、`prd_registry.py`、`prd_registration.py`、`milestones.py`、`plan_inputs.py`。
- drawing/投影：`drawing.py`、`drawing_rituals.py`、`drawing_archive.py`、`ownership.py`。
- 如确需新助手模块，先返回精确拆分理由与归属；督导可按操作员 07:34 写集自主权裁决，不让 worker 自行扩 ARCH。

测试允许更新：`tests/test_registration_write_tx.py`、`tests/test_registration_transaction.py`、`tests/test_document_registration_cutover.py`、`tests/test_drawing_amend.py`、`tests/test_m10_rituals.py`、`tests/test_arch_ratchet_anchor.py`、`tests/test_arch_snapshot.py`、`tests/test_prd_register.py`、`tests/test_milestones_confirm.py`、`tests/test_drawing_archive.py`、`tests/test_ledger_time_view.py`、`tests/test_ledger_write_tx.py`。

禁止：新增事件类型、改 PRD/ARCH/图纸/通道配置、删改既有断言、加 skip/expectedFailure、把 `arch check` 红写绿、伪造 C-01、写 Git、请求 HostReview、推进 T02。

## 必须证据

1. 本裁决 12 项逐项先红后绿或真实反例探针；督导目录四个现有探针修复后必须退出 0。
2. Batch 2 12 项、Batch 1 212 项、受影响 19 套件、C-02–C-08 全量复跑。
3. `supervisor.py` 不超过 400 行；所有触碰封顶文件不超限；LF、单函数、零新增分号、实际写集与 1,109 保护对象审计。
4. `arch check` 正本/rev75 继续只报告 seq 2157/2161 例外；棘轮、规则、`git diff --check`、账本全量校验通过。
5. rev43 补档正例与 digest/pin/计数/异字节拒绝反例；记录最终快照 SHA-256。
6. 不跑全量 `unittest discover`，不启动 nested review；完成后回 idle / `propose_pending`，交督导复核与独立复审。
