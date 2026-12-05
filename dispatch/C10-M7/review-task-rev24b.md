# C10-M7 · ARCH rev24 修正复审

上轮 `codex-review-rev24.md` 判 block，点名撤回 `review_checks.py`、`drawing.py` 两项无交付物依据的额度。候选已重建：

- `dispatch/C10-M7/ARCH-0001.rev24.draft.md`
- `dispatch/C10-M7/ARCH-0001.rev24.baseline.json`
- `dispatch/C10-M7/rev24-meta.json`

请只复核上轮的两条 P1 是否已撤回，以及撤回后 marker / sha256 / meta 是否自洽；不要重新发散其余已核实项。

判定点：

1. 候选基线只剩五项 `approval`：`doctor` / `ledger_shapes` / `dispatch` / `ledger_core` / `closure`；`review_checks` 与 `drawing` 无新增 `approval`，`lines` 全部未变。
2. `rev24-meta.json` 的 `changes` 恰好五项，reason 与候选基线字节、父哈希、新哈希一致；draft marker 指向新哈希。
3. 机器块业务差异仍只有 revision / worker_config.status / current_state 一条；`arch_hash` 仍为 `712f2bf9…`。
4. 无其他文件/额度/判据改动。

结论落 `dispatch/C10-M7/codex-review-rev24b.md`，最后 `REVIEW: pass|block`。
