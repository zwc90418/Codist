# 最终收口评审（只读，窄口径）

> 只读：不得改文件、不得写账本、不得提交。仓库根 `F:\codist`，HEAD `eafb6cf`，全部未提交 WIP。
> 背景：M4.2 的 codex 已评审 4 轮；第 4 轮的**唯一 P0**是“门槛读未验证的账本事件（只验 seq，不验哈希链），
> 篡改 `arch.registered.payload.schema` 可抹掉生效点，影响面门放行派工”。修复后四个阻塞点改用
> `Ledger.verified_events()`（验链 + payload）。第 4 轮 P1=0；P2 只剩 `drawing_arch_pin._drawing_modules`
> 非法 modules 折成空集，已改成返回 `None`。
> **本轮只判这一条 P0 是否真闭 + 改动有没有引入新的 P0/P1**；不要重做全量架构评审（前 4 轮已覆盖）。

## 判据

1. **读取面**：生产代码里，凡是喂给影响面判定（`arch_impact.check_hold` / `level_state` / `status` /
   `milestones.arch_gate` / `closure` 收口门 / `dispatch.impact_gate`）的事件，是否都来自
   `verified_events()`？列出仍用 `events()` 的调用点，并判断它是否在门的判定路径上（写路径/幂等重放可以，
   但必须说明为什么不构成绕过）。
2. **篡改不可绕过**：删掉/改坏 `arch.registered` 的 `payload.schema`、或不重算封套 hash 时，
   派工/里程碑确认/收口是否 fail-closed（而不是“没有生效点”放行）；`dispatch.once` 是否在跑 worker
   之前就拒绝。
3. **无账本 vs 坏账本**：没有 `ledger/` 目录时是否仍返回零事件（不能把“没有账本”当“账本损坏”）；
   有账本但坏链时是否拒绝。
4. **回归**：`dispatch.py` / `milestones.py` / `closure.py` / `arch_impact.py` / `prd.py` / `impact.py` /
   `arch_register.py` / `drawing_arch_pin.py` 的改动有没有引入新的 P0/P1（只判这 8 个文件的 diff 语义）。
5. 若确认 P0=0/P1=0，明确写 `ACCEPT`；否则给最小复现（文件:行 + 步骤）。

## 输出

`P0/P1/P2` 分组，每条一句话 + `文件:行` + 复现/理由；最后一行 `P0=<n> P1=<n> P2=<n>`，并写 `ACCEPT` 或 `REJECT`。
