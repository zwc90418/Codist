# codex 只读评审（督导短评审）

> 从 `dispatch/M3/A6b/codex-run.log` 提取的最终答复；执行者是督导会话，不是施工会话。

P0=0 / P1=0 / P2=0

1. `[P2] DRW-0001.rev28:225-227,286,639,850,1577；ARCH-0001:522` 三图均为 `codist/drawing@6`，ARCH pin 正确；`ledger_recover` 的机器引用已统一为 `_ledger_recover#_recover`，残留旧名只在历史说明文字中。→ 建议保持。

2. `[P2] DRW-0002.rev25:1003-1045；DRW-0003.rev16:313-319；DRW-0004.rev5:7,190-193` 0002/0003 的 ref 分别确为 DRW-0001 rev28，EP-11 为 DRW-0004 rev5，目标入口均存在；引用图无循环。→ 建议先注册 0001 rev28，再注册 0002/0003。

3. `[P2] DRW-0001.rev28:2522-2531,2590-2593；T03-receipt-rev28.md:9-32` T03/D-05 与 X-10 均绑定真实 `run`，没有伪造 run 或删 prose；rev28 收据覆盖所列命令与退出码，足够并入既有 receipt。→ 建议由督导按报告步骤追加收据段。

4. `[P2] 三份候选：DRW-0001.rev28:181；DRW-0002.rev25:590；DRW-0003.rev16:108` 对照机器块未发现 scope、tasks、steps、wiring、forbidden 或交付物删减；`@6` 只引入 ARCH pin，改动限于已说明的引用、模块名、收据和断言。→ 建议保持当前范围。

5. `[P2] report.md:60-62` 除尚未注册 rev28 导致的预期 `E_ENTRY_REF_UNKNOWN_REVISION` 外，未发现 P0/P1 级不可注册风险。→ 建议按注册顺序复核。

未发现未处置 P0/P1
