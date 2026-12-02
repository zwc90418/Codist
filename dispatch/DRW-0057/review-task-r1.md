角色：独立只读评审者（图纸四问，DRW-0057 rev1）。对象：`dispatch/DRW-0057/DRW-0057.candidate.md`（候选，尚未注册、无 confirmation）。本轮不运行测试、不改文件、不写代码。

背景：这张图是 **M10A 的收口器图**。`codist.closure check --milestone M10A` 的 43 条缺口收敛成四条需求与四条验收（`REQ-193`/`REQ-196`/`REQ-197`/`REQ-198` ↔ `AC-219`/`AC-222`/`AC-223`/`AC-224`），外加缺 `docs/teaching/M10A.json`。PRD 已注册 rev52（`8b10072b…`），ARCH 已注册 rev57（`be0257f7…`）。

请只回答下面四问，每问给文件名/字段/行号，不要复述候选内容：

1. **接线**：`scope.req_refs` 四条与 `AC-219/222/223/224`：每个 AC 是否恰有一个任务认领、每个任务是否只认领一条 AC；`entry` 指向的 T01 是否真的没有前置（若图内任务有依赖，依赖是否成环或指向不存在的任务）。若 `docs/teaching/M10A.json` 只在某个任务的 deliverable 里，判断它是否会被 `codist.closure check --milestone M10A` 认到（`E_TEACHING_MISSING` 是否真的被消除）。
2. **契约**：候选声明的交付物与写集是否自洽——同一文件是否出现两个写者；新建模块（`src/codist/rebind.py`、`drawing_rituals.py`、`test_isolation.py`、`supervisor_close_packet.py`、`closure_debt.py`）是否都有 owner、是否都 ≤ `arch.line_limit`=400；被改的既有 `src/codist/*.py` 是否写明"净变化 ≤ 0"且与 `arch/ratchet.json` 锚点一致（逐个核对现值：`review.py` 2090、`review_channel.py` 1402、`channel_adapter.py` 475、`supervisor_judge.py` 706、`worker.py` 464、`ledger_core.py` 1104、`ledger_store.py` 413 等）。
3. **验收覆盖**：17 条 `steps[].run.cmd` 是否与 `AC-219/222/223/224` 的 `verify.cases` 逐条同序同名同 `expect_exit`（方法名逐字对比）；`expect` 文案是否给出了可判的断言（含反例），还是只写"通过/失败"这类不可判的空话。
4. **棘轮与边界**：候选有没有为了让行数好看而把逻辑挪进测试或吞进注释；有没有触碰禁写面（`prd/**`、`arch/**`、`drawings/**`、`ledger/**`、`reviews/**`、`REGISTRY.json`）；有没有悄悄扩大需求（把 M10B/M10C 的东西塞进来）。

输出格式（严格）：
- `VERDICT: pass|pass-with-notes|fail`
- `COUNTS: P0=<n> P1=<n> P2=<n> P3=<n>`
- `FINDINGS:` 每条 `- [P1] <位置> | <问题> | <依据>`；没有写 `-（无）`
- `COVERAGE: <写明是否逐条核过 4 REQ / 4 AC / 17 case>`

只读、不执行测试、不修改文件。
