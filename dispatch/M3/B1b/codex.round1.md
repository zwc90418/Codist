P0=2 / P1=8 / P2=0

[P0] `dispatch/M3/B1b/DRW-0012.candidate.md:148-171,219-231`：EP-01/02/05 的 `resolution_by` 与实际 wiring 目标属主不符，分别把 T01/T02/T03/T05 凑入；按 [`drawing_selfproof.py:671`](<仓库根>/src/codist/drawing_selfproof.py:671) 的覆盖与顺序判定应拒绝。→ 按 W-01/W-10/W-18 的真实 `to` 属主重写数组，删除无关任务并按 wiring 首次触达排序。

[P0] `dispatch/M3/B1b/DRW-0012.candidate.md:244-359,384-442,483-526`：大量 wiring 负例复用无关命令：W-01～W-09、W-18～W-21 都只改 `--of 9`，W-11～W-15 都用 `--stage bogus`；这些命令不能证明对应 wiring 断开、scope、跨图或 skipped 判据。当前 [`drawing_arch.py:204`](<仓库根>/src/codist/drawing_arch.py:204) 只检查负例形状和退出码，故可“绿灯空转”。→ 每条 W 绑定会切断其 `to` 的专用畸形夹具，并断言具体拒绝码及 stderr 首行；W-13/W-14 必须分别命中 `E_DEPEND_UNKNOWN_DRAWING`/`E_DEPEND_SKIPPED`。

[P1] `dispatch/M3/B1b/DRW-0012.candidate.md:1-4`；`prd/PRD-0001.md:499-511`：候选排除 REQ-39，但 REQ-35 明确要求 scope 变更计入预算，REQ-36 也要求现行图变更计入预算；这会把已声明 REQ 的规范性子句留空。→ 纳入 REQ-39/AC-55，或明确把预算子句延期到具体里程碑并从本图覆盖声明中拆出。

[P1] `dispatch/M3/B1b/DRW-0012.candidate.md:1107-1133,1149-1157`：T05 只定义 `kind`、`superseded_by` 和 fold，没有覆盖 REQ-34 要求的 skip 授权人、理由、时间留痕。→ 为 `task.skipped` 定义并测试授权字段，补缺字段拒绝和事件审计断言。

[P1] `dispatch/M3/B1b/DRW-0012.candidate.md:714-725`：T02 对 `removed_refs` 的位置自相矛盾：D-01 说它是 `scope` 可选字段，D-02 又说 scope 只含 `req_refs/ac_refs`；现有 schema 也只允许后者。→ 固定契约位置（建议仅进入 `drawing.validated.payload.scope_change`），同步 schema、amend 输入和负例。

[P1] `dispatch/M3/B1b/DRW-0012.candidate.md:977-1006,1023-1041,1085-1086`：`--of` 绑定“上一版”只有 prose，测试没有专门断言 stale/lower/higher revision；“失败三处都不写”也只覆盖门禁拒绝，没有事件、artifact、REGISTRY 中途写失败的注入测试。→ 增加精确 `--of` 负例及逐持久化点故障测试，验证三处均保持不变、旧 revision 保留。

[P1] `dispatch/M3/B1b/DRW-0012.candidate.md:139-166,220-227,367-429,1320-1360`：入口 e2e 指向当前不存在的 `drawings/DRW-0012.md`、`tests/fixtures/amend-cycle`、`scope-change`；候选也没有声明创建这些夹具，当前 [`drawing.py:1080`](<仓库根>/src/codist/drawing.py:1080) 还没有 `amend` 子命令。→ 把夹具和真实候选路径列为交付物，并在集成任务中实际执行可运行命令。

[P1] `dispatch/M3/B1b/DRW-0012.candidate.md:620-622,753-756,1008-1015,1149-1152`：四组 manual expected 只有一段 `assert`，没有可执行的人工步骤；AC-44/50/51/52/53/56 的 PRD 验证本身都是多步检查。→ 在收据中逐条列人工步骤、预期观察值和签名点，避免把整段 prose 当作人工证据。

[P1] `dispatch/M3/B1b/DRW-0012.candidate.md:1071-1075` 与 `drawings/DRW-0004.md:568-573`：T04 把 `drawing#close_drawing`/`reopen_drawing` 声明为本图 authority，同时入口又以 ref 消费 DRW-0004 的同一能力，形成跨图写权归属冲突。→ 删除本图 authority 声明，仅保留 ref 消费；若确需接管，补正式 handover 与 operator 授权。

[P1] `dispatch/M3/B1b/DRW-0012.candidate.md:1-4`：没有按 AGENTS 要求给出 TODO、M2 设计待办和未完成项的覆盖/不做/顺延对照表；仅用三行 prose 排除 REQ-39、REQ-37、REQ-72，无法证明其余缺口已处置。→ 增加逐条对照表，明确每项落到本图、明确不做理由或目标里程碑。

阻断：存在 2 项 P0、8 项 P1，当前候选不应注册。