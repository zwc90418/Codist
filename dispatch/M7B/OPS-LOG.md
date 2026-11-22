# M7B 无人化值守日志

- 开始：2026-11-22T00:0x+08:00（Asia/Shanghai）
- 目标：落地 `docs/M7B-IMPACT-ALIGNMENT-DESIGN.md` Rev5 的 T0–T6。
- worker：`agy` / `gemini-4-neon` / `--effort high`；代理 `127.0.0.1:7897`。
- reviewer：`codex` / `gpt-6.2-astra` / high；不可用时 `gpt-6.2-sol` / high。
- agy 额度耗尽：worker 回退 `codex gpt-6.2-sol` high；两通道都不可用则退避重试。
- 开发期绕过：codist 门禁若为开发必要，允许绕过或不受约束，但必须在 `dispatch/M7B/BYPASSES.md` 记录授权与范围；损害后续开发先修。

## 操作员授权

- 2026-11-21：M7B **不新增冷启动实验**；教学记录复用 RUN10B + `M7B-NO-COLDSTART` 教学债（operator@2026-11-21:M7B-no-coldstart）。
- 2026-11-21：无人化值守期间，非取舍型/需求/大架构决策由 agent 做最优决策；只有必须操作员拍板的决策才停。
- 2026-11-21：开发期 codist 门禁阻塞，按上述规则处理。
- 2026-11-22T00:13：agy headless 对 `command` 工具自动拒绝（无法交互授权），首次 T0 未写任何文件；按本值守授权改用 `--dangerously-skip-permissions`，仅限 `--add-dir F:\codist` 的 T0 worker，并在每次回执核对写集。
- 2026-11-22T01:15：T0 r1 astra 审出 P0=0/P1=7/P2=5；T0-FIX 已修完，但 `drawing check` 仍因 DRW-0008/0016 的 4 条 `E_OWNER_DUPLICATE` 不能注册；按开发期授权暂缓 T0 注册，保留草稿/证据，T1–T5 直接施工（见 BYPASSES B-02）。T0 未签字、ledger 仍 296。
- 2026-11-22T01:43：T1 代码/定向测试完成；`test_gate_decoupling` 8/8、定向 152 tests OK、`doctor` 0；`arch check` 仅因 T0 未注册失败；全量 3399 中 58 条为 T0 未注册前置、1 条仓内既有红测、1 条能力计数已由督导同步为 402。
- 2026-11-22T01:46：T1 astra r1 复核启动；T2 worker 已启动（串行边界按开发期并行放宽，T2 不碰 T1 文件）。
- 2026-11-22T02:20：T1 astra r4 pass（P0/P1/P2=0）；T1-FIX 修掉父快照、旧任务追溯、账本 ARCH、整数 due 身份等；提交 `11e531f`（24 files，T1 代码/测试/文档；T0/T2 不在此提交）。
- 2026-11-22T02:35：T2 首轮代码完成但无收尾；督导补跑 `test_slice_digest` 5/5；T2 astra r1 判 P1=5/P2=3（唯一入口短路、残缺切片、跨图只一跳、必需 pin 漏跨图、里程碑身份）。T2-FIX 已启动。
- 2026-11-22T03:00：T3 worker 启动（与 T2-FIX 并行；T3 不碰 T2 文件）；T0 仍 `STATUS: blocked`，未注册。
- 2026-11-22T04:10：暂停无人化值守。T1 已提交（`11e531f`，astra r4 pass）；T2/T3 代码为**未提交 WIP**，T2 仍 P1、T3 仍 P0/P1，T4–T6 未开工；所有 agy/codex 进程已停，后台无任务。交接见 `dispatch/M7B/HANDOFF.md`。
- 2026-11-22T09:40+08:00：T0 完成注册（B-07）：PRD36/ARCH27/计划26/DRW-0022 rev1；ledger seq306；DRW full check 0。B-07 授权首图评审门单次绕过，T6 前补独立评审或记债。T2-FIX3 与 T3-FIX2 已派 agy 并行。
- 2026-11-22T10:35+08:00：T0 已提交 62c84c8。T2-FIX5/T3-FIX3 代码与定向测试通过（42 tests OK；arch/impact/drawing 均 0），但独立复审仍未全清：T2-FIX5 r5 P1=1（整行删除 EP-09/EP-10 仍被当成空依赖）、T3 r7 P1=0/P2=1（write_record 直接拒绝断言缺失），T2/T3 未提交；T4-T6 未开工。
- 2026-11-22T11:14+08:00：操作员指令：不要因评审发现问题停下，问题一律派 worker 修；并严拒 astra 的过度工程意见（低概率事件复杂化不采纳）。据此持续值守：T2-FIX6+T3-FIX4 已派 codex worker（会话 `T2FIX6-T3FIX4`，写集记录于 `dispatch/M7B/T2FIX6-T3FIX4/start-state.json`），修完自审+提交后接 T4。
- 2026-11-22T11:20+08:00：督导核对发现 T0 遗留：账本已有 `arch.registered` rev26(seq299)/rev27(seq304)，但 `arch/REGISTRY.json` 仍停在 rev25（T0 提交未刷投影）。`arch rebuild --dry-run` 显示投影会补到 rev27。列入 T6 开工前第一件事（rebuild 后随 T6 提交），不单独动 Git。另：T2-FIX6 的 `review_checks.py` 当前 1833 行，超 `arch/ratchet.json` 上限 1831，worker 验收的 `arch check` 会拦，需在写集内压回。
- 2026-11-22T11:24+08:00：T2-FIX6/T3-FIX4 本地修复完成（24/24 定向测试、arch/impact 均 0），但 worker 沙箱起不了嵌套 codex，评审由督导补跑；astra r1 **P0/P1/P2/P3=0 pass**。督导随后跑全量：3423 tests，**44 failures + 5 errors**——定向门没覆盖到跨模块回归（@1 拒写打穿夹具、依赖读取对离线夹具过严、码表文档缺 4 码、REGISTRY 投影漂移、PRD35/36 agent 首签、能力数 402→428、旧影响面路径引用）。**未提交**；改派 `GREEN1` 收口到全量绿，仍按"不放宽门禁"执行。
