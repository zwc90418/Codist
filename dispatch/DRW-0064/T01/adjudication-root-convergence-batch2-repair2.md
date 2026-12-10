# DRW-0064/T01 Batch 2 第二次修复裁决

> 时间：2026-12-10T10:19:20+08:00  
> 状态：Batch 2 Repair 1 未通过独立复审；允许第二次修复。不是 T01 受理，不是正式 HostReview。  
> 授权：`operator@2026-12-10T02:34:56+08:00:t01-root-convergence-implementation-and-supervision#DRW-0064/T01`  
> 写集自主权：`operator@2026-12-10T07:34:03+08:00:t01-file-and-writeset-autonomy#DRW-0064/T01`

## 结论

Attempt 28 的定向、回归、门禁、哈希与保护对象复核均通过，但 `gpt-6.2-sol/xhigh` 独立复审判 `fail`：P0=1、P1=9、P2=2。督导逐条核对代码与真实账本后接受全部 12 项修复要求，合并为 R-13–R-24。

这是 Batch 2 第二次修复，不计“两次修复仍不收敛”。若本轮结束后仍有同类 P0/P1，停止原样补丁，转只读独立调查；不得盲开第三轮。

本裁决不接受 T01、不请求正式 HostReview、不写 Git、不更新 PR #6、不启动 T02。

## 已确认问题与必修要求

### R-13（P0，F-01）收据证明必须来自门禁实际核验的同一份报告，并重绑豁免有效期

- 现状：`review_record_gate.gate` 读取报告 A 并完成门禁，`_receipt_proof` 又读一次报告；两次之间换成未受信 exec 或 fail 结论的报告 B 后，Phase B 仍可批准。共享评审表中当时有效的 P1 豁免到期后，旧 Phase A 放行也会被沿用。
- 必修：
  1. Phase A 门禁只读取一次报告字节；门禁返回/输出实际核验过的报告 raw SHA-256、`doc_receipt.sha256/bytes_len`、`exec_sha256/bytes_len`、可信 exec 与作者策略事实。`PreparedReceipt` 绑定这份证明，禁止二次读报告。
  2. Phase B 仅用当前 `WriteView.visible` 与 `tx.moment` 重算策略/作者/可信 exec/收据证明指纹；任一漂移返回 `E_REVIEW_RECORD_STALE`、`_approved=None`、零事件、零投影。
  3. 对 Phase A 实际用于清除 P0/P1 的 waived 条目绑定其规范条目与 `expires_at`；Phase B 重算 `waiver_active(now=tx.moment)`。到期或形状漂移即 stale。不得在锁内重读评审目录、P2 表或 exec 文件。
- 兼容：相同证明、相同策略、豁免仍有效的普通重放必须成功。

### R-14（P1，F-02）amend 注册快照在锁内只能做一次有界核验

- 现状：首次 `amend --apply` 在 Phase A 预写 JSON/Markdown 后，Phase B `_preflight` 仍 `read_bytes()` 整读两份快照，随后 `_amend_commit` 再校一次哈希。
- 必修：Phase B 对预写注册快照只执行一次 `verify_bounded_sha256`，期望摘要来自 Phase A 已准备的字节；移除锁内整读比较。候选正本重验及其它 amend 生命周期仍按原裁决留 Batch 3，不得借本题扩张。

### R-15（P1，F-03）已发布前缀不得因时钟回拨而缩短

- 现状：Phase C 在投影锁内重读物理账本，但截止点只取调用方前缀、调用方时点与当前钟；旧 rev42 调用可在 rev43 发布后回拨时钟并覆盖为 rev42。
- 必修：在投影锁内从现有权威投影/注册表恢复“已发布事件下界”，再用同一单调可见语义计算截止点；截止点不得早于该下界。未来后缀在生效前仍须隐藏。四类发布器（plan、PRD、ARCH、drawing）都必须覆盖回拨反例，旧调用不得回退已发布投影。

### R-16（P1，F-04）重复 drawing 事件的归档绑定冲突必须在去重前拒绝

- 现状：`rebuild_entries` 只比较 payload 三个哈希，发布器随后跳过重复 `(drawing_id, revision)`；同版第二条事件仅改 actor 归档摘要仍可重建成功。
- 必修：去重前比较同键全部事件的归档绑定（含 legacy 无绑定与新增绑定）；缺失/冲突/多绑定均 fail-closed，任何投影都不得写入。单条新事件的缺失/篡改语义保持 R-05 不变。

### R-17（P1，F-05）已完成 amend 在授权到期后仍须零追加恢复丢失投影

- 现状：删除 registry 或事件绑定归档后，`replay` 变假，过期 repair grant 触发 `E_CAPABILITY`，发布器未被调用。
- 必修：从可见首注册事件、激活事实、事件绑定请求字节、正本匹配与当时有效授权认定已完成重放；重放不得要求授权当前仍有效，也不得要求待恢复投影已经存在。随后走幂等 publish，零新增事件恢复 registry、OWNERS 与事件绑定归档。新注册仍须当前授权；JSON 注册快照缺失/篡改仍 fail-closed。

### R-18（P1，S-05）PRD registry 只从目标严格快照与可见首注册事件派生

- 事实：seq 214 的 rev29 `confirmed_at` 与既有快照不同；快照内容哈希、需求摘要和规范字节均正确。当前 rebuild 校验所有非 target 快照，导致以 rev54 为目标的合法注册也在 rev29 失败。
- 必修：本次 target 的注册/可见重放继续严格校验首签事实、规范字节和确认投影；registry 行直接从可见首注册事件派生，不读取非 target 历史快照作为注册输入。实际消费某一历史快照的入口仍须严格校验该快照。
- 保留：rev29 直接重放仍须拒绝；历史账本与快照原字节不得改写，漂移作为独立可审计事实保留。

### R-19（P1，S-06）空属主集合必须发布确定性空投影

- 现状：`rebuild_owners([], root)` 或只有零属主声明的可见图纸会返回 `None`，陈旧 `OWNERS.json` 继续被范围检查消费。
- 必修：空集合也执行同一原子发布路径，写规范 `{"schema":"codist/owners@1","entries":[]}`；重复发布同字节，不读取旧表作为输入。

### R-20（P1，F-06）PRD 快照必须复用确认投影一致性检查

- 现状：向真实 rev54 快照插入 `confirmation.projection` 并将其中 REQ/AC 置空，严格快照校验仍返回真；常规 PRD 门会以 `E_CONFIRMATION_STALE` 拒绝。
- 必修：目标快照校验复用现有确认形状与 `confirmation.projection` 摘要一致性规则，同时继续核对首注册事件。投影漂移返回明确 stale finding，零事件、零投影。

### R-21（P1，F-07）所有带快照的 ARCH 版本都须拒绝正文漂移

- 现状：rev23 起才比较事件绑定快照；真实 seq 288 的 rev22 快照只改围栏外正文仍可通过 ratchet 快照比较分支。
- 必修：对所有带事件绑定快照的 revision 执行正文与确认字段比较；仅允许 confirmation 差异，正文或 ratchet marker 漂移拒 `E_ARCH_REVISION_REWRITTEN`。无快照历史事件保持显式 legacy 兼容。

### R-22（P1，F-08）RUN-DEBT 全链共享同一份 Phase A 数据

- 现状：`drawing.check_file` 先读一次债务表，任务检查内部又读一次；两次读取之间新增“次日到期”条目时，Phase A 放行而 Phase B 仍用空缓存。
- 必修：Phase A 只读取一次 RUN-DEBT，并把同一 `RunDebt` 实例传入任务校验、豁免哈希计算与 Phase B 日期重算。跨日新阻塞必须零事件、零投影；精确豁免仍按 N-05 放行。

### R-23（P2，F-09）补齐真实提交边与拒绝路径证据

- 在真实 `_commit_raw` 守卫内补齐：drawing 同义隐藏延期、冲突具体错误码、投影零变、`amend --apply` 首写与可见重放。不得只断言 `ok=False` 或提交计数。

### R-24（P2，F-10）补档事件来源必须回到已验证账本

- 现状：`backfill_confirmed_snapshot(visible_events=...)` 直接采用调用方列表；伪造 seq/版本可请求写 rev99999。
- 必修：始终从已验证当前可见账本选择目标事件；若保留 `visible_events` 参数，必须核目标 seq/hash 与账本一致。实际 rev43 补档字节不得改变。

## 生产写集

允许修改以下既有文件：

- 收据/门禁：`registration_transaction.py`、`review_record_gate.py`、`review_checks.py`。
- drawing/投影：`drawing.py`、`drawing_rituals.py`、`drawing_archive.py`、`drawing_checks.py`、`drawing_task.py`、`ownership.py`、`plan_inputs.py`。
- PRD/ARCH：`prd_registry.py`、`arch_ratchet.py`、`arch_register.py`。

允许更新直接受影响测试：`tests/test_registration_write_tx.py`、`tests/test_ledger_write_tx.py`、`tests/test_review_record_gate.py`、`tests/test_prd_register_review_gate.py`、`tests/test_prd_register.py`、`tests/test_arch_ratchet_anchor.py`、`tests/test_arch_snapshot.py`、`tests/test_drawing_archive.py`、`tests/test_m10_rituals.py`、`tests/test_registration_idempotent.py`。

禁止：新增事件类型、改 PRD/ARCH/图纸/通道配置、删改既有断言、加 skip/expectedFailure、把 `arch check` 红写绿、伪造 C-01、写 Git、请求 HostReview、推进 T02。若确需新助手模块，先返回精确拆分理由与 ARCH 归属，由督导按写集自主权裁决。

## 必须证据

1. R-13–R-24 每项先红后绿或真实反例探针；红测必须在改生产代码前保存。
2. Batch 2 全量、Batch 1 五套件、受影响套件、C-02–C-08 全量复跑。
3. 5 个既有督导探针继续退出 0；新增回拨、重复绑定、到期重放、空 OWNERS、rev22 漂移、双读债务、伪造补档事件反例。
4. 真实账本隔离审计：rev54 target rebuild 成功；rev29 直接重放仍拒绝；rev29 快照与账本哈希不变。
5. 所有触碰封顶文件不超限；`drawing_checks.py` 与 `drawing_task.py` 当前已到行限，必须净增 0 行。LF、单函数、零新增分号、实际写集与 1,109 保护对象审计。
6. `arch check` 正本/rev75 继续仅报告 seq 2157/2161 例外；棘轮、规则、`git diff --check`、账本全量校验通过。
7. 不跑全量 `unittest discover`，不启动 nested review；完成后回 idle / `propose_pending`，交督导复核与独立复审。
