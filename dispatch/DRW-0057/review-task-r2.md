角色：独立只读评审者（第二轮，图纸四问复核）。对象：`dispatch/DRW-0057/DRW-0057.candidate.md`（候选，尚未注册、无 confirmation）。不运行测试、不改文件、不写代码。

你上一轮报告是 `dispatch/DRW-0057/astra-r1.md`：`fail`，`P0=0 P1=1 P2=2`。本轮按你的清单改了三处，**只改这三处**：

1. **P1（provisional 重复申请）**：棘轮段改成「只有 ARCH 尚未声明的四个新模块（`drawing_rituals`/`test_isolation`/`supervisor_close_packet`/`closure_debt`）才走 provisional；`rebind` 已在 `arch/ARCH-0001.md` 的 `modules` 里声明，直接沿用其层与路径，不重复申请」。
2. **P2（C-05 强度）**：`C-05` 的 `expect` 与 `X-05` 的 `assert` 现在要求：错误类必须是 `channel_startup_transient`、重试 **2–3 次**（一次放弃或更多次都判红）、`E_LEDGER_BUSY` 独立有界重试且不共用该次数、非目标错误零重试。
3. **P2（教学文件零撞墙）**：`D-14` 的 `shape` 与 `infrastructure.reason` 现在要求 `zero_hits=true` 时必须同时交非空 `reviewed_lines`，否则不得声称已消除 `E_TEACHING_MISSING`。

请只回答三件事：

1. **P1 是否关闭**：`rebind` 的措辞是否已不再要求重复申请 provisional；四个真正新模块是否仍被要求走 provisional；这条改动是否引入新矛盾（例如与 `declarations.created` 或 `architecture.modules` 冲突）。
2. **两条 P2 是否关闭**：`C-05`/`X-05` 的次数与错误类是否已可判（能否区分「只重试一次」与「重试 2–3 次」）；`D-14` 的 `zero_hits`/`reviewed_lines` 条件是否与 `src/codist/teaching.py` 的实际判据一致。
3. **全版复核**：逐条核过 **4 REQ / 4 AC / 17 case**（一任务一 AC、命令与方法名同序、`expect_exit` 整数、13 个既有文件的净变化 ≤0 与锚点一致、禁写面未触碰）。有新问题就列。

输出格式（严格）：
- `VERDICT: pass|pass-with-notes|fail`
- `COUNTS: P0=<n> P1=<n> P2=<n> P3=<n>`
- `FINDINGS:` 每条 `- [P1] <位置> | <问题> | <依据>`；没有写 `-（无）`
- `COVERAGE: <写明是否逐条核过 4 REQ / 4 AC / 17 case>`

只读、不执行测试、不修改文件。
