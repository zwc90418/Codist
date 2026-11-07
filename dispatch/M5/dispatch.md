# M5 dispatch log

## D1（M5 第一张图：冷启动入口，2026-11-07T16:31+08:00）

- DSH session：`session-1d98f64e-a985-4906-88c2-f793b9894d65`；workspace `9db2834c-84db-43b5-a9a5-4b52b4b3c4cf`
- prompt：`dispatch/M5/D1/prompt.md`（7 REQ / 7 AC：REQ-32 + 102…107；8 任务骨架；`@6`；干跑；codex）
- 性质：**只出图**（不写实现、不写账本、不提交、不注册）
- 产物：`dispatch/M5/D1/DRW-0015.candidate.md`（7 任务/8 任务，候选）、`dispatch/DRW-0015/dry-run.md`
- 结果：**BLOCKED**（`dispatch/M5/D1/blocked.md`）：结构自检 `audit` 0、`--stage list --no-strict` 仅剩
  ①PRD rev21 首图评审记录缺失（REQ-78/79/80/81）②REQ-64 严格门 AC-49 目标未实现（本图正是要施工它）。
- 督导裁定：operator 选 **A（保持图纸先行）**；②以 `--no-strict` 注册 + 留痕豁免处理，AC-69 收紧作为施工第一条；
  ①先补真评审——但 REQ-81 要求评审**早于 PRD 注册**，rev21 已注册、事后补记录时间关系不成立，故 PRD 重落为
  **rev22**（机器块与 rev21 逐字相同，只改 revision/confirmation；`prd_hash=82003cb6…`，digest 不变）。

## D0（PRD rev22 独立评审记录，2026-11-07T18:5x+08:00）

- DSH session：`session-9236bf1c-d117-43f6-bef9-6727646f64bf`；workspace `9db2834c-84db-43b5-a9a5-4b52b4b3c4cf`
- prompt：`dispatch/M5/D0/prompt.md`（REQ-78/79/80/81 的机器判据：atomicity / 107 条 architecture verdicts /
  capabilities 对账 / blind_extraction 逐条复算；codex 盲抽取与架构判定分开）
- 产物：`reviews/PRD-0001.rev22.review.json`、`dispatch/M5/D0/report.md`、codex 收据
- 性质：**只出评审记录**；不注册、不改 PRD/ARCH/图纸、不提交
- 时点条件：记录里的 `blind_extraction.at` 必须早于 rev22 注册（注册由督导在评审通过后做）
- 结果（2026-11-07T18:45）：**完成**。`reviews/PRD-0001.rev22.review.json` 落盘；`dispatch/M5/D0/validate.py`
  0 findings、`codist.evaluate --record` 0 findings / pending 空；102 条 atomicity 候选（split 75 / keep 27）、
  107 条 architecture verdicts（fit 107，22 条规则全覆盖）、3 条 capabilities、盲抽取 9 处差异（第二抽 8 条，未抽 #01/#05/#08）；
  codex 4 轮，收据 `dispatch/M5/D0/codex-r1..r4.md`。督导复核：`validate.py` 与 `evaluate` 均自跑通过，`artifact.hash=82003cb6…`。

## D1 收口（2026-11-07T19:5x+08:00，督导）

- `PRD-0001` rev22 注册：`prd.registered` **seq184**（`82003cb6…`；rev22 与 rev21 机器块逐字相同）。
- `ARCH-0001` rev8 注册：`arch.registered` **seq185**（`07b8869f…`，只跟 PRD pin）；影响面 `(rev22, rev8)` 判 none。
- `docs/plan.milestones.json` **plan rev13**：`milestones.confirmed` **seq186**（pin rev22/rev8）。
- `DRW-0015` **rev1 注册 seq187**（`481f9de2…`）→ **rev2 注册 seq188**（`3a2117ba…`，加 7 条 `handover[]`：
  prd/prd_schema/prd_registration → T05、claims/claims_store → T06、impact/drawing_registry → T07）。
  两次注册都用了 **`--no-strict`**：唯一被豁免的判定是 AC-49 的 `E_AC_UNREACHABLE`
  （目标 `src/codist/next.py` 正是施工 T01 要交付的）；留痕见 `dispatch/M5/D1/strict-waiver.md`。
- 派生面：`docs/PROGRESS.md` 重生成、`reviews/REVIEW-DEBT.json` +1（DRW-0015 rev2 占位）、
  `reviews/DRW-0015.rev1/rev2.placeholder.json`、`reviews/MILESTONES.rev13.placeholder.json`。
- 测试面更新（新图改变真实事实，按 M4 先例同步快照）：`test_review_debt` 13→14、`test_review_record`
  的 capabilities 断言改为「记录清单 ⊆ 已注册图纸产物」并把 DRW-0015 排除在 rev17 世界之外、
  `test_owner_handover` 的 `prd` 移交改指 `DRW-0015/T05`、`test_artifact_review` 把
  `reviews/<id>.rev<n>.review.json` 认作评审证据。

