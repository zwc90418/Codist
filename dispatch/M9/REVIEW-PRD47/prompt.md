角色：独立只读评审者（第三轮，只复核你上一轮（`dispatch/M9/REVIEW-PRD46/astra-r1-rev46.md`，fail：3 P1）的三条 P1 是否关闭）。对象是 PRD-0001 **rev47**。不运行测试、不改文件、不写代码。

上一轮三条 P1 与本轮处置：
1. P1-1「回执只写文件名、报告路径未写进 REQ-182」→ REQ-182 现在写明：请求 `dispatch/<TASK>/review-request-<N>.json`、回执 `review-result-<N>.json`（同目录）、报告 `reviews/<dispatch>.json`（第 N 轮 `-rN`）。
2. P1-3「20 条判定缺 kind/basis/full_digest/section_digest」→ 已按 `codist.claims_store.document_claims` 的切分结果逐条补齐（kind/text/full_digest/section_digest，heading 另带 basis=section），并重判；`codist.claims check --strict` 零 finding。
3. P1-2「rubric 被写成 agents.json 决定，与既有 review 不一致」→ 改为「组/模型由 agents.json 决定，rubric 由 review_schema.RUBRIC 固定」，AC-208/c2 同步。

请读：`prd/PRD-0001.md`（rev47）、`prd/PRD-0001.rev47.json`、`prd/PRD-0001.rev46.json`、`dispatch/M9/REVIEW-PRD47/delta.md`、`reqdiscuss/codist/claims.json`（该文档 20 条）、`src/codist/review.py`（`review_schema.RUBRIC` 的写入点）、`src/codist/agents_config.py`（组字段闭集）、`AGENTS.md`。

必须逐条回答（是/否 + 依据）：
1. 三条 P1 是否**全部关闭**？逐条给依据（行号/字段）。
2. REQ-182 的三处路径是否与既有 `codist.review run` 的实际行为一致（报告路径规则、`-rN` 轮次后缀）？若不一致，指出真实行号。
3. AC-208/c2 的 rubric 归属是否已与实现一致？`ignored_fields` 是否仍可判、且没有把 worker 字段变成生效配置？
4. 20 条判定是否都能被 `claims_check` 的严格口径接受（kind/text/full_digest/section_digest 齐全、`#02` 指 REQ-182、其余 out_of_scope 有理由）？
5. 既有 181 REQ / 207 AC 是否仍逐字未改？rev46→47 是否只动了 REQ-182/AC-208？
6. 现在若用 rev47 作钉版依据注册 DRW-0045，还剩什么硬伤？（不要再重复已关闭的项）

输出格式（严格）：
- `VERDICT: pass|pass-with-notes|fail`
- `COUNTS: P0=<n> P1=<n> P2=<n> P3=<n>`
- `FINDINGS:` 每条 `- [P1] <位置> | <问题> | <依据>`；没有写 `-（无）`
- `COVERAGE: <实际核对范围>`

只读、不执行测试、不修改文件。
