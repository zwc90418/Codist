`propose(repair)`：请将 `src/codist/ledger_view.py:325` 加入 T07 的授权修改范围。已复现：`codist init` 的空 `ledger/` 骨架被 `next` 正确判为 `prd` 阶段，但 `build_tier` 的 L1、L2 都因缺少 `current.jsonl` 拒绝，导致需求 worker 无法派发。建议沿用 `ledger_store.empty_skeleton`，只把合法空骨架视为零事件，真实损坏仍拒绝。

- **已验证**：C-01 按预期失败；C-02 至 C-06 分别退出 `0`，专项 7 项通过。夹具 L1 为 463 字节，禁止写集的新增、删除、修改均有定位和审计证据；ARCH 检查退出 `0`，有 8 条施工期告警。
- **真实 DSH**：确认入队后，worker 写入 `channel_deferred`，原因是 `terminal_state_unverifiable`；没有做收尾核查、没有写成功事件，账本未变。
- **尚未验收**：[R1](dispatch/DRW-0023/T07/review-r1.json) 为 `fail`（P1 6 条、P2 3 条）。按硬规矩停在授权边界，未写正式回执、未写 Git。授权后修复并复审，通过后再交回执。