结论: pass

P0: 无发现。

P1: 无发现。

P2: 无发现。

P3/notes:

- P3-1 已消除。`dispatch/A1-DRW-0011/neg/closed-drawing/**`、`run/negatives.json`、13 个 `run/negatives/W-01..W-13.out`、`run/dryrun.json` 与 17 个 `run/dryrun/*.out` 均存在。图纸中的 13 条 negative 与 `negatives.json` 的 `cmd/expect_exit/error_code` 逐条完全一致；每个 `.out` 也包含对应命令、期望退出码、错误码和实际退出码。W-08/W-09 夹具账本只有一条 `drawing.closed`，拒绝输出为 `E_SCOPE_FROZEN`。

- P3-2 已消除。当前图纸未引用 `DRW-0004`、`dispatch/A1-DRW-0004/report.md`、`ledger/current.jsonl` 或 seq267 作为证据，也未把并行会话改动冒充本图收据。图纸仅在确认块引用对应的 `capability_ref`，其性质是本图解冻授权。当前 `drawings/DRW-0011.md` SHA-256 为 `41d794626245ca659cd4fdc0dd0912ed2ccfc16f39188d2a7c7459e3d545170f`、大小 `48542` 字节，与被评对象一致。