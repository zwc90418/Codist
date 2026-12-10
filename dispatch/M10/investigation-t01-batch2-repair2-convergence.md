RECOMMEND: B

**建议判 Batch 2 Repair 2 失败，T01 留在 Batch 2。** 督导已有输出证实 S-07。静态检查还发现，给 Phase C 加本次调用的序号上限可以封住 S-07，但仅靠现有投影无法在 plan 内容重复或 registry 部分丢失时可靠恢复已发布终点。建议拆成两个串行修复包，分别处理发布与恢复协议、其余已证实的注册门缺口。本班只读，S-07 的运行结果引用督导落盘，其余反例均为静态推导。 [督导探针输出](/F:/codist/run/t01-supervisor-verify-batch2-repair2-20261210/probe-unpublished-suffix-leak.out:1) · [收据第二十节](/F:/codist/dispatch/DRW-0064/T01/receipt.md:670) · [attempt 29 状态](/F:/codist/run/workers/29ed0fda1ad24cf4966a87d86184a9e8/blocked.md:5)

## 已证实事实与根因

1. **Phase C 把保留旧发布结果的证据，变成了扩大本次可见范围的时间授权。** `refresh_visible_events` 合并本次前缀与已发布事件的最大 seq，用它截取 `floor_prefix`，将该前缀的最大有效时间抬成全局 cutoff，最后对**整个**物理账本执行 `visible_prefix`。历史倒序按前缀最大 `at` 折叠，等于 cutoff 的事件也可见。所以 S-07 中 seq 3 虽然在 M2 发布后才追加，却与 seq 2 同为有效时间 10:05，旧调用最终发布了 M3。四类发布器共用这条路径。 [共享逻辑](/F:/codist/src/codist/drawing_archive.py:239) · [时间折叠](/F:/codist/src/codist/ledger_time_view.py:69) · [含等号的可见边界](/F:/codist/src/codist/ledger_time_view.py:96) · [探针时序](/F:/codist/run/t01-supervisor-verify-batch2-repair2-20261210/probe_unpublished_suffix_leak.py:39) · [plan](/F:/codist/src/codist/plan_inputs.py:261) · [PRD](/F:/codist/src/codist/prd_registry.py:242) · [ARCH](/F:/codist/src/codist/arch_snapshot.py:318) · [drawing](/F:/codist/src/codist/drawing_archive.py:339)
2. **现有 R-15 测试只覆盖严格晚于 cutoff 的后缀。** 四组夹具都在第一次发布前追加 rev3，赋 `at=10:10`，所以回拨后即使把 cutoff 抬到 10:05，rev3 仍被挡住。S-07 的关键组合是先发布 rev2，再追加有效时间恰为 10:05 的 rev3。这个序号边界也适用于同一有效时间盖章的正常写入。 [test_r15](/F:/codist/tests/test_registration_write_tx.py:2309) · [写入盖章](/F:/codist/src/codist/ledger_store.py:198)
3. **现有投影只能提供部分发布证据。** plan 仅凭内容摘要匹配物理账本，取第一条。静态反例是 rev1=A、rev2=B、rev3=A，已发布 rev3 后，旧 rev2 调用在回拨时把当前 A 识别为 seq 1，仍可覆盖为 B。确认入口只与最新版比较摘要，因此 A→B→A 可以成立。PRD/drawing 可退回到不含时间的键匹配，ARCH 可退回到不含 seq 的键匹配，三者都无法从被删掉的末行恢复终点。 [PLAN 版号选择](/F:/codist/src/codist/milestones.py:784) · [plan 摘要反查](/F:/codist/src/codist/plan_inputs.py:237) · [PRD 匹配](/F:/codist/src/codist/prd_registry.py:210) · [drawing 匹配](/F:/codist/src/codist/drawing_archive.py:302) · [ARCH 匹配](/F:/codist/src/codist/arch_snapshot.py:287)
4. **还有两处发布边需要一起验收。** ARCH 从所选前缀生成 `archs`，却扫描目录把该前缀之外的预写快照名列进 `orphans`。即使 cap 正确，隐藏 rev 仍可出现在 registry 诊断字段。另有 ARCH 与 drawing 的显式 rebuild 入口直接用全量验链结果生成 registry。ARCH 在 sidecar 锁前计算发布字节，drawing 的 rebuild 写入走账本锁与独立文件替换。这两条写边可以绕过 Phase C 的序号上限与发布顺序。 [ARCH 孤儿列表](/F:/codist/src/codist/arch_snapshot.py:238) · [ARCH rebuild 入口](/F:/codist/src/codist/arch_register.py:472) · [ARCH 替换次序](/F:/codist/src/codist/arch_snapshot.py:263) · [drawing rebuild](/F:/codist/src/codist/drawing.py:1345) · [drawing 替换路径](/F:/codist/src/codist/drawing_registry.py:127) · [全量验链读取](/F:/codist/src/codist/ratchet_inputs.py:151)

## 最小正确语义与方案 A/B

在同一投影锁内，令 `L` 为重读并验链的物理序列，`W` 为本次成功首写或可见重放所交出的可见前缀终点，`P` 为该投影可证实的既有发布终点，`C` 为本次原有时间截止点。用 `(seq, hash)` 将 `W` 与 `P` 分别核回同一条链，然后计算：

```text
Q = min(W.seq, last_seq(visible_prefix(L, C)))
N = max(P.seq, Q)
发布 L 中截至 N 的连续前缀
```

`P` 只允许保留已经发布的部分，`W` 与 `C` 共同约束本次新增的部分。`P` 的有效时间可从验链结果重算，供一致性检查。把它加入 `C` 会重新打开授权边界。S-07 中 `W=1`、`P=2`、`Q=1`，所以发布到 seq 2。在真实事务中，`W` 应来自 `tx.view.visible` 的终点，旧调用的目标版本只是本次请求的校验项。`APPENDED_HIDDEN` 和 `DEFERRED_HIDDEN` 继续结束在发布之前，待事件可见后由新调用重放。 [可见头 seq/hash](/F:/codist/src/codist/ledger_time_view.py:333) · [提交后更新视图](/F:/codist/src/codist/ledger_write_tx.py:297) · [隐藏结果处理](/F:/codist/src/codist/registration_transaction.py:229)

- **A｜加序号上限，从现有投影恢复 `P`。** 改共用选择器与四类发布器，并统一显式 rebuild 的发布边界。成本低，可覆盖 S-07 和证据完整时的并发。碰到 A→B→A、末行丢失或投影损坏，`P` 可能无法唯一恢复。此时允许从足以覆盖旧终点的新可见视图恢复，或使用有来源的独立证据。陈旧视图应保留可疑文件并返回可重试的恢复错误。单靠 A 无法兑现回拨中自动修复丢失投影的完整保证。
- **B｜加序号上限，并持久化可恢复的发布终点。** 在同一把投影锁下，先验证输入和待发布结果，再持久化待发布记录，绑定投影种类、旧终点、新终点 `(seq, hash)` 与目标字节摘要。随后原子替换各文件并确认完成。崩溃后用该记录和事件绑定的快照补齐缺失文件。drawing 的归档、REGISTRY、OWNERS 应能在每个替换断点后重试。影响 `drawing_archive.py`、`plan_inputs.py`、`prd_registry.py`、`arch_snapshot.py`，以及 `arch_register.py`、`drawing.py` 的显式重建写边。主要成本是持久化格式、旧投影迁移和断点测试。所有写边须使用同一跨进程锁域，当前锁文件位置还取决于进程的临时目录。 [现有投影锁](/F:/codist/src/codist/drawing_archive.py:48) · [drawing 多文件替换](/F:/codist/src/codist/drawing_archive.py:379)

**推荐 B。** 账本能证明事件已提交，投影终点记录能证明哪一段已获准物化。投影文件一旦丢失，两种事实无法仅凭物理账本互推。旧仓首次迁移应从可证实终点引导，或用覆盖既有发布终点的全新可见视图重建。若投影和独立记录同时丢失且时钟回拨，应该保留恢复错误，等待可信备份或充分的新视图。业务账本、事件类型和历史快照字节均无需改动。 [Batch 2 崩溃恢复要求](/F:/codist/dispatch/DRW-0064/T01/adjudication-root-convergence-batch2.md:111)

## 反例封闭测试矩阵

| 场景 | 必须观察到的结果 |
|---|---|
| 四类发布器首写、可见重放、重复发布 | 首写发布已授权前缀。可见重放零追加、可补投影。再次发布字节一致。 |
| 四类 S-07，另加同有效时间后缀、严格未来后缀 | 旧调用保持 `P`。任何 `seq > max(P,Q)` 的注册行均不出现。ARCH 的投影诊断字段也不得暴露隐藏版本。 |
| 两写者颠倒 Phase C 顺序 | 新者先发布时旧者保留新投影。新者只追加时旧者不代发后来后缀。另测显式 rebuild 与 Phase C 交错。 |
| 同 cutoff 多事件与隐藏/延期 | 授权前缀内的并列事件按 seq 全部纳入。隐藏首写、同义延期、冲突均零投影变更。事件可见后的合法重放零追加并补发布。 |
| PLAN A→B→A、PRD/ARCH/drawing registry 缺末行 | 保留确切发布终点，回拨后不退版。部分 registry 从同一前缀补齐，拒绝无法对上事件的孤儿或冲突行。 |
| 冷启动、文件损坏、替换断点 | 真正空根以 `P=0` 首建。有可信发布记录时恢复缺失或损坏的派生文件。不可变快照损坏则拒绝。B 逐个注入待发布记录与各文件替换断点。 |
| 历史授权与首签 | 已完成 amend 在原授权到期后可零追加修复投影。新 amend 仍验当前授权。rev54 目标重建成功，rev29 直接重放继续拒绝。 |

## R-13–R-24 剩余风险

- **R-13｜仍开，两条单次取证缺口。** `review@2` 主路已绑定实际读取的报告，Phase B 也会复核过期。legacy 分支却先读报告 A，随后经 `require_record → load_review` 重读同一路径核验 B，最后仍把 A 的摘要写进 proof。共享债表则分别读取条目、状态和校验文档。若参与 `_blocking` 的第一份表与接受形状检查的表不同，冻结证明可能带入未通过形状检查的条目。具体边界是缺 `authorization`、尚未到期的 P1 豁免，Phase B 只在该键存在时调用 `_waiver_problem`。应让门禁从同一份已校验债表派生条目、状态与证明，并保留合法 legacy 占位与有效豁免的正例。 [legacy 取证](/F:/codist/src/codist/review_record_gate.py:187) · [报告重读](/F:/codist/src/codist/review_placeholder.py:424) · [债表读入](/F:/codist/src/codist/review_checks.py:1051) · [Phase B 豁免校验](/F:/codist/src/codist/review_record_gate.py:281)
- **R-14｜首次 apply 预写路径未见剩余缺口。** `_preflight` 用 Phase A 的两个摘要做有界核验，随后传 `snap_verified=True`，首次提交跳过重复核验。现有测试分别计数两份快照。 [预检](/F:/codist/src/codist/drawing_rituals.py:274) · [提交](/F:/codist/src/codist/drawing.py:858) · [断言](/F:/codist/tests/test_registration_write_tx.py:2302)
- **R-15｜P1 已证实未闭。** S-07、重复 plan 摘要、部分 registry 和独立 rebuild 写边均应纳入同一出版验收。
- **R-16｜多绑定漏判。** 两处检查都只拒绝 `len(set(prim)) > 1`，两个主归档字段声明同一摘要仍通过。裁决要求多绑定拒绝。现有测试只构造两个不同摘要。应继续接受正常的 `reviewed_source_sha256` 加一个主归档字段。 [发布检查](/F:/codist/src/codist/drawing_archive.py:267) · [registry 检查](/F:/codist/src/codist/drawing_registry.py:240) · [现有反例](/F:/codist/tests/test_registration_write_tx.py:2447)
- **R-17｜历史授权重验混用时间。** 注册重放用前缀有效时间，`task.activated` 却用原始 `at` 截断前驱、重验授权。静态反例是注册时授权仍有效，随后某个前驱把有效时间抬过授权到期点，历史 task 激活的原始 `at` 仍落在有效期内。当前路径可用较早时点认可该激活。已有到期重放测试使用同一 `t_start`，缺少此分支。 [激活与注册重验](/F:/codist/src/codist/drawing_rituals.py:287) · [授权到期判据](/F:/codist/src/codist/supervisor_authority.py:169) · [现有测试](/F:/codist/tests/test_registration_write_tx.py:2484)
- **R-18｜目标重建已收敛，历史消费仍有缺口。** Registry 对目标严格核验、历史行从首注册事件派生。ARCH 的 PRD pin 消费入口仍只验 `prd_hash`，drawing 的历史快照读取可直接返回 `machine`。这两条入口都没执行裁决要求的历史快照首签与确认投影严格核验。 [PRD registry](/F:/codist/src/codist/prd_registry.py:250) · [ARCH 历史消费](/F:/codist/src/codist/arch_evidence.py:121) · [drawing 历史消费](/F:/codist/src/codist/drawing_prd.py:347) · [R-18 裁决](/F:/codist/dispatch/DRW-0064/T01/adjudication-root-convergence-batch2-repair2.md:47)
- **R-19｜空集合路径未见剩余缺口。** `rebuild_owners` 对空输入照常调用提交器，产生规范空表，同字节时幂等。 [OWNERS 提交与重建](/F:/codist/src/codist/ownership.py:1152)
- **R-20｜目标快照路径未见剩余缺口。** 校验复用确认形状与投影摘要检查，目标重放会透传 `E_CONFIRMATION_STALE`。R-18 列出的历史消费路径仍可读入仅改 `confirmation` 的快照，因为 `prd_hash` 排除该字段。 [目标快照校验](/F:/codist/src/codist/prd_registry.py:187) · [错误码透传](/F:/codist/src/codist/prd.py:454) · [哈希口径](/F:/codist/src/codist/canonical.py:51)
- **R-21｜带快照的早期 ARCH 未见原缺口。** 快照正文比较已经移到版本阈值之外。兼容分支以是否有事件绑定快照为条件，rev22 的正文比较已接入。 [棘轮比较](/F:/codist/src/codist/arch_ratchet.py:199) · [注册准备](/F:/codist/src/codist/arch_register.py:377)
- **R-22｜普通注册已共享数据，`amend --apply` 仍是例外。** 普通注册把同一实例传给任务检查、豁免哈希与 Phase B。`--apply` 的两次 `prepare` 经 `amend_findings` 都未传 `run_debt_data`，因此各自回落到磁盘读取。将它登记到已划给 Batch 3 的 apply 生命周期迁移，当前证据仅覆盖普通注册共享实例。 [普通注册](/F:/codist/src/codist/drawing.py:389) · [apply 入口](/F:/codist/src/codist/drawing.py:800) · [两次 prepare](/F:/codist/src/codist/drawing_rituals.py:321) · [回落读取](/F:/codist/src/codist/drawing_task.py:115)
- **R-23｜分支已补，提交证据仍有盲区。** `_commit_raw` spy 只记录存在 permit 的调用，所以计数不能证明无许可调用从未抵达原始边。生产 `_commit_raw` 当前会拒绝它。测试应记录所有调用，再分别断言注册、预期激活、拒绝和重放的类型及许可。 [测试守卫](/F:/codist/tests/test_registration_write_tx.py:2786) · [生产拒绝](/F:/codist/src/codist/ledger_store.py:274)
- **R-24｜补档来源未见剩余缺口。** 目标先从已验证且当前可见的账本选择，caller 数据只能与目标 seq、hash 和规范字节对照。随后仍检查最新版本、当前投影摘要、pin 与计数。 [补档来源核对](/F:/codist/src/codist/plan_inputs.py:303) · [补档内容核对](/F:/codist/src/codist/plan_inputs.py:331)

## 收敛判决

**`propose(repair)`，建议拆分 T01 内的工作，不盲开第三轮。** 先由督导确定 B 的发布记录归属和旧仓引导规则，把四类发布器、两条显式 rebuild 写边和崩溃矩阵作为同一个有界包。随后单独验收 R-13、R-16、R-17 与 R-18/R-20 消费接缝，并补 R-23 证据。需要操作员级决定的是持久化发布记录的路径与旧仓缺证时的恢复承诺。S-07 的行为判据已有裁决，可直接作为失败依据。两包均完成独立验收后，再决定 Batch 2 是否准出。 [R-15 裁决](/F:/codist/dispatch/DRW-0064/T01/adjudication-root-convergence-batch2-repair2.md:32) · [高密度监督停点](/F:/codist/docs/TODO.md:1305)