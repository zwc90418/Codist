# C9-A 第 3 轮：把冻结快照的两处镜像改成 393

全量套件只剩两项红，都在 `tests/test_code_capability_trace.py`，成因是同一件：基线加了 2 条 `--now` 后，文件里两处"镜像"没跟上。改这两处，别动别的。

## 改动

1. `docs/capability-baseline.json` 顶层 `"ratchet": {"total": 391}` → `{"total": 393}`。
   - 依据：`BaselineMatchesEnumerationTest.test_every_baseline_item_has_owner_due_and_claimed_by` 断言 `data["ratchet"]["total"] == len(data["items"])`；`items` 现在 393。
2. `tests/test_code_capability_trace.py` 的 `FROZEN_BASELINE_DIGEST`：
   旧值 `715e76d559004bbbb91efd11dc32e7a9145c8a0feee86f9556868ba0a65fc222`
   → 新值 `447a39bde74b24a1c62620fd9c71c78053184e5595ee6a5a38a9dd5da0aa2ffb`
   - 这是 `content_hash(data["items"])` 的重算值（我已复算）。**不要**改 `test_baseline_is_frozen_snapshot` 的逻辑：注入一条假能力仍必须使摘要不等，该断言不是要放宽的对象。
   - 在常量上方的注释里补一句 C8-C 的追加来源（沿用现有注释风格）。

## 自检

- `python -m unittest tests.test_code_capability_trace tests.test_capability_claim_binding -v`，全绿。
- 证据存 `dispatch/C9-A/run/15-trace-before.out`、`15-trace-after.out`。
- `git diff --stat` 只应出现这两个文件。

## 收尾

- 写 `dispatch/C9-A/review-task-r3.md`（两处镜像改动 + 为什么不是放宽冻结快照），复审输出 `dispatch/C9-A/codex-r3.md`。嵌套 `codex exec` 在你这边会被拒（os error 5），**被拒就停**，别重试超过两次，把命令记在 `blocked.md` 里等督导外层跑。
- 然后写 `report.md`：四条根因、三轮改动、证据路径、`git diff --stat`，末尾 `STATUS: done` 或 `blocked`。
