# 自评审任务：PRD-REV31 fix-r1 评审记录 status 对齐

你是独立只读评审者。请审核本轮 fix-only 改动是否只修了“记录把评审者 `status: open` 写成 `resolved`”这一处失真，且没有扩范围。

## 只读约束

- **不要运行任何测试套件**（`unittest`、`pytest`、`discover` 等）；测试由施工 worker 跑，评审只读代码与数据。
- 不要写文件、不要 `git add/commit/checkout/reset`。
- 可以读取文件、运行只读的 `git diff` / `py -c` JSON 检查 / `py -B` 语法解析。

## 工作区基线（避免误判）

工作区里已有的 `dispatch/DRW-0016/dry-run.md`、`drawings/DRW-0016.md` 及其它 `dispatch/DRW-0016/`、`dispatch/M6/`、`dispatch/RUN7/` 未提交改动，是**另一施工轮遗留**，不属于本轮 fix-r1。请只把下面两个文件的 diff 算作本轮改动：

```bat
git diff -- reviews/PRD-0001.rev31.review.json dispatch/PRD-REV31/build_review_record.py
```

`dispatch/PRD-REV31/fix-r1/` 下未跟踪的报告、收据、评审输出是本轮证据，不是代码改动。

## 背景事实

本轮 rev31 正式评审记录是：

- `reviews/PRD-0001.rev31.review.json`
- 由 `dispatch/PRD-REV31/build_review_record.py` 从 `dispatch/PRD-REV31/codex-r1.md` 的机读块生成。
- `codex-r1.md` 的 `prior_issue_dispositions` 对 `RV-11`、`RV-12` 明确给出 `status: "open"`（主体措辞已解决，但原问题还包含 AC-152 账本权限成对验收 / AC-155 brief 超限反例，属既有覆盖债）。
- 修复前记录把这两条写成 `status: "resolved"`，只把剩余部分挂在 `residuals`，导致按 status 聚合会读成“全部解决”。

本轮要求只做四件事：

1. 记录里 `RV-11`、`RV-12` 的 `status` 改为 `open`，补 `reviewer_status: "open"`，`note` 明确为“主体措辞已解决，剩余部分见 `residuals[RV-11-residual]` / `[RV-12-residual]`”，不删原残债。
2. `residuals` 追加 `RV-17`：`severity=p2`、`target=/process/review-record-transcription`、`owner=supervisor`、`due=M6 收口前`，`why_not_this_round` 写清转写失真、本轮改正、脚本默认透传、后续逐条核对。
3. 转换脚本默认透传评审者 status，不再自行把“措辞已解决”推成 `resolved`；若显式写 `resolved`，必须 `--mark-resolved <id>=<理由>` 并留下理由。
4. 只改这两类文件；不碰 `prd/`、`drawings/`、`src/`、`tests/`、`ledger/`、`arch/`、`reviews/REVIEW-DEBT.json`，不提交 Git。

## 必查项（逐条给结论）

### A. 记录与评审者机读块逐条一致

1. 从 `dispatch/PRD-REV31/codex-r1.md` 抽出 `prior_issue_dispositions`，与 `reviews/PRD-0001.rev31.review.json` 的 `issues[]` 对照：
   - RV-11、RV-12 的 `status` 是否都是 `open`？
   - 是否都带 `reviewer_status: "open"`？
   - `note` 是否保留“主体措辞已解决”且明确指向对应 `residuals[...]`？
2. `residuals` 是否仍有原有 6 条（RV-13/14/15/16、RV-11-residual、RV-12-residual）且内容未被改写？是否追加了且仅追加了 `RV-17`？RV-17 的五个字段是否符合要求？
3. 计数是否自洽且不与评审者机读块冲突：
   - `review.severity_counts` 是否只计本轮新增 issues（应为 0/0/0）？
   - `review.new_open_p2_count` 是否为 0，且有 `new_open_p2_basis` 说明 RV-17 是 residual 过程债而非新增 issue？
   - `review.inherited_open_debt_count` / `inherited_open_debt_ids` 是否对应 RV-11…RV-16 六条继承 open（而不是把 RV-17 算进去）？
   - `review.all_issue_counts` 的 p1=10、p2=6 是否与实际 issues 数组一致？
   - `review.summary` 是否不再声称 RV-11/RV-12 已 resolved？

### B. 没有顺手改别的条目

4. 用 `git diff -- reviews/PRD-0001.rev31.review.json` 检查：
   - RV-01…RV-10、RV-13…RV-16 的 issue 条目是否完全未动（status/note/owner/due 等）？
   - 原有 6 条 residuals 是否完全未动？
   - 除 status/reviewer_status/note、RV-17、以及为保持计数自洽的 review 元字段外，是否还有别的改动？
5. 用 `git status --short` 和 `git diff --name-only` 检查是否只改了允许的两类文件；有没有意外触碰 `prd/`、`drawings/`、`src/`、`tests/`、`ledger/`、`arch/`、`reviews/REVIEW-DEBT.json` 或产生 Git 提交？

### C. 脚本“默认透传”是否真的不会再推成 resolved

6. 读 `dispatch/PRD-REV31/build_review_record.py`：
   - 是否从 `codex["prior_issue_dispositions"]` 读取 status，缺条目/非法 status 是否报错而不是猜？
   - 是否还存在任何“措辞已解决 → resolved”的硬编码路径？
   - 默认 `main([])` 是否会让 RV-11/RV-12 保持 `open`？
   - 只有在显式 `--mark-resolved RV-ID=理由` 时才写 `resolved`？理由是否非空、是否写入 `status_override.reason`？对评审者已给 `resolved` 的条目再传 override 是否拒绝？
   - 脚本是否没有新增测试文件、没有改 `src/`？

### D. 可能的 P0/P1/P2

7. 重点判断：改后的记录是否仍可能让“按 status 聚合”的读者读成“全部解决”？还有没有其他字段与 `codex-r1.md` 的 `status: open` 矛盾？
8. 有没有把“主体措辞已解决”与“覆盖债已清”混为一谈？RV-17 的 `why_not_this_round` 是否把“本轮记录转写失真、本轮改正、脚本默认透传、后续逐条核对”四层意思写清？

## 复审补充（r1 之后）

r1 指出转换脚本两处 P2，已修：

1. 脚本默认不再给 RV-13…RV-16 添加 `reviewer_status`，只在 RV-11/RV-12（以及显式 override 的条目）上保留该字段；默认 `main([])` 生成结果应与当前正式记录一致（除 `review.at` / `blind_extraction.at` 时间戳外）。
2. `--mark-resolved` 后，`review.summary`、`inherited_open_debt_basis`、`all_issue_counts_basis` 按最终 status 生成，并明确区分“评审者原为 open”与“显式改为 resolved（理由见 status_override.reason）”；不再固定声称 open。

请重点复核这两处是否真的修好，以及修复是否引入新的 P0/P1/P2。

## 输出格式

请直接输出：

- **结论**：`pass` / `pass-with-notes` / `fail`
- **P0/P1/P2/P3 清单**：每条给 `file:line`、问题、建议修法；没有就写“无”。
- **A/B/C 三项逐条核对结果**：用简短列表回答上面的编号问题。
- **计数核对**：列出你实际数到的 issues/residuals/状态计数。
- **未证明事项**：例如你没有运行测试套件、没有验证转换脚本对真实仓库的写盘行为等。

不要修改任何文件。
