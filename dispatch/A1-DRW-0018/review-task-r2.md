# 复审任务 r2：DRW-0018 rev4（只核 r1 两条 P2 的修复，只读）

## 只读边界

- 只读 `F:\codist`；**不要**运行测试套件、`drawing check`、`review check` 或任何写盘命令。
- 结论给到 `file:line`，逐条 `P0/P1/P2/P3` 与 `可收/不可收`。

## 背景

- r1 结论 `dispatch/A1-DRW-0018/codex-r1.md`：P0=0 P1=0 P2=2 P3=0，判 `changes-requested`。
- 被评对象已更新：`drawings/DRW-0018.md` rev4，当前 `confirmation.drawing_hash` 前 8 位 `98fcdcac`。
- rev3 快照：`drawings/DRW-0018.rev3.json`；rev3 补审：`reviews/DRW-0018.rev3.review.json`。
- 干跑：`dispatch/DRW-0018/dry-run.md` 的 `## rev4 干跑`；逐步原始结果 `dispatch/A1-DRW-0018/run/steps.json`；
  隔离副本 full 输出 `dispatch/A1-DRW-0018/run/04-full-copy.out`。

## 本轮只判两件事

### A. r1 P2-1（W-02 接线证据）是否闭环

- W-02 的 `e2e` 现在绑定 `dispatch/A1-DRW-0018/run/test_entry_w02.py`；该探针在
  `tests.test_m5b_checks._clean_at7_root` 建出的临时仓库上调用 `drawing.check_file(stage="full")`，
  正例 0 finding，反例新增一步引用无 `created` 覆盖的测试文件并断言 `E_CREATED_COVERAGE`。
- 请核对：
  1. 探针是否真的走 `drawing.check_file`（声明入口），而不是直接调 `check_created_coverage`？
  2. 反例断言是否真的钉在入口返回的 finding 上（`/tasks/0/steps/2/run/cmd`）？
  3. 若把 `run_checks` 里的 `check_created_coverage` 调用断开，反例是否必然转红？（只读推理即可，不要改代码）
  4. T02 的 C-20 / X-05 是否与该探针一致，`done_when.evidence` 是否覆盖 C-20？

### B. r1 P2-2（干跑收据）是否补齐

- `## rev4 干跑` 是否逐任务/逐步骤给出 `cmd`/`exit`/输出摘要，缺口编号唯一且逐条处置、无「待定/未决」字样？
- 是否出现 `rev4` 与当前 drawing_hash 前 8 位 `98fcdcac`？
- `run/04-full-copy.out` 是否有 `--stage full` 的 `pass` 与 `EXIT=0`？是否明确只在 `%TEMP%` 副本里跑？
- **已知顺序约束**：`C-05` 是 `--stage list` 的仓库内自检；`E_PLACEHOLDER_MISSING` 是注册门前置
  （`review_record_gate` 要求先有 rev4 评审记录），所以干跑表里 `C-05=2` 被记为缺口 14，处置是“评审记录落盘后
  按同一命令复跑”。本轮评审**不得**要求 worker 在评审记录落盘前伪造 `C-05=0`；只核这条处置是否如实、可执行、
  且没有把它当成判据失败。评审记录落盘后 worker 会补上 `C-05=0` 与 `run/01-check-list.out`。

## 输出格式（`dispatch/A1-DRW-0018/codex-r2.md`）

```
VERDICT: pass | changes-requested
P0=<n> P1=<n> P2=<n> P3=<n>

## findings
- [P?] file:line — 结论；为什么；最小修法（可收/不可收）

## 两条 P2 的复核
A. W-02: ...
B. 干跑: ...
```

只读评审；不要跑测试套件。
