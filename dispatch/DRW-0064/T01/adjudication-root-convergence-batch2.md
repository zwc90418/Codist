# DRW-0064/T01 Batch 2 实施裁决：注册、授权与快照

> 时间：2026-12-10T07:26:13+08:00  
> 状态：操作员已批准 milestones 快照路径，允许执行 Batch 2；不是 T01 受理，不是正式 HostReview。  
> 授权：`operator@2026-12-10T02:34:56+08:00:t01-root-convergence-implementation-and-supervision#DRW-0064/T01`  
> 新增制品授权：`operator@2026-12-10T07:26:13+08:00:t01-batch2-plan-snapshot#DRW-0064/T01`  
> 上位裁决：`dispatch/DRW-0064/T01/adjudication-root-convergence-implementation.md`、`dispatch/M10/root-convergence-final-plan.md`

## 1. 唯一业务目标

把四类注册公共底座、PRD 注册/重签、ARCH 注册、milestones 确认、普通图纸注册及底层授权/收据子门迁入中央写事务，使业务前件、幂等/后缀判定、盖章、物理追加、可见性与投影发布引用同一次决定。文件副作用采用“事件前不可变快照 + 事件可见后确定性投影”，隐藏/延期事件不得发布投影。

不得提前迁移 activation、drawing close/reopen/waiver/amend 生命周期、dispatch、review、督导租约或 closure；除 `drawing.validated` 的 amend 生产者必须改走中央提交外，其余留 Batch 3–5。

## 2. 九项契约裁决

### 2.1 P-08 / N-05 归属

- P-08 的低层 `Ledger.record_grant` / `record_waiver` 纳入 Batch 2，经中央入口写入。
- 高层 `GrantCli.record` 留 Batch 3；本批不改 `grant.py` 的高层接线。
- N-05 只在 Batch 2 普通图纸注册路径实现一次；Batch 3 只做回归，不重复认领。

### 2.2 快照与投影

| 类型 | 事件前不可变载体 | 事件可见后投影 |
|---|---|---|
| PRD | `prd/<id>.rev<n>.json`（完整 machine 字节） | `prd/REGISTRY.json` |
| ARCH | `arch/<id>.rev<n>.md` | `arch/REGISTRY.json` |
| drawing | `drawings/<id>.rev<n>.json` + `drawings/archive/<id>.rev<n>.md` | registry、`OWNERS.json` |
| milestones | `docs/plan.milestones.rev<n>.json`（本次操作员批准） | `docs/plan.milestones.json` |

事件是唯一提交点。PRD/drawing `.rev.json` 升格为不可变注册快照，不再可在重放时覆盖。崩溃后只从快照+可见事件重建投影，禁止从当前工作稿猜历史字节。

### 2.3 milestones 幂等与恢复

- 先从候选块计算 `plan_digest = sha256(canonical(plan_document(block)))`。
- 在可见事件中解析最新 `milestones.confirmed`：最新 digest 相同则重放；最新 revision 存在但 digest 不同则取下一版；物理后缀冲突交中央策略。
- 中央键为 `(PLAN, revision, plan_digest)`；revision 取最新可见 `object.rev + 1`，不得盲取物理全链 max+1。
- 完整 plan 事件前原子写入 `docs/plan.milestones.rev<n>.json`；事件可见后原子发布当前 plan。
- 重启按事件 `object.rev` 读快照，核 digest/pin/计数后补投影；快照丢失或哈希不符 fail-closed。

### 2.4 ARCH registry

注册成功或可见重放后，在锁外复用 `arch_snapshot` 的 registry 构建逻辑刷新 `arch/REGISTRY.json`。隐藏/延期不发布；快照缺失/篡改 fail-closed，不用工作稿补。

### 2.5 孤儿快照

固定版本路径实行“同字节复用、异字节拒绝”，即使尚无事件也不覆盖、不自动删除。临时文件必须唯一。事件失败留下的孤儿只报告；后续只能显式运维处理。禁止 B 候选覆盖 A 已提交快照。

### 2.6 隐藏/延期/冲突 API

| 中央结果 | Python 公共入口 | CLI | 投影 |
|---|---|---|---|
| `appended_visible` | 成功，`already=False` | 0 | 锁外发布 |
| `replayed_visible` | 成功，`already=True` | 0 | 锁外修复/补写 |
| `appended_hidden` | `LedgerBusy`，detail 带 event seq/hash | 4 | 不发布 |
| `deferred_hidden` | `LedgerBusy` | 4 | 不发布 |
| `conflict` | 既有领域冲突码；CAS/后缀冲突 `E_HEAD_MISMATCH` | 2 | 零副作用 |
| `rejected` | 既有业务 findings | 2 | 零副作用 |

隐藏事件不得返回 `ok=True/already=False`，drawing 不得用空 findings 冒充成功。`arch_register.register_file` 不得吞掉 `LedgerBusy`。

### 2.7 两阶段准备与锁内复核

- **Phase A 锁外**：读候选正文、算 hash、写不可变快照、读 receipt/report/exec/shard/上游快照、跑文件型校验/全树扫描/子进程/ratchet 测量；用一次 lock-free 验链作非权威预备视图并记录 `expected_head`。
- **Phase B 锁内**：只验一次物理链、读一次钟、派生一次可见前缀、核 CAS；只用 prepared bytes 与 `WriteView.visible` 重算版本唯一、pin、policy、授权、hold、后缀冲突。不得重开候选工作稿、评审目录、注册表或做全树扫描/子进程/投影应用。
- **必要提交复核**：允许对事件前不可变快照做有界 `stat + SHA-256`，不得重新打开工作稿。
- **Phase C 锁外**：仅 `post_visible=True` 时发布投影；使用稳定 sidecar 锁、唯一临时文件、fsync、`os.replace`，按当前可见事件全集+不可变快照确定性重建。禁止反向持锁（投影锁→账本锁）。

### 2.8 semantic_match

共同先比 `type`、完整 `object`、完整 `actor`、`cause_seq`；drawing actor 的 `reviewed_source_sha256/signed_archive_sha256/apply_source_sha256` 必须参与。

| 事件 | key | semantic 必比 payload | 排除 |
|---|---|---|---|
| `prd.registered` | `(prd_id, revision, prd_hash)` | `digest,title,req_count,ac_count,validator,schema` | `confirmed_by,confirmed_at,authorization` |
| `arch.registered` | `(arch_id, revision, arch_hash)` | `prd,component_count,module_count,snapshot,rollback_of,schema` | `confirmation` |
| `milestones.confirmed` | `(PLAN, revision, plan_digest)` | 完整 payload | 无 |
| `drawing.validated` | `(drawing_id, revision, drawing_hash)` | 完整 payload | 无 |
| `prd.resigned` | `(prd_id, revision, digest)` | 完整 payload | 无 |
| grant/waiver | `(type, payload.object)` | 完整 payload | 无 |

PRD/ARCH 重放只重建首注册快照，不得用后到 confirmation 覆盖首注册事实。

### 2.9 PRD 重签

在 `prd.py` 内走专用重签路径，不改封顶的 `prd_registration.py`：Phase A 保留原文并算 digest/prd_hash/superseded；Phase B 用 `view.stamp_at` 构造 `prd.resigned`，`confirmed_at` 与事件有效时间同源；仅可见或重放后，用事件 payload 的签名事实与 Phase A 原文原子替换目标。隐藏事件不写正文；机器块漂移导致 prd_hash 不符即拒绝。

## 3. 预期写集

### 3.1 生产 22 文件

核心 10：`ledger_write_tx.py`、`ledger_store.py`、`ledger_core.py`、`registration_transaction.py`、`prd.py`、`arch_register.py`、`arch_snapshot.py`、`milestones.py`、`drawing.py`、`drawing_rituals.py`。

视图/投影传递链 12：`prd_registry.py`、`drawing_registry.py`、`drawing_archive.py`、`ownership.py`、`plan_inputs.py`、`review_record_gate.py`、`review_checks.py`、`review_store.py`、`doc_snapshot.py`、`arch_evidence.py`、`arch_ratchet.py`、`drawing_relations.py`。

不新增生产模块。若确需新增模块，停止并请求正式映射或扩大精确 override。不得改 `ledger_time_view.py`、`review_inputs.py`、`review_model.py`、`prd_registration.py`；如实现证明必须修改，先停止披露理由。

### 3.2 测试

预期：新增 `tests/test_registration_write_tx.py`；更新 `tests/test_ledger_write_tx.py`、`tests/test_ledger_time_view.py`、`tests/test_registration_transaction.py`、`tests/test_arch_ratchet_anchor.py`、`tests/test_document_registration_cutover.py`、`tests/test_drawing_archive.py`、`tests/test_milestones_confirm.py`。

其他直接受影响既有测试可在禁写集内更新，但须披露理由与 actual write set；不得删除/弱化既有断言。`test_drawing_archive` 的“缺 archive 不补”改为“可见重放补 archive 且字节等于事件绑定快照”，不得放宽为任意正文。

### 3.3 新快照路径

仅批准 `docs/plan.milestones.rev<n>.json`。不得借本批准新增其它持久路径、事件类型或保护目录写入。

## 4. 必须证明

1. 五类中央入口（PRD register/resign、ARCH、milestones、drawing）覆盖可见首写、可见重放、隐藏同写、隐藏异义、相关后缀冲突、CAS 竞争。
2. 四类注册同截止重入：同键同义只追加一次；隐藏同写零追加、零投影。
3. 同 revision 异内容/双候选竞争：恰好一个成功；失败方零事件、零可见投影；已提交快照不覆盖。
4. PRD/ARCH/milestones/drawing 逐断点崩溃恢复：事件后投影缺失可补且事件 +0；快照丢失/篡改 fail-closed。
5. P-04 隐藏注册、grant/waiver、doc policy、adjudication 不得满足注册前件。
6. N-01 隐藏 grant 不得批准 ratchet/provisional；N-04 重签并发/隐藏/崩溃；N-05 同 code 不同 finding hash 精确豁免。
7. 生效前旧夹具/显式 at 兼容；生效后显式 at 零追加拒绝；已迁移事件公共 `append/append_planned` 拒写。
8. AST 登记集=写边集=真实触发集；生产无裸写注册事件、无越权 `_commit_raw`。
9. 锁内无普通文件 IO/全树扫描/子进程/投影应用；封顶文件不超限；ARCH 未映射与 seq 2157/2161 例外分别可见。
10. `arch_ratchet check`、`rules check`、`git diff --check`、账本全量校验、行数/LF/单函数/零新增分号/零漂移审计实跑。

## 5. 证据与止损

- 先保存真实红测，再实现，再保存同断言绿测；不得用导入/夹具错误冒充红测。
- 原始 stdout/stderr 落当前运行目录；收据记录命令、退出码、SHA-256 与 reused_from。
- 不跑全量 discover、不请求 HostReview、不写 canonical report/review request/review result、不写 Git、不推进 Batch 3/T02。
- 若需新增生产模块/事件类型/未批准持久路径、突破封顶行数、改 ARCH/图纸/通道配置、绕过行为门或出现 override 外门码，立即停止并返回 `propose_pending`。
- 本批第一次实施；若同一问题两次修复不收敛，按操作员高密度监督规则升级。
