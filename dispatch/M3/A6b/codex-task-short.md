# codex review (short)：A6b 三图候选

只读评审，不修改文件、不写账本、不写 Git。不要跑全量测试；只读文件，回答 P0/P1/P2。

必读：
- `dispatch/M3/A6b/report.md`
- `dispatch/M3/A6b/DRW-0001.rev28.candidate.md`
- `dispatch/M3/A6b/DRW-0002.rev25.candidate.md`
- `dispatch/M3/A6b/DRW-0003.rev16.candidate.md`
- 原图 `drawings/DRW-0001.md`、`DRW-0002.md`、`DRW-0003.md`（只读）
- `arch/ARCH-0001.md`（rev3，hash `42e3bd4f…`）

只回答 5 个问题，每条 1–3 句：
1. 三份候选的 `@6` / `arch{ARCH-0001,3,42e3bd4f…}` 是否正确；0001 的 `ledger_recover`→`_ledger_recover` 修法是否与 ARCH 一致、是否有漏改引用。
2. 0002/0003 的 `ref.revision` 是否真为 28、entrypoint 是否仍存在；EP-11 升 rev5 是否可注册；有没有 ref 目标不存在/循环。
3. 0001 T03/D-05 与 X-10 的改动是否真绑 `run`、有没有伪造 run 或删 prose 而不说明；`T03-receipt-rev28.md` 是否够并入。
4. 三份候选有没有删/缩 scope、tasks、steps、wiring、forbidden、交付物；有没有借 `@6` 改语义。
5. 有没有 P0/P1 级不可注册风险（除“rev28 未注册”导致的 0002/0003 `E_ENTRY_REF_UNKNOWN_REVISION` 预期外）。

输出：第一行 `P0=n / P1=n / P2=n`；逐条 `[P0/P1/P2] 文件:行 问题 → 建议`；最后写“未发现未处置 P0/P1”或列出阻断项。不要复述背景。
