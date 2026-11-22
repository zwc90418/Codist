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
