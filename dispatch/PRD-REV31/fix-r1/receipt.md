# PRD-REV31 fix-r1 收据

任务：把 `reviews/PRD-0001.rev31.review.json` 里 RV-11/RV-12 的 `status` 与评审者机读块对齐，追加 RV-17，并让 `dispatch/PRD-REV31/build_review_record.py` 默认透传 status、只在显式 override 时写 resolved。
合同：`dispatch/PRD-REV31/fix-r1/prompt.md`。只改了评审记录与派工侧转换脚本；未做 Git 写操作。

## 1. 证据表

| # | 命令（PowerShell，cwd=`F:\codist`） | 退出码 | 摘要 |
|---|---|---:|---|
| 1 | `$env:PYTHONPATH='src'; py -c "import json,pathlib;d=json.loads(pathlib.Path('reviews/PRD-0001.rev31.review.json').read_text(encoding='utf-8'));print([ (i['id'],i['status']) for i in d['issues'] if i['id'] in ('RV-11','RV-12')]);print([r['id'] for r in d['residuals']])"` | 0 | `[('RV-11','open'),('RV-12','open')]`；residuals `RV-13, RV-14, RV-15, RV-16, RV-11-residual, RV-12-residual, RV-17` |
| 2 | `$env:PYTHONPATH='src'; py -m unittest tests.test_review_placeholder tests.test_review_gate_roots tests.test_prd_revision tests.test_review_debt tests.test_review_record -v` | 0 | `Ran 99 tests ... OK` |
| 3 | `$env:PYTHONPATH='src'; py -m codist.review_debt check` | 0 | `评审债务清单可用：21 条，未清 21 条` |
| 4 | `$env:PYTHONPATH='src'; py -m unittest discover -s tests -t .` | 0 | `Ran 2530 tests in 286.288s`，`OK`，0 失败（日志：`dispatch/PRD-REV31/fix-r1/full-suite.log`） |
| 5 | `py -B` 在临时副本上运行转换脚本（`<TEMP>/test_script.py`），覆盖默认、`--mark-resolved RV-11=理由`、缺 disposition、非法 status、缺理由、未知 id、对已 resolved 条目 override | 0 | 默认 RV-11/12=`open/open`，RV-13…RV-16 无 `reviewer_status`；override 后 `status=resolved`、`reviewer_status=open`、`status_override.reason` 留理由；5 条错误路径均拒绝 |
| 6 | `py -B <TEMP>/check_rev31_fix.py <TEMP>/PRD-0001.rev31.review.before-fix-r1.json` | 0 | 逐条断言 16 issues / 7 residuals / RV-11/12 open / 14 条未动 / 6 条旧 residual 未动 / RV-17 字段 / 计数 / artifact hash 全部 PASS，`ERRORS 0` |
| 7 | `py -B <TEMP>/gen_default.py <TEMP>` + 结构化 diff | 0 | 默认生成结果与正式记录仅差 `review.at`、`blind_extraction.at` 两处时间戳 |
| 8 | `py -B -c "import ast,pathlib; ast.parse(...)"` | 0 | `AST OK` |
| 9 | `Get-Content ...review-task.md -Raw -Encoding UTF8 \| codex exec -m gpt-6-astra -c model_reasoning_effort="high" -s read-only -C F:\codist -o dispatch/PRD-REV31/fix-r1/codex-r1.md -` | 0（进程） | 评审结论 `fail`：P0/P1=0，P2=2（脚本默认给 RV-13…RV-16 加 `reviewer_status`；override 后摘要仍写 open） |
| 10 | 同 #9，输出 `codex-r2.md` | 0（进程） | 两处 P2 已修后复审：`pass`，P0/P1/P2/P3 均 0 |
| 11 | `git status --short` / `git diff --name-only` / `git diff --stat -- reviews/... dispatch/...` | 0 | 本轮跟踪文件的 diff 只有两个目标文件；未提交 Git；工作区其他改动为 DRW-0016/M6/RUN7 等他轮遗留 |

## 2. 字段级 diff 摘要

`reviews/PRD-0001.rev31.review.json`：

- `issues[RV-11]`：`status: "resolved"` → `"open"`；新增 `reviewer_status: "open"`；`note` 前缀改为“主体措辞已解决（RV-11），剩余部分见 `residuals[RV-11-residual]`”，其余原文保留。
- `issues[RV-12]`：同上，指向 `residuals[RV-12-residual]`。
- `residuals`：原有 6 条逐字未动；末尾追加 `RV-17`（`severity=p2`、`target=/process/review-record-transcription`、`owner=supervisor`、`due=M6 收口前`、`why_not_this_round` 写清转写失真/本轮改正/脚本默认透传/后续逐条核对）。
- `review` 元字段：`summary` 不再说 RV-11/12 resolved；`inherited_open_debt_count=6`，`inherited_open_debt_ids=["RV-11"…"RV-16"]`；新增 `inherited_open_debt_basis`、`new_open_p2_basis`；`severity_counts_basis`、`unresolved_count_basis`、`scope.inherited`、`p2_policy` 对齐为“RV-11…RV-16 继承 open / RV-17 是过程债”。
- `review.severity_counts` 保持 `0/0/0`；`review.all_issue_counts` 保持 `p0=0,p1=10,p2=6`；`unresolved_count=0`、`new_open_p2_count=0` 均有“只计本轮新增 issues”的依据。

`dispatch/PRD-REV31/build_review_record.py`：

- `main(argv)` 新增 `--mark-resolved RV-ID=理由`（可重复）；`parse_mark_resolved` 拒绝缺理由、空理由、重复 id、非 `RV-NN` 形状。
- 循环 RV-11…RV-16 时从 `codex["prior_issue_dispositions"]` 取 `status`，缺失/非法直接 `SystemExit`；默认 `item["status"]=reviewer_status`，不再出现“措辞已解决→resolved”的硬编码。
- 仅 RV-11/RV-12（以及显式 override 的条目）写 `reviewer_status`；只有 override 且评审者原为 `open` 才写 `resolved`，并把理由写入 `status_override.reason`；对评审者已 resolved 的条目再 override 会拒绝。
- `review.summary`、`inherited_open_debt_basis`、`all_issue_counts_basis` 按最终 status 生成；override 时明确写“评审者 status 为 open / 最终 status=… / 理由见 status_override.reason”，不再固定声称 open。
- 未新增测试文件；脚本仍在 `dispatch/`，未进 `src/`。

## 3. 自评审

| 轮次 | 文件 | 结论 | P0 | P1 | P2 | P3 | 处置 |
|---|---|---|---:|---:|---:|---:|---|
| r1 | `dispatch/PRD-REV31/fix-r1/codex-r1.md` | fail | 0 | 0 | 2 | 0 | 两处 P2 已修（`reviewer_status` 只加 RV-11/12；override 后文案/计数按最终 status 动态生成） |
| r2 | `dispatch/PRD-REV31/fix-r1/codex-r2.md` | pass | 0 | 0 | 0 | 0 | 最终无 P0/P1/P2；P3 无 |

## 4. 未证明 / 备注

- **全量套件的瞬态**：第一次全量在 DRW-0016 rev4 下游未收口时跑出 14 条既有红（`E_PROGRESS_STALE`、drawing registry/ledger 仍按 rev3、owner_handover/next_stage/arch impact 期望旧图）；复跑前工作区已由他轮收口（`docs/PROGRESS.md`、`drawings/REGISTRY.json`、`ledger/current.jsonl` 等发生变化），最终 `2530 tests OK`。这些改动不是本轮做的，本轮也未修改任何测试或下游产物。
- **脚本未对真实仓库写盘**：只在 `%TEMP%` 的仓库副本上运行默认/override/拒绝路径；正式记录是手工按同一逻辑修改的。默认 `main([])` 生成的记录与正式记录结构化 diff 只剩两处时间戳，但这不等于已执行真实写盘。
- **评审者只读**：codex r1/r2 未运行测试套件、未写文件；其沙箱内 `py` 启动器报告未安装 Python，JSON/计数核对用 PowerShell 完成。
- **未提交 Git**：本轮没有 `git add/commit/checkout/reset`；HEAD 在评审期间保持 `ff26f79`。工作区另有 `dispatch/DRW-0016/`、`dispatch/DRW-0019/`、`dispatch/M6/`、`dispatch/RUN7/`、`docs/PROGRESS.md`、`drawings/DRW-0016.md`、`drawings/REGISTRY.json`、`ledger/current.jsonl` 等非本轮改动，不能据此证明施工开始前后没有其他提交。
- **REVIEW-DEBT.json 未动**：`RV-17` 只登记在 rev31 评审记录的 `residuals`，没有改全局 `reviews/REVIEW-DEBT.json`（合同禁止）。
