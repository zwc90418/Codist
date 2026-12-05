# 第二轮评审（对抗式）：pin 收敛的收尾细节

你是独立评审者。工作目录 `F:\codist`（仓库根）。上一轮（`dispatch/PIN-REV31/codex-r1.md`）
结论 pass-with-notes、0 条新增 p0/p1/p2。本轮**不要再复述上一轮的结论**，只做对抗式细节核对：
先把这份工作当成有问题的，看能不能找出 P0/P1/P2。找不到就明确写「零条」。

## 已发生的改动（供定位，不要重评大方向）

- `arch/ARCH-0001.md` rev16→rev17：只改 `revision`/`prd.rev`/`prd.hash`/`confirmation`。
- `reviews/ARCH-0001.rev17.placeholder.json`；ledger `arch.registered` seq234。
- `arch/impacts/PRD-0001.rev31__ARCH-0001.rev17.json`（level minor，保留旧 rev16 记录）。
- `docs/MILESTONES.draft.md` 只改 `prd` 与 `arch` 两个 pin；`reviews/MILESTONES.rev22.placeholder.json`；
  `milestones.confirmed` seq235；`docs/plan.milestones.json`、`docs/PROGRESS.md` 由 CLI 重生成。
- 全量套件：2530 tests / 2 failures，仅
  `tests.test_contract_e2e.EightEntrypointsE2ETest.test_each_entrypoint_exits_zero` 与
  `test_first_line_matches_entrypoint`，原因都是 DRW-0016 rev3 仍钉 PRD rev30（预期保留，下一轮 drw rev4）。

## 请逐项对抗核对（每项给结论 + 证据文件:行号）

1. **占位口径**：`reviews/ARCH-0001.rev17.placeholder.json` 的 `artifact.hash` 是否真等于
   `arch_schema.content_digest`（去掉 confirmation 后的块 hash）？`reviews/MILESTONES.rev22.placeholder.json`
   的 hash 是否等于 `content_hash(milestones.plan_document(block))`（**不是**原始机器块的 hash）？
   两个占位的 `prompt` 是否逐字节等于 `review_placeholder.PROMPT_TEMPLATE` 渲染结果、`created_by` 合法、
   `target_milestone` 是否指向合理里程碑？
2. **rev22 的来历**：MILESTONES 机器块里没有 `revision` 字段，`rev22` 来自
   `milestones.next_rev(账本)`（已有确认事件最大 rev + 1）。核对 `milestones.confirmed` seq235 的
   `object.rev` 是否 = 22，且与前一条确认事件衔接正确。
3. **影响面记录**：`evidence.diff` 是否真能由 rev16→rev17 正文重算（`diff_sha256` 自洽）；
   `affected` 是否等于/不低于 `PRD-0001.rev31__ARCH-0001.rev16.json` 的集合与
   `py -m codist.impact prd-candidates prd/PRD-0001.md` 的下界；`verified_content` 是否该为 true；
   `level=minor` 是否站得住（diff 为空、无模块增删换层）。
4. **PROGRESS 派生物**：`git diff -- docs/PROGRESS.md` 里除了 pin 与 PRD rev31 文案（REQ-127/REQ-130 正文）
   之外，还有一处删掉了重复的 `| DRW-0016 | M6 | rev3 | … |` 行。核对这是「生成器的确定性去重」
   而不是手工改派生物（可用 `py -m codist.plan --check`、或直接调 `codist.plan` 的派生函数）；
   若认为这是本轮不该出现的差异，给出判级。
5. **ARCH 的 `title`**：rev17 的 title 仍写「（rev15：跟随 PRD rev29 重钉，…）」，与
   `revision=17` / `prd.rev=31` 不一致（rev16 时也没改）。核对：这是否会影响任何机器判据
   （`arch check`/`milestones check`/评审门/快照 hash）？如果只是人读残留，判级给 p3 并说明理由；
   如果有任何一个机器门会因此判错，升到 p1 并给最小修法。
6. **账本事件形状**：seq234 `arch.registered` 与 seq235 `milestones.confirmed` 的 payload 是否满足
   `ledger verify --schema` 与 `ledger verify --full`（只读命令可跑）；有没有把不属于本轮的内容写进事件。
7. **越权核对**：本轮声称没写 `prd/`、`drawings/`、`src/codist/`、`tests/`。用
   `git status --porcelain` + `git diff --stat` 核对（`dispatch/`、`reviews/`、`arch/`、`docs/`、
   `ledger/` 是本轮允许写的）。`tests/` 下若一个字面量都没改，请确认「13 条 pin 断言转绿」是
   真转绿而不是断言被改松（对照 `git diff -- tests/` 为空）。

## 边界

- **不要运行全量测试套件**（会挂死）。只读命令（`py -m codist.* check/status/verify`、`git diff`、
  `git show`）可以跑；`plan --check` 若因只读沙箱打不开 `ledger/.lock`，改用直接调用
  `codist.plan` 的派生函数比对，并说明。
- 不要改任何文件、不要写账本、不要 git 提交。
- 判级：p0/p1 阻塞，p2 收口债，p3 只记录。**本轮要求新增 p0/p1/p2 清零**；p3 可以留。

## 产出

结果写进 `dispatch/PIN-REV31/codex-r2.md`（沙箱若不允许写，就像上轮一样把全文作为最终回复输出，
并在回复里说明「未落盘」）：

```json
{"conclusion": "pass | pass-with-notes | fail",
 "summary": "一句话",
 "issues": [{"id": "R2-01", "severity": "p0|p1|p2|p3", "target": "文件:行号", "note": "问题 + 证据 + 最小修法"}]}
```

结束回一句：结论 + 新增 p0/p1/p2 计数。
