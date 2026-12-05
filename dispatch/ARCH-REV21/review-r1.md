**P0：0；P1：3；P2：1。不可以注册 ARCH-0001 rev21。**

107 条例外全部命中当前源码，三类未登记新增也都被拒绝。阻止本版注册的三个 P1 是：顺延理由与 M3 账本冲突，`due=22` 比承诺的阻塞点晚一版，以及候选稿无法通过 pin-only 的空范围评审。

| 复核项 | 实测与结论 |
|---|---|
| 1. 重钉面 | 从 `git show HEAD:arch/ARCH-0001.md` 取原始字节，与工作树逐字段比较。七个指定对象逐字节相同，机器块外的 58,452 字节也相同。变化仅有 `revision`、`prd.rev/hash`、`confirmation` 和 `G-ARCH-LAYER-SCAN.from/to`。所有 gap 的 ID 与顺序一致。见 `arch/ARCH-0001.md:733`、`arch/ARCH-0001.md:2451`、`arch/ARCH-0001.md:2530`。 |
| 2. 例外与新增 | 重新统计源码后，超过 400 行的文件与基线 **46/46** 相等，读钟按文件、行号和次数 **12/12** 相等，当前禁止的越层边与清单 **49/49** 相等。三份清单相对 HEAD 只改 `due`，owner 均为 `supervisor`。读钟理由与对应函数相符，越层理由描述的是 rev20 存量，规模清单没有独立的 `reason` 字段。内存中新增 401 行文件、未登记的 `date.today()`、`arch_schema → ledger_store`，分别得到 `E_ARCH_RATCHET_NEW`、`E_ARCH_CLOCK_READ`、`E_ARCH_LAYER_IMPORT`。把已有审批上限 493 行的文件增到 494 行，也得到 `E_ARCH_RATCHET_GROWTH`。见 `src/codist/arch_ratchet.py:12`、`arch/ratchet.json:7`、`src/codist/arch_clock.py:101`、`src/codist/arch_layers.py:388`。 |
| 3. 顺延与权限 | **P1①** 顺延依据写的是“M3 本身尚未收口”，但 2026-11-05 的账本已有两条 `milestone.closed(M3)`，收口报告也是 `closed`。原 C6 记录明确要求 rev21 面对这批存量。原派工还明确排除了三份清单。`REQ-88` 要求记录逾期，没有规定每次延期只能由 operator 批；但本次若维持延期，需要补出覆盖三份清单的既有授权，或由 operator 基于正确事实确认。`owner=supervisor` 本身不能证明授权。见 `docs/TODO.md:916`、`docs/TODO.md:965`、`ledger/current.jsonl:164`、`docs/closure/M3.json:955`、`dispatch/ARCH-REV21/prompt.md:8`、`prd/PRD-0001.md:1166`。 |
| 3. 到期边界与收据 | **P1②** R1 的 owner 与有限期限可以用修订号表达，但 `due=22` **含 rev22**。保持源码不变，仅在内存分别以 rev22、rev23 调用三门，所得逾期阻塞依次为 **0/0/0** 和 **46/12/49**。因此目前的配置执行不了“rev22 前清偿或再批”。**P2①** TODO 记下了顺延，另称收据也记录了顺延；实际收据仍是顺延前的 `STATUS: blocked` 和 107 条阻塞。历史收据应保留，补一条顺延后的验收记录即可。见 `AGENTS.md:46`、`docs/TODO.md:966`、`dispatch/ARCH-REV21/report.md:3`、`src/codist/arch_review.py:295`、`src/codist/arch_clock.py:109`、`src/codist/arch_layers.py:389`。 |
| 4. pin-only | **P1③** 对真实已注册 rev20 快照调用 `_pin_only_proof`，rev21 返回 **`False`**。只在内存恢复旧 `gaps`，立即返回 **`True`**。当前 `_review_scope` 四项全空；内存送入 `review@2` 路径也复现了 `E_FIELD_MISSING /artifact/scope`。所以仅补一份评审文件，仍不能让当前候选稿按 `@2` 注册。见 `src/codist/arch_register.py:321`、`src/codist/arch_register.py:345`、`src/codist/review_checks.py:1771`。 |
| 5. 门禁与回归 | Python 3.13.12 实跑普通 `arch check` **退出 0**，0 阻塞、6 告警（5 条既有增长审批、1 条预算未校准）。加 `--placeholder` **退出 2**，唯一阻塞为 `E_PLACEHOLDER_MISSING`，另有相同 6 告警。指定两组 `unittest` **退出 1**，44 项均在临时目录初始化时报错。只读环境没有可写临时目录，本轮未取得回归通过证据。见 `src/codist/arch_register.py:248`、`tests/test_arch_v4_gates.py:221`、`tests/test_review_record_gate.py:223`。 |
| 6. 越层门措辞 | `from/to` 对静态门的描述与实现相符。`check_block` 已接入检查，扫描器提取 AST 的 `Import`、`ImportFrom`，按模块对比对层依赖。49 条是**边数**。正文把重载、导入钩子、`sys.modules`、`exec/eval`、反写父包及运行时序交给 R3/R15，并说明了 `del` 的保守误拒，没有宣称覆盖运行时行为。见 `arch/ARCH-0001.md:2452`、`src/codist/arch_register.py:232`、`src/codist/arch_layers.py:303`、`dispatch/C6/receipt.md:79`。 |

**最小修复面**

1. 按已收口的 M3 事实重新确认顺延，记录授权来源和顺延后的验收结果。若维持“rev22 前清偿或再批”，三份清单应写 `due=21`，使未清偿项在 rev22 开始阻塞。
2. 若 rev21 要走 pin-only，恢复 rev20 的 `gaps`，本次只重钉 PRD，并补齐本版评审记录。C6 的措辞留给具备可核评审范围的修订。
3. 在有可写临时目录的环境重跑指定两组回归，取得真实退出码后再注册。