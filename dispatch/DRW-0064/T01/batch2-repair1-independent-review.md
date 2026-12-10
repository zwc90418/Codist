VERDICT: fail  
P0=1 · P1=9 · P2=2 · P3=0

DRW-0064/T01 rev3，Batch 2 Repair 1，attempt 28，run `887c72dde523488e9e39cbe4ce62fc02`。独立核对了当前工作树、已验证账本和收据第十九节，20 个文件哈希与 23 个证据哈希全部匹配。前置 `codist.next` 已完成。下列复现来自只读检查和内存探针，测试套件结果引用督导复核。 [收据第十九节](/F:/codist/dispatch/DRW-0064/T01/receipt.md:589)

## Findings

- **P0 · F-01 · R-01 — Phase B 可以批准未经本次门禁核验的收据指纹。** 让注册门核验通过报告 A，在 `_receipt_proof` 第二次读文件前将报告换成 B。内存探针用结论为 `fail`、exec 未受信的 B，Phase B 仍返回 `[]` 并设置 `_approved`。它重算的是基于 B 的策略，`pfp` 只检查非空。另一个触发条件是共享评审表的 P1 豁免在 A、B 之间到期，账本 HEAD 和当前策略指纹都可保持相同，旧放行仍被沿用。应由门禁一次返回实际核验过的报告、收据和 exec 证明，并在 Phase B 用锁内视图和时点重算绑定及有效期。任一变化应返回 `E_REVIEW_RECORD_STALE`，零事件、零投影。 [registration_transaction.py:184](/F:/codist/src/codist/registration_transaction.py:184) · [registration_transaction.py:284](/F:/codist/src/codist/registration_transaction.py:284) · [review_checks.py:1083](/F:/codist/src/codist/review_checks.py:1083)

- **P1 · F-02 · R-02 — 首次 `amend --apply` 在账本锁内整读刚预写的注册快照。** 对有效的新修订执行正常 apply，Phase A 预写 JSON 和 Markdown 后，锁内 `_preflight` 的两个存在性检查命中，分别调用 `archive.read_bytes()` 和 `artifact.read_bytes()`，随后 `_amend_commit` 再校一次哈希。裁决保留的候选重验仍可按原边界运行。注册快照应复用 Phase A 的摘要，在锁内执行一次有界核验。 [drawing_rituals.py:276](/F:/codist/src/codist/drawing_rituals.py:276) · [drawing_rituals.py:330](/F:/codist/src/codist/drawing_rituals.py:330) · [drawing.py:856](/F:/codist/src/codist/drawing.py:856)

- **P1 · F-03 · R-03 — 时钟回拨仍能让旧调用覆盖新计划。** 让旧 rev42 调用停在 Phase C 前，rev43 成为可见并发布，再把时钟拨回 rev43 之前，恢复旧调用。内存探针观察到发布顺序为 `43 → 42`。四类发布器共用的截止点只取调用方前缀、调用方时点和当前钟，缺少已发布前缀的下界。应在投影锁内采用同一单调可见语义，保证已验证且已发布的前缀不会缩短，同时保留生效前未来后缀的隐藏规则。 [drawing_archive.py:273](/F:/codist/src/codist/drawing_archive.py:273) · [plan_inputs.py:247](/F:/codist/src/codist/plan_inputs.py:247)

- **P1 · F-04 · R-04/R-05 — 重复事件的归档绑定冲突被跳过。** 在内存中给真实的 `DRW-0065 rev1` 加入第二条同版可见事件，保留 payload 三个哈希，仅改变 actor 的归档摘要。重建成功。`rebuild_entries` 只比较 payload 的图纸、JSON 和 PRD 哈希，发布器随后跳过重复键。应在去重前核对全部归档绑定，冲突时拒绝任何投影写入。 [drawing_registry.py:241](/F:/codist/src/codist/drawing_registry.py:241) · [drawing_archive.py:338](/F:/codist/src/codist/drawing_archive.py:338)

- **P1 · F-05 · R-04 — 完成过的 amend 在授权到期后无法补回丢失投影。** 已登记修订、两条激活事件和正本均匹配时，删除 registry 或事件绑定归档，再用原请求重放。缺文件会让 `replay` 变为假，过期的 repair grant 随即触发 `E_CAPABILITY`，发布器未被调用。应从可见注册事件、激活事实、当时有效的授权和请求字节认定重放，令其零追加地恢复投影。新注册仍须核对当前授权。 [drawing_rituals.py:289](/F:/codist/src/codist/drawing_rituals.py:289) · [drawing_rituals.py:305](/F:/codist/src/codist/drawing_rituals.py:305)

- **P1 · S-05 · R-06 — rev29 的旧签名漂移阻断无关 PRD 注册。** 已用真实账本和快照复现。seq 214 的 `confirmed_at` 是 `2026-11-09T19:37:47+08:00`，rev29 快照是 `2026-11-09T20:24:09+08:00`。该快照通过内容哈希、需求摘要和规范字节检查，加入首签比对才失败。以 rev54 为目标调用 Phase C，仍在 rev29 抛 `E_HEAD_MISMATCH`。新注册可先提交事件，再卡在发布和重试。**这是 R-06 引入的回归。** 最小修法是保留本次目标的严格首签与字节校验，registry 行直接从最新可见首注册事件派生。实际消费历史快照的入口继续校验其所用快照。rev29 漂移应保留为独立可审计的问题，直接重放 rev29 仍须拒绝，原账本与快照原样保全。 [prd_registry.py:187](/F:/codist/src/codist/prd_registry.py:187) · [prd_registry.py:232](/F:/codist/src/codist/prd_registry.py:232) · [prd.py:487](/F:/codist/src/codist/prd.py:487)

- **P1 · S-06 · R-04 — 空属主投影保留陈旧的属主事实。** 用 `[]` 或只有零属主声明的已核图纸重建，`rebuild_owners` 返回 `None`，陈旧文件仍被范围检查消费。真实账本中有 218 个图纸版本自身没有属主声明，因此只含这类图纸的可见前缀是有效输入。最小修法是让空集合也调用 `_commit_owners`，原子发布规范的 `{"schema":"codist/owners@1","entries":[]}`，重复发布保持同字节。 [ownership.py:1152](/F:/codist/src/codist/ownership.py:1152) · [ownership.py:1177](/F:/codist/src/codist/ownership.py:1177) · [scope_drift.py:248](/F:/codist/src/codist/scope_drift.py:248)

- **P1 · F-06 · R-06 — PRD 仍接受被改写的确认投影。** 在内存中给真实 rev54 快照插入 `confirmation.projection`，令其中 REQ 和 AC 都为空，同时保留首签字段及摘要，再规范序列化。严格快照校验返回 `True`。当前字节比较以读入的 `machine` 自己重编码，常规 PRD 门则会以 `E_CONFIRMATION_STALE` 拒绝该投影。目标快照应复用确认形状和投影摘要检查，同时继续核对首注册事件。 [prd_registry.py:183](/F:/codist/src/codist/prd_registry.py:183) · [prd_checks.py:624](/F:/codist/src/codist/prd_checks.py:624)

- **P1 · F-07 · R-08 — rev23 前已有快照的 ARCH 缺少正文漂移拒绝。** 用真实 seq 288 的 rev22 快照，在内存中只改围栏外正文，`arch_hash` 保持相同。隔离独立的源码行数门后，rev22 的 ratchet 核验无 finding，同一变更在 rev23 返回 `E_ARCH_REVISION_REWRITTEN`。当前仓直接拿 rev22 重放还会碰到独立的上游门，因此这里确认的是快照比较分支。应对所有带事件绑定快照的版本执行正文和确认字段比较，保留无快照历史事件的兼容语义。 [arch_ratchet.py:204](/F:/codist/src/codist/arch_ratchet.py:204) · [arch_ratchet.py:339](/F:/codist/src/codist/arch_ratchet.py:339) · [arch_register.py:378](/F:/codist/src/codist/arch_register.py:378)

- **P1 · F-08 · R-10 — 跨日判断可能使用与 Phase A 门禁不同的债务表。** 第一次读取为空，任务检查的第二次读取看到当天尚未到期、次日会阻塞的条目。Phase A 放行，跨日进入 Phase B 时仍用第一次缓存的空表，遗漏该阻塞。应让 Phase A 校验、豁免哈希计算和 Phase B 日期重算共享同一份准备数据。 [drawing.py:389](/F:/codist/src/codist/drawing.py:389) · [drawing_task.py:117](/F:/codist/src/codist/drawing_task.py:117) · [drawing_rituals.py:148](/F:/codist/src/codist/drawing_rituals.py:148)

- **P2 · F-09 · R-11 — 真实提交边探针仍缺 amend 与隐藏延期分支。** 新探针确实观察 `_commit_raw`。但在该守卫内，drawing 隐藏场景只发一次请求，未覆盖同义延期。冲突分支只断言 `ok=False` 和提交计数，未核具体错误码及投影零变。`amend --apply` 也没有在同一组守卫下覆盖真实提交边。应补齐裁决指定的分支和断言。 [test_registration_write_tx.py:1843](/F:/codist/tests/test_registration_write_tx.py:1843) · [test_registration_write_tx.py:1871](/F:/codist/tests/test_registration_write_tx.py:1871) · [test_registration_write_tx.py:1936](/F:/codist/tests/test_registration_write_tx.py:1936)

- **P2 · F-10 · R-12 — 补档函数能接受未经账本核验的调用方事件。** 提供 `visible_events` 时，函数直接采用传入列表。内存探针用真实当前投影及其 digest、pin、计数，传入账本不存在的 seq `1000000` 和 rev `99999`，观察到函数请求写入 rev99999 快照，写入已拦截。应从已验证的当前可见账本选择目标事件，或将传入的 seq/hash 与账本核对。实际 rev43 补档本身正确，字节与现行投影一致，SHA-256 为 `3f96ff337b4f4c3f7643e2760cc73c32099d4faf0bfb42daca74b4ab8e7e13e6`，seq 2023 的 digest、pin 和计数全部匹配。 [plan_inputs.py:278](/F:/codist/src/codist/plan_inputs.py:278) · [补档证据](/F:/codist/run/workers/887c72dde523488e9e39cbe4ce62fc02/b2r1-backfill-rev43.out)

## 逐项关闭判断

| 裁决 | 判断 | 证据 |
|---|---|---|
| R-01 | 未关闭 | 生效点和作者漂移已有复核，收据来源和豁免有效期仍有缺口。F-01 |
| R-02 | 未关闭 | 督导 ARCH 代签的准备已移出锁。PRD、milestones 的可见重放在锁内仅做摘要核验。amend 注册快照仍被整读。F-02 |
| R-03 | 未关闭 | 四类 Phase C 均在投影锁内重读，回拨时仍可能缩短已发布前缀。F-03 |
| R-04 | 未关闭 | JSON 快照缺失、哈希漂移和 registry orphan 已拦截。双归档绑定、已完成 amend 恢复和空 OWNERS 仍有缺口。F-04、F-05、S-06 |
| R-05 | 未完全关闭 | 普通首注册已写入 `archive_sha256`，单记录缺失或篡改会拒绝，补写须匹配绑定字节。同版重复绑定仍有 F-04。 |
| R-06 | 未关闭 | `by`、`at`、`authorization` 和规范字节已有检查。确认投影篡改及 rev29 回归仍在。F-06、S-05 |
| R-07 | **关闭** | 普通注册和 amend 把当前 actor、payload、`cause_seq` 交给中央匹配，成功后才恢复投影。历史兼容限于缺少归档摘要的记录。 [drawing_rituals.py:197](/F:/codist/src/codist/drawing_rituals.py:197) · [registration_transaction.py:194](/F:/codist/src/codist/registration_transaction.py:194) |
| R-08 | 未关闭 | rev23 的确认时间重放和正文拒绝路径成立。带快照的早期版本仍有 F-07。 |
| R-09 | **关闭** | 隐藏同意图重试排除写者赋值的 `confirmed_at`，可见重放复用原事件签名时间。两个正文签署入口共享稳定 sidecar 下的字节 CAS 和原子替换。 [prd.py:545](/F:/codist/src/codist/prd.py:545) · [prd_registry.py:139](/F:/codist/src/codist/prd_registry.py:139) |
| R-10 | 未完全关闭 | 稳定债务表下已按 `tx.moment.date()` 重算，并比较精确 finding hash。两次准备读可分歧。F-08 |
| R-11 | 未关闭 | AST 和真实 `_commit_raw` 已接通，要求的运行分支仍有证据缺口。F-09 |
| R-12 | 未完全关闭 | rev43 制品核验通过，补档入口的事件来源仍可绕开核验。F-10 |

**本轮新引入**的是 F-01 的二次取证指纹、F-02 由预写触发的锁内整读、S-05、S-06 的新重建分支、F-08 的双重债务输入和 F-10 的补档入口。**旧问题仍可复现或仍未覆盖**的是 F-01 的锁内时效复核、F-03、F-04、F-05、F-06、F-07 和 F-09。