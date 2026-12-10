VERDICT: fail  
COUNTS: P0=1 P1=8 P2=2 P3=0

Batch 2 存在文档评审门绕过、投影回退和注册快照失验。C-01 维持 `missing/open + operator-waived`，历史红证缺失未计入失败。

### P0

1. **跨评审生效点时，旧占位收据仍能放行注册。** Phase A 在策略生效前用 legacy 占位通过，得到 `gate_checked=True`。同一物理 HEAD 下，Phase B 的时钟跨过屏障，文档评审策略变为生效，但旧的 `gate_checked=True` 使复核继续批准。我用实际门函数做了只读内存探针，策略从 `False` 变为 `True` 后，批准结果仍为空 findings，且许可已设置。违反 §2.7 和 P-04。应绑定实际核验过的评审策略及收据证明，在锁内按可见视图复算。策略变化时应拒绝本次提交并重新准备。 [registration_transaction.py:152](/F:/codist/src/codist/registration_transaction.py:152) · [registration_transaction.py:269](/F:/codist/src/codist/registration_transaction.py:269)

### P1

1. **真实 ARCH 代签和图纸 amend apply 仍在账本锁内做普通 I/O。** 督导 ARCH 代签先取锁，再读工作稿、核评审收据、测量源码树并写快照。`amend --apply` 取锁后重跑候选准备、写不可变快照并替换正本。普通 PRD 和 milestones 的可见重放也在锁内读取并解析快照。违反 §2.7。应把注册准备移到锁外，锁内只消费准备结果、执行 CAS 和有界快照哈希核验。 [supervisor.py:149](/F:/codist/src/codist/supervisor.py:149) · [arch_register.py:471](/F:/codist/src/codist/arch_register.py:471) · [drawing_rituals.py:342](/F:/codist/src/codist/drawing_rituals.py:342) · [prd.py:469](/F:/codist/src/codist/prd.py:469) · [milestones.py:852](/F:/codist/src/codist/milestones.py:852)

2. **Phase C 可以用旧事件前缀覆盖新投影。** 令 A 在 rev N 可见提交后、取得投影锁前暂停。B 提交并发布 rev N+1 后，A 仍用自己保存的前缀发布，当前 plan 回退到 rev N，三种 registry 也有同类窗口。另有 `OWNERS.json` 恢复差异：历史版本独有的属主条目在原表存在时被保留，删表后从每图最新版重建时则消失。违反 §2.2、§2.3、§2.7。应在稳定投影锁下无写锁地读取当前可见事件，再按明确的历史属主规则一次性重建。 [plan_inputs.py:236](/F:/codist/src/codist/plan_inputs.py:236) · [prd_registry.py:178](/F:/codist/src/codist/prd_registry.py:178) · [arch_snapshot.py:239](/F:/codist/src/codist/arch_snapshot.py:239) · [drawing_archive.py:315](/F:/codist/src/codist/drawing_archive.py:315) · [ownership.py:1167](/F:/codist/src/codist/ownership.py:1167)

3. **普通图纸的 Markdown 归档缺失或篡改后，重放仍能成功。** 普通 `drawing register` 的 actor 没有归档字节摘要。保留 `.rev<n>.json`，删除归档或只改归档正文，再重放同一候选，Phase C 遇到 `bound=None` 会跳过归档核验并继续发布。违反 §2.2、§2.5 和 §4.4。应为每次新注册绑定归档字节摘要，发布前校验。获准补写归档时也必须匹配事件摘要。 [drawing_rituals.py:122](/F:/codist/src/codist/drawing_rituals.py:122) · [drawing_archive.py:289](/F:/codist/src/codist/drawing_archive.py:289) · [drawing_archive.py:359](/F:/codist/src/codist/drawing_archive.py:359)

4. **PRD 快照可以接受被改写的首签事实。** 只改 `.rev<n>.json` 中的 `machine.confirmation.by`、`at` 或 `authorization`，保留其余内容，重放校验仍通过。`prd_hash` 排除 `confirmation`，快照校验也未与首注册事件的签名字段核对。内存核验确认签名变更会改变快照字节而保留 `prd_hash`。违反 §2.2、§2.8 和 §4.4。应将完整快照绑定首注册事件，并核对其中的签名事实。 [prd_registry.py:138](/F:/codist/src/codist/prd_registry.py:138) · [canonical.py:51](/F:/codist/src/codist/canonical.py:51) · [prd.py:284](/F:/codist/src/codist/prd.py:284)

5. **图纸可见重放把历史事件与自身比较。** 以同键重提一个已代签注册的图纸，当前请求的 actor、来源摘要或 `cause_seq` 可以不同。重放分支把历史 actor、payload 和 `cause_seq` 传给中央判定，覆盖了请求原有值。内存探针中，以请求字段比较得到 `conflict`，以历史字段回填得到 `replayed_visible`。`amend --apply` 的注册重放也使用同一做法。违反 §2.6、§2.8。应以当前请求构造比较数据，匹配成功后再用历史事件恢复投影。 [drawing_rituals.py:202](/F:/codist/src/codist/drawing_rituals.py:202) · [drawing.py:854](/F:/codist/src/codist/drawing.py:854) · [registration_transaction.py:214](/F:/codist/src/codist/registration_transaction.py:214)

6. **ARCH rev23 起的重放把签名时间变化当成同版改写。** 首次注册后丢失 registry，仅修改候选 `confirmation.at`，或让督导在新的时点重新生成代签字节。`arch_hash` 相同，但棘轮在重放到达中央语义比较前，已按候选全文哈希返回 `E_ARCH_REVISION_REWRITTEN`。违反 §2.4、§2.8。应验证首注册快照，并仅容许候选 `confirmation` 字段变化，同时保留对正文和棘轮标记漂移的拒绝。 [arch_register.py:388](/F:/codist/src/codist/arch_register.py:388) · [arch_ratchet.py:195](/F:/codist/src/codist/arch_ratchet.py:195) · [supervisor_queue.py:147](/F:/codist/src/codist/supervisor_queue.py:147)

7. **PRD 重签的隐藏重试和正文发布存在竞态。** 生效前，默认重签在未来屏障后落账。在屏障仍未越过时稍晚重试相同请求，本次 `view.stamp_at` 改变了 `confirmed_at`，完整 payload 比较把同一重签意图判为冲突。现有测试把两次调用冻结在同一时刻。可见后，正文的比对与原子替换之间也有窗口，并发更新可在二者之间被覆盖。违反 §2.6、§2.9 和 N-04。应在中央匹配中保留首个事件的有效签名时间并核对签名意图，同时让正文发布使用串行化的比较与替换。 [prd.py:534](/F:/codist/src/codist/prd.py:534) · [prd.py:573](/F:/codist/src/codist/prd.py:573) · [test_registration_write_tx.py:277](/F:/codist/tests/test_registration_write_tx.py:277)

8. **图纸注册沿用锁外的 RUN-DEBT 到期判断。** 令 Phase A 在到期日结束前完成，Phase B 在次日取锁，期间 HEAD 不变。Phase A 按 `pref_now.date()` 放行，Phase B 无到期判断，仍可提交 `drawing.validated`。精确 `finding_hash` 比较已接入，但也不能识别 Phase B 新出现的阻塞项。违反 §2.7 和 N-05 的提交时前件要求。应在 Phase A 准备债务数据，按 Phase B 时点重算阻塞项及可豁免哈希。 [drawing.py:389](/F:/codist/src/codist/drawing.py:389) · [drawing_rituals.py:182](/F:/codist/src/codist/drawing_rituals.py:182) · [run_debt.py:254](/F:/codist/src/codist/run_debt.py:254)

### P2

1. **测试尚未证明 AST 写边一致性和锁内 I/O 边界。** `test_12` 在调用 `write_tx` 时就记录入口名，只把它与登记表比较，未观测每条实际提交边。AST 扫描依赖位置参数和少数字面量，覆盖不到间接调用。全入口 I/O 探针只拦 `os.walk`、子进程和少数投影替换，`Path.open` 探针只跑 PRD 首写。§4.1、§4.8、§4.9 的证据应补到真实提交边、可见重放、督导代签和 amend 入口，并对拒绝路径断言零事件、零投影及具体错误码。 [test_registration_write_tx.py:692](/F:/codist/tests/test_registration_write_tx.py:692) · [test_registration_write_tx.py:908](/F:/codist/tests/test_registration_write_tx.py:908) · [test_ledger_write_tx.py:98](/F:/codist/tests/test_ledger_write_tx.py:98)

2. **已上线的 milestones 版本缺少切换接续证据。** 我核对到现有 `PLAN` rev43（seq 2023）的 digest 与 `docs/plan.milestones.json` 一致，仓库中缺 `docs/plan.milestones.rev43.json`。同 digest 走到重放分支时会按 §2.3 正确拒绝，但目前没有证据说明这一既有确认版本如何接入新的恢复机制。应明确历史版本切换规则，并验证获准、经事件摘要校验的补档路径。 [milestones.py:783](/F:/codist/src/codist/milestones.py:783) · [plan_inputs.py:199](/F:/codist/src/codist/plan_inputs.py:199)

本次重算了收据列出的 54 项源码、测试和原始输出哈希，全部匹配。静态核对确认低层 `record_grant`、`record_waiver` 已接中央入口，高层 `GrantCli.record` 仍走 Batch 3 兼容路径，N-01 三个低层审批点收到可见前缀。Batch 1 R1–R3 的核心判定保留。`arch.py` 的退出码 4 接线符合授权，扩张的测试文件与本批直接相关，未发现新增生命周期入口迁移。ARCH 映射例外 seq 2157、2161 均在账本中可见。

本轮未运行测试套件。只读前置 `codist.next` 因本机解释器缺少 `tzdata` 未完成。以上结论来自当前源码、原始证据和只读内存探针。