角色：独立只读评审者（第二轮，复核你上一轮的四条 P1）。对象是 codist 仓库 PRD-0001 **rev46**，比较 rev43 → rev46。不运行测试、不改文件、不写代码。

读这些：
- 正文 `prd/PRD-0001.md`（rev46）；快照 `prd/PRD-0001.rev46.json`、`PRD-0001.rev45.json`、`PRD-0001.rev43.json`。
- 差异材料 `dispatch/M9/REVIEW-PRD46/delta.md`（新增/改动机器块、三行版本记录、锚点与 20 条判定、基线 pin）。
- 你上一轮的结论：`dispatch/M9/REVIEW-PRD45/astra-r1-rev45.md`（fail：4 P1 + 3 P2 + 1 P3）。
- 讨论文档 `reqdiscuss/codist/2026-11-29-review-execution-bridge.md`（含新增 `#04`）；`coverage.json`、`claims.json`。
- 规则 `AGENTS.md`；实现 `src/codist/review_channel.py`、`worker.py`、`worker_prompt.py`、`review.py`、`agents.json`。

上一轮的 4 条 P1 与本次修订：
1. P1-1 请求/回执路径未写全 → REQ-182 已写明 request/回执/报告三处路径与 type 缺省口径。
2. P1-2 c1 与 type 缺省冲突、c2 忽略语义不明 → c1 必拒项已剔除 type；c2 写明「忽略字段并记 ignored_fields、不拒整次请求」。
3. P1-3 12 条判定缺绑定字段 → 已按 `codist.claims init` 重建 20 条（带 kind/basis/full_digest/section_digest），`codist.claims check` 零 finding。
4. P1-4 拒绝的跳过态未落记录 → 新增 `#04`（out_of_scope + 三条理由 + 替代路径）。
P2：版本记录两处不实表述已改（"逐字相同"补上 confirmation.at/digest；"27 条"改为 53 条并按 kind 分列）；AC-208 已写明四个用例由 DRW-0045/T01 交付、交付前只作待交付登记。

必须逐条回答（是/否 + 依据）：
1. 上一轮的 4 条 P1 是否**逐条关闭**？若有未关闭，指出还差什么，并给出它现在的行号/路径。
2. REQ-182 现在是否把「触发/执行/请求路径/回执路径/报告路径/超时/禁用项（组/模型/rubric/报告路径/waive）」写全，且与 `agents.json` + `codist.review run` 的既有语义一致（没有新造第二套通道）？
3. AC-208 四个 case 是否各自可证伪且唯一目标；c1（type 可省）与 c4（fake 通道离线）是否自洽；c2 的 `ignored_fields` 是否可判（回执里能读到）？
4. 既有 181 REQ / 207 AC 是否仍逐字未改（用 delta 的 changed/delta_45_46 核对）？
5. 讨论文档 4 个锚点是否都有判定；20 条条款是否带绑定字段且判定与锚点一致（`#02 → REQ-182`，其余 out_of_scope 有理由）？
6. 版本记录三行是否与机器块事实一致（含 rev46 的六项修订）？"rev46 不再改既有条目"是否成立？
7. `#04` 是否**如实**记录了操作员拒绝的跳过态与其理由，且没有把它偷偷实现成别的机制（检查 REQ-182/AC-208 与实现侧是否存在任何"跳过/豁免"分支）？
8. 如果一张施工图现在 pin rev46，还有什么会让钉版不成立？特别核对 AC-208 四个用例的交付责任是否已写清（`DRW-0045/T01` 新建 `tests/test_review_bridge.py`）。

输出格式（严格）：
- `VERDICT: pass|pass-with-notes|fail`
- `COUNTS: P0=<n> P1=<n> P2=<n> P3=<n>`
- `FINDINGS:` 每条一行 `- [P1] <位置> | <问题> | <依据>`；没有写 `-（无）`
- `COVERAGE: <实际核对范围>`

只读、不执行测试、不修改文件。
