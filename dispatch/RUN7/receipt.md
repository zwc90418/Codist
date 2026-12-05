# RUN7 收据（阶段 4：DRW-0001）

工作区：`E:\codist_run7`。所有命令先 `cd E:\codist_run7`；最后一条门禁命令退出码 0。

## 1. 门禁证据（7 次调用 / 1 次非零）

| # | 命令 | 退出码 | 摘要 |
|---|---|---|---|
| 1 | `.\plugins\codist\bin\codist.cmd drawing check drawings/DRW-0001.md --stage list`（rev1 首稿） | 2 | `E_STEP_INTENT 6`、`E_DONE_WHEN_NO_FAIL 7`、`E_STEP_CONSUMES_BEFORE_PRODUCE 26`、`W_ARTIFACT_UNUSED_EXEMPT 1`；原始输出被后续同名重定向覆盖，未单独留存 |
| 2 | 同上（rev1 修正后） | 0 | 仅 `W_ARTIFACT_UNUSED_EXEMPT 1`；`run\_list.out.txt` |
| 3 | `.\plugins\codist\bin\codist.cmd drawing check drawings/DRW-0001.md`（rev1） | 0 | 注册 DRW-0001 rev1，`drawing_hash=5e8d6a8d…`，账本 seq 5；`run\_full.out.txt` |
| 4 | `... --stage list`（rev2） | 0 | 仅 `W_ARTIFACT_UNUSED_EXEMPT 1`；`run\_list2.out.txt` |
| 5 | `...`（rev2） | 0 | 注册 rev2，`be9d68e0…`，seq 6；`run\_full2.out.txt` |
| 6 | `... --stage list`（rev3） | 0 | 仅 `W_ARTIFACT_UNUSED_EXEMPT 1`；`run\_list3.out.txt` |
| 7 | `...`（rev3） | 0 | 注册 rev3，`fcf90ee7…`，seq 7；`run\_full3.out.txt` |

补充：`py -3 -m codist next`（只读）退出 0，阶段 `dispatch`，建议 `DRW-0001/T01`，阻塞原因是缺 `task.completed/task.accepted`。本轮不派工。

## 2. 自评审证据

| 轮 | 命令 | 退出码 | 结论 |
|---|---|---|---|
| r1 | `Get-Content F:\codist\dispatch\RUN7\review-task-r1.md -Raw -Encoding UTF8 \| codex exec -m gpt-6-astra -c model_reasoning_effort="high" -s read-only --skip-git-repo-check -C E:\codist_run7 -o F:\codist\dispatch\RUN7\codex-r1.md -` | 0 | `fail`；图纸 P0/P1/P2=0/3/5 |
| r2 | 同上，读 `review-task-r2.md`，输出 `codex-r2.md` | 0 | `fail`；图纸 0/2/4；撤回 P2-04 |
| r3 | 同上，读 `review-task-r3.md`，输出 `codex-r3.md` | 0 | `pass-with-notes`；图纸/文档 0/0/1，tool/skill 合同 0/1/3 |

说明：派工给的原始 codex 命令在非 git 目录报 `Not inside a trusted directory`，补 `--skip-git-repo-check` 后执行；语义未变。r3 指出的“10 个夹具 / rev2 残留”已在 r3 后修正（不改图纸），图纸/文档最终 0/0/0。

## 3. 改动清单

作者写入/修改：

- `E:\codist_run7\drawings\DRW-0001.md`（rev3 正文与机器块；rev1/rev2 为历史版本）
- `E:\codist_run7\run\gates.log`（追加 7 条 `DRAWING_CHECK_ANNOTATION`；未改 wrapper 原行）
- `E:\codist_run7\docs\progress.md`（总览改 rev3；RUN7 段；§3–§6 标注为 run5 前历史快照）
- `E:\codist_run7\dispatch\DRW-0001\dry-run.md`（作者只读核对，绑定 rev3 hash；不是独立干跑）
- `E:\codist_run7\reviews\DRW-0001.rev1.placeholder.json`、`rev2`、`rev3`（用 `codist.review_placeholder.write_placeholder` 生成）
- `E:\codist_run7\run\_list.out.txt`、`_list2.out.txt`、`_list3.out.txt`、`_full.out.txt`、`_full2.out.txt`、`_full3.out.txt`（原始输出捕获）
- `E:\codist_run7\run\_build_drawing.py`（临时生成器，保留以便复现）

工具写入（未手改）：

- `E:\codist_run7\drawings\DRW-0001.rev1.json`、`rev2.json`、`rev3.json`、`drawings\REGISTRY.json`
- `E:\codist_run7\ledger\current.jsonl`（seq 5/6/7 的 `drawing.validated`，由 `codist drawing check` 写入）
- `E:\codist_run7\OWNERS.json` 未变（没有 `declarations.owners`）；`prd/`、`arch/` 未改

## 4. 未能证明的事项

- 没有写 `src/`、`tests/` 或任何实现/测试；没有执行任何 `{python} -m unittest` 证据命令；26 个 case 全部是未来收口判据，本轮没有声称它们已执行。
- `@7` 的 red 是计划收据（先写测试、未实现时整类 AssertionError），不是已执行的失败收据。
- 13 条 wiring negative 未执行；`error_code` 统一为 `E_FIELD_MISSING`，不能证明账本实际返回该码。真实账本码（`E_CAPABILITY`/`E_HEAD_MISMATCH`/`E_SEGMENT_TAMPERED`）不在 `DRAWING_CODES` 闭集，属于 tool/skill 合同缺陷（r3 外部 P1）。
- 独立无上下文干跑、独立人工终审尚未发生；`reviews/DRW-0001.rev3.placeholder.json` 是占位债务，不代表评审通过或具备开工条件。
- rev1 首次失败（exit 2）的原始输出未单独留存，只剩 `run\gates.log` 的补注与 `docs\progress.md` 的错误计数；无法逐条复核当时的 40 行诊断。
- `docs\progress.md` 头部写“生成物不要手改”，但本仓小写 `docs/progress.md` 没有对应生成命令（`codist plan --write` 写的是大写 `docs/PROGRESS.md`）；本轮按派工要求手工更新总览并明确把 §3–§6 标为历史快照。
- r2 的 P2-04（保留 CLI invoke、让 red 匹配 e2e）经只读变体实测会被 `E_E2E_MISMATCH` 拒绝；r3 已撤回该建议。
