**结论：T1 r1 不通过，退回修复，不进入 T2。P0=0，P1=5，P2=3，P3=0。** `arch check` 的 exit 2 确属 T0 未注册，不计为 T1 缺陷；但 T1 的父版本校验、收口权威来源和全量证据各有独立问题。

**P1**
- **父版本可以冒报。** `src/codist/drawing_registry.py:408` 返回的已注册父快照没有图纸 `schema`；`src/codist/declarations.py:336` 仅在父版本已知时比较。只读探针实得：父任务字节相同、父版本缺失、子任务声称 `@1` → 返回 `1`，无 finding。这也能让已注册 `@7` 父任务在下一版冒报旧版。**最小修法：**由调用方从与登记哈希匹配的父正文取真实版本后注入；缺失或不符报 `E_LEGACY_TASK_MODIFIED`。补真实 `amend` 反例，断言不生成新 revision。
- **旧任务没有完整按父版验。** `src/codist/drawing_checks.py:172` 仍按顶层 `@7` 对所有任务调用 `check_deliverable_trace`。例如合法 `@2` 父任务的交付物没有 `req_refs` 或 `infrastructure`，原版不执行此门，升版后却会在 `src/codist/drawing_selfproof.py:703` 报 `E_DELIVERABLE_NO_REQ`。**最小修法：**任务级版本门消费已核验的有效版本；图级规则仍用顶层 `@7`。补一个 `@2` 历史任务与一个必须严格验的新增任务同图的用例。
- **收口把未注册 ARCH 草稿当权威。** `src/codist/plan_inputs.py:107` 取首个能解析的 `ARCH-*.md`，并跳过版本快照；`src/codist/closure.py:872` 读不到就跳过严格检查。实测该加载器返回 **rev26**，而账本最新登记是 **rev25**。草稿把 `planned` 改成 `existing` 即可改变收口判定，无须注册。**最小修法：**用已验证的 `arch.registered` 事件选版并核对快照哈希；有登记但快照不可验证就产生阻断。测试同时放入已注册快照和内容相反的草稿。
- **整数 `due` 的新旧身份判错。** `src/codist/debt_due.py:62`、`src/codist/arch_clock.py:100`、`src/codist/arch_layers.py:371` 用整数值和当前 ARCH 是否小于 26 猜“存量”；`src/codist/closure.py:832` 则一律禁止整数。同一条记录在 ARCH 检查与收口口径不同；在 rev25 新增 `due: 25` 也不会得到合同规定的 `E_DEBT_DUE_BINDS_REV`。**最小修法：**以冻结存量记录的身份判兼容，不以版本数字猜来源；三表和收口共用该判据。当前三表无存量整数，新增正整数都应报指定码。
- **当前写集与全量收据对不上。** `tests/test_capability_claim_binding.py:55` 已出现专属 T1 的 `399 → 402` 改动，但它不在合同写集；`dispatch/M7B/T1/draft-report.md:68` 仍称未改。`dispatch/M7B/T1/run/02-unittest-discover.out:596` 记录的是旧断言失败，不能验收现在的树。共享树不能据此断定是谁改的。**最小修法：**由督导确认归属，单独授权该文件或从 T1 交付中隔离；对最终写集重取证据。回执也要改正计数：39 failures + 19 errors **总计 58**，扣除这条后是 **57**，不是“其余 58 条”。

**P2**
- **畸形 ratchet 行不能稳定返回拒绝码。** `src/codist/arch_register.py:223` 的 `{"path": p, **r}` 允许行内 `path` 覆盖表键；若其为列表且 `lines` 是整数，第 225 行构造字典会抛 `TypeError`。`src/codist/closure.py:846` 又把显式 `due: null` 当作没写。**最小修法：**以表键为唯一路径，先验行形状；只有缺少 `due` 才免检，显式非法值返回 `E_ARCH_RATCHET`。补两条临时根反例。
- **旧图测试未证明 CLI 接缝。** `tests/test_gate_decoupling.py:422` 正例直接调用 `drawing.amend_file`，`tests/test_gate_decoupling.py:461` 的 rev1 反例直接调用 `run_checks`。ARCH 与 closure 确有真实 CLI 用例；未见 `--no-strict`、mock 判定或用未来码顶替当前码，但不能据此称旧图用例也是 CLI。**最小修法：**从 `drawing` CLI 进入，分别断言退出码、具体 finding，以及新 revision 是否落盘。
- **迁移测试不能发现旧码丢失。** `tests/test_gate_decoupling.py:555` 只验证当前表是当前 `KNOWN_REJECT_CODES` 的子集；从源表删一个旧码，两边同时消失，测试仍绿。**最小修法：**固定迁移前集合或其排序摘要，断言当前集合仅增加合同列出的三个新码。

**已核实**
- `OTHER_CODES` 迁移前后内容相同，再导出有效；`terminal_rows()` 与文档投影逐项逐字一致，旧码未丢。四个零余量文件均合规：`drawing_codes.py` 808→725，`arch_layers.py` 400→398，`drawing_schema.py` 1011→1011，`drawing_checks.py` 2362→2348。`debt_due.py` 155 行，无磁盘或时钟依赖。
- `M7B@YYYY-MM-DD`、非法日历日、里程碑已收口或日期已过，以及 `RUN-DEBT` malformed/expired 均有实现和定向证据。四张硬日期表未见格式改动。生产调用中仅 `arch check` 传 `allow_planned_on_disk=True`，`arch register` 显式严格；收口的问题是**拿错 ARCH**，不是布尔开关。
- 只读复核：真实 `arch check` 唯一输出是 `E_ARCH_PRD_MISMATCH`；单独执行后续语义检查，唯一 block 仍是未登记 PRD，并对 `debt_due` 发出 planned warning。`doctor` 实测 exit 0。现有证据为专项 8 项通过、定向 152 项中 2 项跳过、全量 exit 1。未重跑全量、未修改文件、未写 Git；未见 T1 对账本、评审、REGISTRY 或点名禁改源码的差异。