STATUS: done

C3C-4 仅修独立复评 r1 的 F01–F05，逐项证据见 `receipt.md`。旧签字移至 `superseded-r1/confirm-signed.md`、`superseded-r1/sign-state.json`，原签字稿和绑定证据一并归档。当前 rev3 未签、未注册；账本最新 `DRW-0014` 注册仍为 rev2（seq274）。

## 命令与退出码

| 命令 | 退出码 | 实际结果 / 证据 |
|---|---:|---|
| `python dispatch/A1-DRW-0014-rev3/run/build_rev3.py` | 0 | 重建未签稿；`run/08-build-rev3.out` |
| `python dispatch/A1-DRW-0014-rev3/run/run_steps.py --pending T08-C-11` | 0 | 51 步：50 通过，0 失败，1 pending；`run/09-run-steps.out`、`run/dryrun/summary.json` |
| `python dispatch/A1-DRW-0014-rev3/run/run_negatives.py` | 0 | 35 条 wiring 观察码及退出码全部匹配；`run/10-run-negatives.out`、`run/negatives/summary.json` |
| `python -m codist.drawing check --stage list drawings/DRW-0014.md` | 2 | 仅 `E_PLACEHOLDER_MISSING`；`run/01-check-list.out` |
| `python -m unittest tests.drw0014_rev3_probes` | 0 | 14 项通过；`run/07-rev3-probes.out` |
| `python -m unittest tests.test_arch_rollback tests.test_impact_matrix tests.test_milestone_hold tests.test_arch_impact tests.test_review_placeholder` | 0 | 79 项通过；`run/02-target-tests.out` |
| `python -m codist.arch rebuild --dry-run`（W-15、W-18 各一次） | 0、0 | 只读，真实索引 SHA-256 不变；`run/dryrun/W-15-e2e.out`、`run/dryrun/W-18-e2e.out` |
| `python -m codist.plan --stdout` / `python -m codist.plan --check`（真实根，注册前） | 0 / 2 | `E_PROGRESS_STALE`；仅 M4 与 DRW-0014 两行变化，与基线逐字节一致。`run/04-plan-diff.out`、`run/r1-plan-check.out` |

## 未签稿标识

- `drawing_hash`：`9621d1583306a42dc6062844d7d2441494642538d8868c8c6aa8e0efa0b0b3d6`
- Markdown SHA-256：`14490d2dadf753e08101dec354807bf51fd118f8db0c31f5313fd72ed6aba48a`；**130310 字节**；**35 条 wiring**。
- 干跑摘要 SHA-256：`f42437feb3a661d86c6588f3588d454da95ec3a81d6f96058c5d15174ac9cfe8`。
- 负例摘要 SHA-256：`9901b074e43f9ad24c63fa89d59f72f48af847c20110c877f0ad9f083a338761`。

## 尚未验证

- **T08-C-11**：实际 exit 2、预期 exit 0、`ok: false`；仅 `E_PLACEHOLDER_MISSING`，按 `review-not-landed` 保留 pending。评审落盘后由督导复跑并记 `run/06-post-review-check.out`。
- **真实根 plan**：只核验了注册前红灯和精确两行差异；注册后由督导复跑 `plan --check` 并记 `post-register.md`。临时根的通过不算真实根通过。

未签字、未正式注册、未发起评审、未跑全量套件、无 Git 写操作。`ledger/`、`prd/`、`arch/`、`reviews/`、`docs/PROGRESS.md` 共 215 个文件的路径和 SHA-256 前后完全一致，基线见 `run/r1-protected-before.txt`。
