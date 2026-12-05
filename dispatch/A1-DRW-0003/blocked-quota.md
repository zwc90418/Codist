# BLOCKED：DRW-0003 rev17 自评审通道额度耗尽

**状态**：施工主体已完成，**独立评审未发生**，因此没有 `reviews/DRW-0003.rev17.review.json`、
没有 `report.md` / `receipt.md`（按“报告只在评审落盘后写”），也没有注册。

## 卡点（可执行下一步）

`codex exec -m gpt-6-astra -c model_reasoning_effort=high` 被评审通道拒绝：

```
403 Forbidden: Not enough quota to pre-consume for this request:
¥0.013054 remaining, ¥0.020882 required
url: https://xxapi.info/v1/responses
```

已用三份不同长度的提示各试一次（完整版、压缩版、最小版），额度需求从
¥0.023062 降到 ¥0.020882，仍高于剩余 ¥0.013054；不是提示词写坏，是账户额度不足。
`gpt-6-astra` / `high` 是任务书钉死的评审通道，不能用更便宜模型静默替代。

**下一步**：给评审通道补额度（至少再 ¥0.01），然后原样重跑：

```
codex exec --skip-git-repo-check -m gpt-6-astra -c model_reasoning_effort=high -s read-only -C F:\codist -o dispatch/A1-DRW-0003/codex-r1.md - < dispatch/A1-DRW-0003/review-task-r1.md
```

评审到 0 finding（或 pass-with-notes）后，按任务书写 `reviews/DRW-0003.rev17.review.json` 并收口。

## 已完成并落盘的部分

- `drawings/DRW-0003.md`：`codist/drawing@7`、rev17，重钉 PRD rev33（`133accf1…`）与
  ARCH rev19（`9377c816…`），`confirmation` 已按 A①-6 授权落盘（`drawing_hash=fdfe111f…`）。
- F-01…F-08 逐条真修；`@7` 迁移后 `check --stage list` 只剩 `E_PLACEHOLDER_MISSING`
  （评审记录未落盘，预期）。
- `dispatch/DRW-0003/dry-run.md`：追加 `## rev17 干跑` 与补记，24 步逐条 cmd/exit/摘要；
  23 步真仓 exit=0（T05/C-01 在外部测试修正后复跑 56 条 OK）；`T07/C-04` 的 red 见下。
- `dispatch/A1-DRW-0003/run/dryrun/*.out` + `summary.json`：逐命令原始输出。

## 另外两个外部缺口（不属本图写边界）

1. **DRW-0001 工作树漂移**：主 md 在施工期间被并发改成 rev29 草稿（未注册，账本仍 rev28），
   `drawings/archive/` 缺 rev28 快照。本图 EP-03 因此重钉已注册且快照可核的 rev25，
   并在正文写明；不是本图改坏，也不越界改 DRW-0001。
   **并发写者还在 19:40:42 把 `drawings/DRW-0003.md` 回滚成 rev16**；本图已从 rev16 用
   `dispatch/A1-DRW-0003/tools/apply_rev17.py` 重新生成 rev17 并在 19:45:36 重签。
   若再被回滚，按同样两步重建：`apply_rev17.py drawings/DRW-0003.md drawings/DRW-0003.md`
   再 `set_confirmation.py drawings/DRW-0003.md <now>`；`drawing_hash` 应仍是 `fdfe111f…`。
2. **全量套件不绿**：`unittest discover -s tests -t .` 跑 3018 条，`failures=62 errors=5`，
   集中在并发的 `DRW-0001` rev29 草稿、`OWNERS.json`/handover 表漂移与其它图纸的收口链；
   本图没有改 `src/`、`tests/`、`OWNERS.json` 或别的图纸。T05/C-01 曾是同一 rev29 `do`
   字段的受害者，外部 worker 在 19:43:36 修正 `tests/test_contract_checklist.py` 后已复跑绿。
   另：该次全量套件运行触发了 `docs/PROGRESS.md` 的 `--write` 测试（测试隔离缺陷），
   该生成物被重写；不是本图主动写，未用 Git 回滚（不 Git）。

## 边界声明

- 没有注册（`--stage full` 只在 `%TEMP%` 副本；本仓未跑）。
- 没有 Git 写操作。
- 没有写账本（账本仍 `last_seq=259`）。
- 只写了：`drawings/DRW-0003.md`、`dispatch/DRW-0003/dry-run.md`（追加）、
  `dispatch/A1-DRW-0003/**`；未写 `prd/`、`arch/`、`ledger/`、`tests/`、债务 JSON、别人的未跟踪文件。
