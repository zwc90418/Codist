**fail**  
P0=0, P1=6, P2=0

R-25 的发布端点仍可能授权尚未发布的属主数据。另有反例会覆盖损坏的发布记录、阻断合法的崩溃恢复，或让同一工作区的两个写者各自持锁。附加裁决的 PRD 旧测契约对齐通过。

### P1-1 图纸注册表的发布端点越权推进 `OWNERS.json`

在尚无 drawing 发布记录时，让 rev2 的账本事件和快照可见，先运行 `drawing registry rebuild`。它提交端点 rev2，但目标清单只有 `drawings/REGISTRY.json`。随后将截止点回拨到 rev1，再执行携带 `W=rev1` 的旧 Phase C。内存探针确认，旧调用借 `P=rev2` 首次写出了 rev2 的属主数据。预期是 `P` 只保留已发布的部分。让显式 rebuild 在推进共享端点前完成全部投影，或分别证明各目标的已发布端点。 [drawing_archive.py:384](F:/codist/src/codist/drawing_archive.py:384) · [drawing_archive.py:339](F:/codist/src/codist/drawing_archive.py:339) · [projection_publication.py:304](F:/codist/src/codist/projection_publication.py:304)

### P1-2 损坏的发布清单可以被静默覆盖

将 PLAN `prepared` 记录的目标摘要改成另一个合法格式的 SHA-256，再携带更晚的可见端点调用发布器。实现仅在端点未推进时比较目标摘要，因此会覆盖损坏记录。ARCH 的 `committed` 记录即使在同一端点也跳过该比较。两条路径均由内存探针确认。预期是拒绝并保留可疑字节。应先按旧记录绑定的端点校验完整清单，完成或拒绝该次恢复，再处理新端点。现有篡改用例只覆盖同端点 PLAN。 [projection_publication.py:338](F:/codist/src/codist/projection_publication.py:338) · [tests/test_projection_publication.py:1038](F:/codist/tests/test_projection_publication.py:1038)

### P1-3 ARCH 的两个写入口无法互相恢复同一个 `prepared`

让仓内存在一个未引用的 ratchet 基线。显式 `arch rebuild` 会将其列入 `orphans`。若在 `prepared` 落盘后、替换注册表前中断，同端点的普通注册重放不会生成这项基线诊断，因此重算摘要不符并拒绝恢复。反向切换入口也会产生不同字节。账本与快照完整时，合法重放仍会失败。两个入口应在同一锁内使用同一个目标构建器，并补充双向切换入口的中断恢复用例。 [arch_register.py:479](F:/codist/src/codist/arch_register.py:479) · [arch_ratchet.py:389](F:/codist/src/codist/arch_ratchet.py:389) · [arch_snapshot.py:307](F:/codist/src/codist/arch_snapshot.py:307) · [projection_publication.py:347](F:/codist/src/codist/projection_publication.py:347)

### P1-4 同一工作区可以得到两把跨进程锁

同一账号、同一工作区的两个进程只要使用不同的绝对 `LOCALAPPDATA`，就会得到不同锁文件。POSIX 上的 `XDG_CACHE_HOME` 有同样问题。只读探针确认两个路径不同。两个写者可以同时通过校验，先算完旧字节的写者若最后替换，就能回退新投影。应使用不受单个进程环境覆盖影响的锁根，并将现有双进程测试扩展到缓存目录不同的场景。 [projection_publication.py:70](F:/codist/src/codist/projection_publication.py:70) · [tests/test_projection_publication.py:741](F:/codist/tests/test_projection_publication.py:741)

### P1-5 投影和记录双失后，同截止点的旧调用仍能回退

令 PLAN 两个版本具有相同有效时刻 `T`，先完成 rev2 发布，再丢失当前投影与记录。墙钟回拨后，延迟的 rev1 Phase C 仍携带 `min_cutoff=T`，所以 `C` 可见两条事件，但 `W` 只有 rev1。缺失分支仅检查 `C` 之后是否还有相关事件，随后把 `P` 置零并发布 rev1。内存探针确认该分支选择端点 1。双失且无法证明首次发布时，应要求 `Q` 覆盖全部相关物理事件，否则拒绝写入。现有双失测试用较早的 `C` 将 rev2 排除在可见前缀之外，未覆盖此情形。 [projection_publication.py:275](F:/codist/src/codist/projection_publication.py:275) · [projection_publication.py:292](F:/codist/src/codist/projection_publication.py:292) · [tests/test_projection_publication.py:696](F:/codist/tests/test_projection_publication.py:696)

### P1-6 共享发布协议引入生产依赖环

对当前工作树运行只读 AST 导入扫描，得到 `projection_publication → ledger_store → ratchet_inputs → arch_snapshot → projection_publication`。函数内导入仍形成生产依赖环，违反 R2。将新模块按裁决映射为 `drawing/io` 后，单边层级检查通过，但映射例外未豁免依赖环。可由上层注入只读物理验链入口，让共享发布模块无需反向导入账本。 [projection_publication.py:272](F:/codist/src/codist/projection_publication.py:272) · [ledger_store.py:14](F:/codist/src/codist/ledger_store.py:14) · [ratchet_inputs.py:9](F:/codist/src/codist/ratchet_inputs.py:9) · [arch_snapshot.py:28](F:/codist/src/codist/arch_snapshot.py:28)

**旧测与证据。** PRD 旧测确实验证了链 B 触发 `E_HEAD_MISMATCH`、链 A 的发布记录和投影逐字节保留，以及显式清理后仅追加一条新事件、`prd.check_file` 通过。收据第 21、22 节列出的 40 项文件与原始输出 SHA-256 均与当前字节匹配。督导的 327/328 是附加裁决前的记录，附加裁决后的原始日志记录了 328/328。本次复审使用源码、既有输出和内存探针，未写入文件或运行测试套件。 [tests/test_prd_register.py:184](F:/codist/tests/test_prd_register.py:184) · [supervisor-findings.md:9](F:/codist/run/t01-supervisor-verify-batch2-repair3-20261210/supervisor-findings.md:9) · [附加裁决测试原始输出:35](F:/codist/run/workers/530222ebddbb461293a456a39d5b56be/b2r3p1a1-affected-suites.out:35)