> 历史记录：codex 配额已于 2026-11-17 恢复，任务已继续并完成；最终状态见 report.md（STATUS: done）。

# STATUS: blocked

## 卡在哪

第 5 步「自评审」的 codex 只读评审被**账户配额 403** 挡住，无法产出 `codex-r1.md`，
因此无法写 `reviews/DRW-0002.rev26.review.json`，也无法按合同写 `report.md`。
这不是图纸/需求/架构问题，是评审通道的余额问题。

## 证据（原始错误）

两条命令都按合同从 stdin 传提示：

```
Get-Content dispatch/A1-DRW-0002/review-task-r1.md -Raw -Encoding UTF8 |
  codex exec --skip-git-repo-check -m gpt-6-astra -c model_reasoning_effort=high `
    -s read-only -C F:\codist -o dispatch/A1-DRW-0002/codex-r1.md -
```

```
ERROR: unexpected status 403 Forbidden: Not enough quota to pre-consume for this request:
¥0.082010 remaining, ¥0.089694 required
(request id: 202611171136263237347628268d9d6VYhmQFM0)
```

缩短提示后重试：

```
Get-Content dispatch/A1-DRW-0002/review-task-r1-short.md -Raw -Encoding UTF8 |
  codex exec ... -o dispatch/A1-DRW-0002/codex-r1b.md -
```

```
ERROR: unexpected status 403 Forbidden: Not enough quota to pre-consume for this request:
¥0.046438 remaining, ¥0.051168 required
(request id: 202611171137044646833018268d9d66UyVJTA5)
```

两次都在 `Reconnecting... 1/5 … 5/5` 后失败；`codex-r1.md` 与 `codex-r1b.md` 都未生成。
控制台日志：`dispatch/A1-DRW-0002/codex-r1.console.log`、`codex-r1b.console.log`。

按 `dispatch/HANDOFF-2026-11-04.md` 的既有约定：**codex 403/超时写 blocked**，不重试到
余额耗尽。第二次重试已经把余额从 ¥0.082 降到 ¥0.046，未再重试。

## 已完成、可复核的部分

`drawings/DRW-0002.md` 已经是 rev26 / `codist/drawing@7`：

- 6 条 findings 已逐条真修：
  - F-01：T07 C-05、T12 C-01 及 8 条 CLI 负例步骤改成
    `内层 CLI 2>&1 | python -c "断言 stdout 首行 E_*"`；T07 X-05/T12 X-01 同步。
  - F-02：T10 C-16 改成 `unittest -v` 管道 + 外层断言（两个目标用例 ok、无 skipped）。
  - F-03：T10 traces 补 `REQ-49`/`AC-65`，D-03 的 `req_refs` 补 `REQ-49`。
  - F-04：T10 C-01 改 `tests.test_plan`、C-18/C-19 进表、任务概览改十二个任务、
    T01 表行与机器块对齐。
  - F-05：T12 must_not 改成「不得让夹具自带 PRD/账本副本」；D-01/X-01 承认 M6
    已收口走冻结分支。
  - F-06：ownership/scope_drift/prd_revision=`service`、sources=`cli`，layers 补 service。
- `@7` 的 376 条已在**稳定树副本**里清零：把本图的 `drawings/DRW-0002.md` 与
  `dispatch/DRW-0002/dry-run.md` 放进 DRW-0001 仍是 rev28 的副本后，
  `check --stage list` 只剩 **1 条** `E_PLACEHOLDER_MISSING`（评审记录还没写）；
  dry-run/来源/步骤/交付物/接线都已过。
- 86 步全部有 `do`/`intent`/`expect`；66 个交付物全部有
  `infrastructure{owner,reason}`；22+2 条 wiring 负例全部绑 `error_code`；
  EP-10（EP-09 的逐字重复）已删，EP-09/EP-11 各补一条到
  `ledger_core#envelope_report` 的出边。
- 重钉：PRD rev33 `133accf1…`、ARCH rev19 `9377c816…`；当前
  `drawing_hash = 1376eebda80dc2a91d391c7caf75316b7d72ef3227f8c890df3fd7a33b3af84b`。
- 干跑已开始但未完成：`dispatch/DRW-0002/dry-run.md` 有 `## rev26 干跑` 头，
  `dispatch/A1-DRW-0002/run/dryrun/` 有 T01 的前 8 步结果；`unittest discover`
  被中断，T02–T12 未跑。

## 另一个必须先处理的外部状态

**`drawings/DRW-0001.md` 在 19:27 被另一个会话改成了 rev29（`@7`），但 rev29 还没注册**
（`drawings/REGISTRY.json` 里 DRW-0001 最大仍是 rev28）。因此真仓库当前对本图报：

- 11 条 `E_OWNER_UNKNOWN`：T02 的 `OWNERS` 条目指向 `DRW-0001/T01…T06`，而
  `ownership._latest_blocks` 只认“工作稿 revision = registry 最新且 hash 相符”的块，
  rev29 未注册 → DRW-0001 被跳过；
- 1 条 `E_ENTRY_REF_RESOLUTION`：EP-09 引用 DRW-0001 rev28/EP-04，可信 view 读不到
  原图 schema（rev29 工作稿与 rev28 产物不一致）。

把本图放进一个 **DRW-0001 仍是 rev28 的稳定副本**（`%TEMP%\codist-drw002-p1`）后，
`check --stage list` 只剩上面两条预期项（dry-run/placeholder）。所以这 12 条是
**并发改图的外部状态**，不是本图能修的；需要督导先注册 DRW-0001 rev29（或让它回到
rev28），再复跑本图。注册 DRW-0001 rev29 后，EP-09 的 `ref.revision` 也应从 28 升到
29（与 rev25 段同一个“ref 落后”口径），否则仍会读不到 schema。

## 督导接手的最小步骤

1. 给 codex 账户补足配额（或换一个同合同的评审通道），复跑：
   `Get-Content dispatch/A1-DRW-0002/review-task-r1.md -Raw -Encoding UTF8 | codex exec --skip-git-repo-check -m gpt-6-astra -c model_reasoning_effort=high -s read-only -C F:\codist -o dispatch/A1-DRW-0002/codex-r1.md -`
2. 先注册 DRW-0001 rev29（或恢复 rev28）；确认 `drawings/REGISTRY.json` 的
   DRW-0001 最新版与工作稿一致。
3. 在 `%TEMP%` 副本里先 `py -m codist.plan --write` 再跑 86 步与
   `drawing check --stage full`（真仓库当前 `docs/PROGRESS.md` 因账本 257–259 条
   `operator.override` 而 stale；轮内一度跑过 `plan --write`，已从 19:16 的副本
   按字节恢复：sha256 `AD08D321E6386AACBA99C587CF7C8D8A2488591D637F4995F5A19824C9FF5388`）。
4. 按 codex 结论修完、写 `reviews/DRW-0002.rev26.review.json`，再复跑
   `--stage list`、副本 full、全量套件。

## 合规声明

- **没有注册**：真仓库没有跑 `drawing check --stage full`，没有写 `drawings/DRW-0002.rev26.json`。
- **没有写账本**：本轮没有 append 任何事件；账本 257–259 是并发会话的。
- **没有 Git**：没有执行任何 git 命令。
- 唯一一次越界写是排障时跑了 `plan --write` 写 `docs/PROGRESS.md`；已按 19:16 副本
  的字节恢复（hash 与 mtime 4:44:42 均已核对），未净改动。
- 已写范围：`drawings/DRW-0002.md`、`dispatch/DRW-0002/dry-run.md`（追加）、
  `dispatch/A1-DRW-0002/**`；未写 `reviews/DRW-0002.rev26.review.json`。
