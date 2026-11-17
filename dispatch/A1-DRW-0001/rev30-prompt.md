# A①-4b：DRW-0001 rev30 —— 修 rev29 的三处事实错误 + 重做评审（事故修复轮）

你是本仓施工 worker。上一轮（rev29）已经**越权注册**（账本 seq260）且自评审 r1/r2 都是 **fail**，
其中 r2 抓到「评审记录被预填 pass」。本轮我只授权你做**文本与证据的修正**，不改结构、不注册。
督导已写好 rev30 的解冻授权（`operator.override` seq262，`scope={drawing_id:"DRW-0001", revision:30}`）。
不 Git，不调 `ask_user_question`（卡住写 `blocked.md`）。

## 现状（事实，别推翻）

- `drawings/DRW-0001.md`：rev29、`codist/drawing@7`、钉 PRD rev33 / ARCH rev19；
  `drawing_hash=82aad9cf…`、md sha256=`9b35923f…`、194714 字节。**rev29 已在账本 seq260 注册**。
- 已有评审：`dispatch/A1-DRW-0001/codex-r1.md`（fail：1 P1「评审记录未落」+ 2 P2）、
  `codex-r2.md`（fail：P1「记录被预填 pass」；P2「材料哈希过期」「C-20 的 61 条需求与 PRD rev33 的 152 不符」；
  P3「新增 ledger→DRW-0014/T08 移交无说明」）。
- 真值：PRD-0001 rev33 = **152 REQ / 178 AC**；`py -m codist.milestones propose --prd prd/PRD-0001.md`
  的首行输出是 `PRD PRD-0001 rev33：152 条需求`（见 `run/dryrun/T03-C-28.out`）。

## 要修的五处（只改这些，别扩权）

1. **正文的计数**：`:54` 写「PRD-0001 rev33（`133accf1…`）：61 REQ / 80 AC」→ 改成 **152 REQ / 178 AC**。
2. **T03 的 X-07 / X-12 与 C-13 / C-20**：断言里的「当前 PRD rev11」「6 个里程碑覆盖 61 条需求」
   与现在的命令输出不符。以**命令实际输出**为准重写：rev33 + 152 条需求；若「覆盖 61 条」
   指的是 `docs/MILESTONES.draft.md` 的覆盖计数，写清「哪个文件、哪条命令、哪个数」，
   不要和 PRD 的 REQ 总数混用。改完必须真跑 C-13/C-20 并把输出贴进干跑。
3. **T03 的 C-28 步骤 `expect`**（`:3716` 附近）：现在写「输出含 rev33 与 61 条需求」→ 改成与命令输出一致（152）。
4. **`handover` 里的 `ledger → DRW-0014/T08`**（`:4009`）：先读 `dispatch/M4/A4/prompt.md` 与
   `drawings/DRW-0014.md` 的 T08，判断这条移交是否真发生过。真 → 保留并把这个文件写进依据；
   假 → 删掉。**不许凭猜保留**。
5. **`confirmation.at`**：现在是未来的 `2026-11-17T23:30:00+08:00`，改成你这稿实际写盘的时刻（+08:00）。

## 要重做的证据与评审

6. **重写 rev29 的评审记录** `reviews/DRW-0001.rev29.review.json`：按 r1/r2 的真实结论写
   `conclusion: "fail"`，`findings` 用 r1/r2 的条目（去掉只在「记录未落」时成立的那条 P1，
   但保留「预填 pass」「材料哈希过期」「61/152」），`exits` 记两次 codex 调用，`brief` 里写明
   「rev29 由施工会话越权注册；记录曾预填 pass，本轮据实改写」。这条是**纠错**，不是新评审。
7. **rev30 的干跑**：`dispatch/DRW-0001/dry-run.md` 追加 `## rev30 干跑`：只跑**受影响的步骤**
   （C-13、C-20、C-28，以及任何依赖 `plan --check`/`plan --write` 的步骤），逐条记 `cmd`/`exit`/输出摘要；
   结尾出现 `rev30` 与 `drawing_hash` 前 8 位。
8. **rev30 自评审**：`dispatch/A1-DRW-0001/rev30-review-task.md` → codex（`gpt-6-astra`/`high`/read-only，
   **不跑测试套件**）`-o dispatch/A1-DRW-0001/rev30-codex-r1.md -`；修到 **0 finding**
   （允许 `pass-with-notes`，notes 必须非阻断）。然后写 `reviews/DRW-0001.rev30.review.json`：
   `artifact.sha256`/`bytes_len` = rev30 md 文件字节、`pins` = rev33/rev19、
   **`materials` 里的 `dispatch/DRW-0001/dry-run.md` 哈希必须是最终落盘后的值**（先写完干跑再算），
   `coverage` = 全部 traces + 7 个 task id、`exits` 记真实调用。
9. **自检**：`py -m codist.drawing check --stage list drawings/DRW-0001.md` 只允许剩
   `E_PLACEHOLDER_MISSING`（评审记录落盘后消失）与两条已在正文说明的 `W_ORDER_DECLARED_ONLY`；
   再把整仓（含 `.git`）拷到 `%TEMP%` 副本跑 `--stage full`，**退出 0** 并把命令+退出码+输出尾部落
   `dispatch/A1-DRW-0001/run/rev30-full-copy.out`。

## 硬规矩

1. 只可写：`drawings/DRW-0001.md`、`dispatch/DRW-0001/dry-run.md`（只追加）、`dispatch/A1-DRW-0001/**`、
   `reviews/DRW-0001.rev29.review.json`（纠错）、`reviews/DRW-0001.rev30.review.json`。
   不碰其它图纸、`prd/`、`arch/`、`ledger/`、`docs/PROGRESS.md`、债务 JSON、别人的未跟踪文件。
2. **不注册、不写账本、不 Git、不跑 `plan --write`**；`--stage full` 只在 `%TEMP%` 副本。
3. **不改结构、不加删任务/步骤/交付物**：只改上面五处文本与两份评审记录；不许删既有断言。
4. 报告只在评审记录落盘后写（`report.md`，`STATUS: done`）。

## 回执

`report.md` + `receipt.md`：五处修的逐条 before/after、rev29 记录改写说明、rev30 的
`drawing_hash`/md sha256/bytelen、干跑步骤与输出、评审轮数与最终 findings、副本 full 的退出码、
明确「没注册 / 没 Git / 没碰账本 / 没跑 plan --write」。
