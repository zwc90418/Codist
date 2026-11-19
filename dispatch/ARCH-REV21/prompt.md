# ARCH rev21：重钉 PRD rev34 + 把 C6 的门写进 G-ARCH-LAYER-SCAN

`arch check` 现在退 2，唯一阻塞 `E_ARCH_PRD_NOT_LATEST`（ARCH rev20 仍钉 PRD rev33，而 PRD rev34 已注册，
`prd_hash=190d9c46f06af080d6db40a018170a1d0bf96065bca8decaa07881e67c62e075`）。

## 授权与范围

只改：`arch/ARCH-0001.md`、`dispatch/ARCH-REV21/**`。不改 `src/`、`prd/`、`drawings/`、`reviews/`、`ledger/`、
`docs/PROGRESS.md`、`arch/ratchet.json`、`arch/clock-allowlist.json`、`arch/layers-allowlist.json`。
不注册、不签字以外的元数据、不 rebuild、不跑全量套件、不调 codex。

## 改动（逐条，其余逐字不动）

1. `revision`：20 → 21。
2. `prd.rev`：33 → 34；`prd.hash`：`190d9c46f06af080d6db40a018170a1d0bf96065bca8decaa07881e67c62e075`。
3. `confirmation`：按 @4 的签字规则由督导代签 —— `by` = `supervisor`，`at` = `2026-11-19T06:40:00+08:00`，
   `capability_ref` = `supervisor@2026-11-19T06:40+08:00:C6-layer-scan#arch-rev21`，`reason` 写
   「PRD rev34 重钉；G-ARCH-LAYER-SCAN 收口为已接线的源码越层门」。若该 schema 只允许 `{by,at,capability_ref,reason}`
   四键就按四键写；现有 rev20 的 confirmation 键名照抄。
4. `gaps[]` 里的 `G-ARCH-LAYER-SCAN`：把「只拦候选自报项、不比对真实源码」改成已实现的事实 + 明确边界，建议文本：
   「已收口：`arch_layers.scan_imports/check_imports` 在 `check_block` 里静态比对 `src/codist/**/*.py` 的导入与
   `layers[].depends_on`，基线 `arch/layers-allowlist.json` 49 条（未登记即拒、到期即拒、消失只告警、坏输入阻塞）。
   静态边界：运算符/描述符重载、C 扩展或导入钩子、`sys.modules` 改写、`exec`/`eval`、子模块反写父包、
   以及运行期导入时序都不覆盖，交 R3/R15；`del` 后整包 opaque 等保守误拒是 fail-closed 取舍。
   判据与 9 轮复评见 `dispatch/C6/receipt.md`。」
   ——如果这条 gap 的 `retire_at` 已经到期或它已完成，可以**删除该条目**并在 `migrations[]` 记一条
   （`id`/`step`/`owner`/`retire_at` 按 schema 必填），同时确保 `gaps[]` 剩余条目仍满足 `arch_contract` 的字段要求。
5. `version`/`confirmation` 之外**不要**改任何组件、层、模块、证据、驱动、ADR、正文段落。

## 验证（真跑，写进报告）

- `python -m codist.arch check arch/ARCH-0001.md`：**退出 0**，阻塞 0；剩余 warning 应为 6 条
  （5 条 `W_ARCH_RATCHET_APPROVED` + 1 条 `W_ARCH_BUDGET_UNCALIBRATED`）。
  5 条 ratchet 告警来自 `arch/ratchet.json` 的既有审批，不是本轮新增。
- `git diff --stat arch/ARCH-0001.md`：只应有一处 gap 文本改动 + 三处（revision/prd/confirmation）。
- 全文 diff 贴进报告。
- 逐字核对：`components` / `layers` / `modules` / `drivers` / `adrs` / `technology` / `target_state` 与本轮改动前
  **逐字节相同**（用 `git show HEAD:arch/ARCH-0001.md` 解析后逐对象比对，写清方法）。

## 收据

`dispatch/ARCH-REV21/report.md`：`STATUS`、diff 全文、`arch check` 退出码与 warning 计数、逐对象比对结论。
