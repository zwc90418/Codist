STATUS: done

- **记录**（`reviews/PRD-0001.rev31.review.json`）：RV-11/12 的 `status` 由 `resolved` 改回 `open`，补 `reviewer_status: "open"`，`note` 改为“主体措辞已解决，剩余部分见 `residuals[RV-11-residual]` / `[RV-12-residual]`”；`residuals` 追加 `RV-17`（p2 / `/process/review-record-transcription` / supervisor / M6 收口前）。`review` 计数口径同步为 RV-11…RV-16 继承 open、RV-17 为过程债；其余 14 条 issue 与原 6 条 residual 未动。
- **脚本**（`dispatch/PRD-REV31/build_review_record.py`）：默认透传 `prior_issue_dispositions` 的 status；缺失/非法 status 报错；只有显式 `--mark-resolved RV-ID=理由` 才写 `resolved` 并记 `status_override.reason`；override 后摘要/计数说明按最终 status 生成。默认生成结果与正式记录仅差两处时间戳。
- **证据**（均 exit 0）：状态/残债检查、5 个模块 99 tests、`codist.review_debt check`、临时副本转换脚本默认/override/5 条拒绝路径、记录一致性审计（ERRORS 0）、AST 解析。
- **全量**：`Ran 2530 tests in 286.288s`，`OK`，**0 失败**（exit 0）。此前 DRW-0016 rev4 下游未收口时曾有 14 条既有红；复跑前已由他轮收口，非本轮改动。
- **自评审**：codex r1 `fail`（P0/P1=0，P2=2：脚本默认给 RV-13…RV-16 加 `reviewer_status`；override 后摘要仍写 open）→ 已修；codex r2 `pass`，P0/P1/P2/P3 均 0。
- **边界**：没有碰 `prd/`、`drawings/`、`src/`、`tests/`、`ledger/`、`arch/`、`reviews/REVIEW-DEBT.json`，没有 Git add/commit。工作区其他未提交改动（DRW-0016 rev4、PROGRESS、registry、ledger 等）属于别的轮次，不是本轮。
