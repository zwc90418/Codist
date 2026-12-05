# RUN12 自评审复审任务书（r4）

你是独立只读评审员（read-only sandbox，工作目录 `F:\codist_run12`）。这是对 r3（`F:\codist\dispatch\RUN12\codex-r3.md`）剩余 1 条作者侧 P1（`W-25`）与 1 条 P2（图纸总述第 28 行）修正的收口复审。

## 外部 P0 说明

外部沙箱账本损坏 P0 未动；图纸保持未签 `confirmation`、未注册，`worker-report.md` 保持 `STATUS: blocked`。

## 本轮复审重点

1. **r3 P1（`W-25` 接线与生产路径对齐）**：
   - 核对 `drawings/DRW-0001.md` 的 `W-25`、`T02` `D-02`、`T05` `D-01`：确认已指定通过 `Ledger.append` 以非 validator 角色（`supervisor`，避开未登记事件前置分支与 `worker` 守卫）请求已登记事件 `system.recovered`，必经 `ledger_core#allowed_roles` → `ledger_codes#spec("E_CAPABILITY")` 构造拒绝，并断言抛出 `CapabilityError(code="E_CAPABILITY")` 且携带 `spec("E_CAPABILITY")["fix"]`（若由前置分支绕过 `allowed_roles→spec` 返回同码则测试失败），目标事件未写入且留存拒绝证据。
2. **r3 P2（图纸总述第 28 行）**：
   - 核对 `drawings/DRW-0001.md:28` 是否已明确区分「4 条直接 CLI 拒绝命令 vs 21 条独立负例测试」以及「一般校验/只读/CAS 负例断言零文件与零事件副作用 vs REQ-03 越权拒绝负例 `W-17`/`W-19`/`W-25` 断言目标事件未写入且允许留存拒绝证据」，消除与具体条款的冲突。
3. **一致性与纯检查复核**：
   - 核对现稿哈希 `216f3c7dc1e7fb154a5779767092b7636f91f488cc8f6fcdc91cef3ec1faa242` 在 `DRW-0001.md`、`placeholder.json`、`dry-run.md`、`worker-report.md`、`receipt.md` 全部一致，且纯检查为 0 block、3 条 `W_E2E_COVERS_DECLARED`。
   - 给出分项结论（作者侧图纸与回执结论及 P0/P1/P2/P3 计数；整轮注册放行态结论）。
