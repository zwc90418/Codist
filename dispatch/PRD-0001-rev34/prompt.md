# PRD rev34：REQ-77 第二分句改成「同锚点 + 同一 AC 集合」

操作员已同意这条规则修正（2026-11-18 决定：结构重复的第二判据用「验收命令集合相同」是错的——
不同 REQ 合法地共用同一条命令，例如都跑 `python -m codist.arch check`，会被误判成重复）。

## 授权与范围

只改：`prd/PRD-0001.md`、`dispatch/PRD-0001-rev34/**`。不改 `src/`、`arch/`、`drawings/`、`reviews/`、
`ledger/`、`docs/PROGRESS.md`。不注册、不签字以外的元数据、不 rebuild、不跑全量套件、不调 codex。

## 改动

1. `REQ-77` 的 `statement` 里，把第二判据
   「或 `source_refs` 集合相同且验收命令集合相同」
   改成
   「或两条 REQ 的 `source_refs` 锚点集合相同、且都只指向同一个**非空** AC 集合（该 AC 集合只被这两条 REQ 引用）」。
   只改这一个分句；同一 statement 里的其余文字（归一化只做确定性变换、近似重复走待处置清单等）逐字保留。
   术语用「锚点集合」而不是「集合」时，保持与 `source_refs` 的字段名一致，避免歧义。
2. 机器块的 `revision`：33 → 34。
3. `confirmation`：按 rev33 的先例由督导代签 —— `by` 保持 `operator`，`at` 用 `2026-11-19T06:00:00+08:00`，
   `authorization` 写「operator 2026-11-18 决定：结构重复的第二判据改为同锚点 + 同一 AC 集合（该集合非空且只被这两条 REQ 引用）」，
   `capability_ref` 用 `operator@2026-11-18T19:05+08:00:REQ-77-clause#prd-rev34`，`drawing_hash`/`digest` 按该块实际字段重算。
   **不要**改 `by` 为其他人；`tests/test_artifact_review.py::PrdOperatorConfirmationTest` 要求 PRD 版本带 operator 确认。
4. 版本记录区（正文最上面的引用块）新增一段 `**rev34**`：说明只改 REQ-77 一个分句、其余 152 REQ / 178 AC 逐字不变、
   来源是操作员 2026-11-18 的决定；放在 rev33 段之前（最新在上）。

## 验证（都要真跑，把退出码写进报告）

- `python -m codist.prd check prd/PRD-0001.md`
- `python -m codist.sources check --prd prd/PRD-0001.md`
- `python -m codist.claims check --prd prd/PRD-0001.md`
- `python -m codist.prd_duplicates check --prd prd/PRD-0001.md`（若该入口不存在，改跑
  `python -m unittest tests.test_prd_duplicates`，并写明原因）
- `git diff --stat prd/PRD-0001.md`：必须只有 REQ-77 一处、版本记录一段、revision/confirmation 三处变动；
  把 diff 全文贴进报告（这是本轮的核心证据）。

## 收据

`dispatch/PRD-0001-rev34/report.md`：`STATUS`、四/五个命令的退出码、diff 全文、`digest`/`prd_hash` 的重算说明。
