# B1c-fix 派工：把 codex 的 8 条 P1 + 1 条 P2 改到 P0/P1=0

你在 `F:\codist`（Windows，Python 3.12，仓库根即工作区）。你是被派工的施工会话，不是督导：
**不写 Git、不写账本、不改 `drawings/**`、`prd/**`、`reqdiscuss/**`、`arch/**`、`OWNERS.json`**；
只改 `src/codist/**`、`tests/**`、`docs/capability-baseline.json`（及必要 docs）、`reviews/**`、
`dispatch/M3/B1c/**`、`dispatch/DRW-0013/**`、`dispatch/M3/B1c-fix/**`。

## 起点

- 评审发现：`dispatch/M3/B1c/codex.md`（P0=0 / **P1=8** / P2=1，逐条有文件:行）。
- 图纸候选：`dispatch/M3/B1c/DRW-0013.candidate.md`（`codist/drawing@6`，DRW-0013 rev1，M3，PRD-0001 rev17，ARCH-0001 rev3）。
- 实现报告：`dispatch/M3/B5a/report.md`；干跑：`dispatch/DRW-0013/dry-run.md`。
- 全量测试当前 1594 全过；`py -m codist.drawing check --stage list dispatch/M3/B1c/DRW-0013.candidate.md --root F:\codist` 当前 exit 0。

## 必须处置的 9 条（逐条给结论：改了什么 / 为什么不成立）

1. **P1 评审门被注册态绕开**（`prd_revision.review_gate` 对已注册 PRD 直接 return）。
   改成“**该 PRD 版本还没有任何已注册图钉它**”时才要求评审记录，而不是“PRD 未注册”：
   - 遍历 `drawings/DRW-*.md` 的当前块，只认已在账本 `drawing.validated` 精确命中（id/rev/hash）的图；
   - 若某已注册图的 `prd{id,rev}` 等于候选钉的版本 → 该版本已被历史覆盖，不追溯（REQ-37）；
   - 否则（包括“PRD 已注册但还没有图钉它”的正常首图场景）→ 必须有
     `reviews/<PRD>.rev<n>.review.json`，缺失即 `E_DECISION_MISSING`；
   - 候选自己已注册（精确命中）时跳过。
   - 必须有一个**可达的反例测试**：临时根里 PRD rev 已注册、没有任何图，首张图不带记录 → 真被拒；
     补上记录 → 放行。不要再用“未注册 PRD”这种不可达场景自证。

2. **P1 盲抽取“晚于注册”永远不执行**。`review_gate` 传 `registered=False`，比较被短路。
   改成：从 `prd/REGISTRY.json` 取该 `(prd_id,rev)` 的 `at` 作为 `registration_at`（有则传），
   `review_record_blind_extraction` 解析两个时间并比较；记录里的 `at` 晚于注册即拒。
   测试只改 `at`（留 2999 年），断言被拒；另外补“早于注册放行”的正例。

3. **P1 差异处置只判非空**：填 `pending`/`todo` 仍放行，而 `evaluate` 又把它们当未处置。
   定一个**闭集**处置状态（例如 `fixed` / `merged` / `added` / `out_of_scope` / `kept`，写进 docstring 与
   message），`pending`/`todo`/`open`/空串一律拒；`evaluate` 的 `review.pending[]` 用同一闭集。
   注册门与 `evaluate` 共用一份常量，补反例测试。

4. **P1 能力基线可被“同步追加”洗白**。现在测试断言“基线 == 当前枚举”，开发者加码时顺手改基线即过。
   改成可复核的棘轮：
   - `docs/capability-baseline.json` 每条加 `claimed_by`（形如 `REQ-63` / `AC-82`，或
     `infrastructure:DRW-00xx/Txx`），保留 owner/due；
   - 测试对每条 `claimed_by` 做**真实解析**：REQ/AC 必须存在于 `prd/PRD-0001.md` rev17 且被该版本
     acceptance 链接覆盖；infrastructure 必须能在**已注册图纸**的 `produces[]`/`infrastructure` 里找到；
   - 当前枚举里出现基线没有的能力 → 失败（必须登记并给可解析的 claimed_by）；
   - 把“只消费夹具 claims.json”的路径改成真实 PRD/图纸消费者；夹具只做反例。
   - 保留 AC-82 的另外三组：整批存量登记被拒、同一 owner 第 11 条被拒、基线内条目不阻塞。

5. **P1 声明的符号不存在**（`evaluate#review_gate_atomicity` / `review_gate_capabilities` /
   `review_gate_architecture`；`fit_findings` / `extraction_diff` 无生产调用方；W-12/W-16/W-20 对不上）。
   二选一并保持一致：在 `evaluate.py` 里实现这三个**真实包装函数**并由 `run_chain` 调用（推荐），
   同时让 `fit_findings` / `extraction_diff` 有生产调用方；或者改候选的 `authority_of`/`wiring` 指向
   真实符号。无论哪种，改完必须：
   - 候选机器块与 `dispatch/DRW-0013/dry-run.md` 同步；
   - `drawing check --stage list`（strict）仍 exit 0；
   - wiring 的 `e2e` 命令能真的走到该符号（不是只解析）。

6. **P1 三个 `bad/` 根缺 `docs/capability-baseline.json`**：W-08…W-20 的负例在读到评审记录前就退 2，
   删掉目标 validator 也能得到同样退出码，证明不了接线。
   给 `tests/fixtures/prd-review/bad/`、`hidden-review/bad/`、`arch-novice/bad/` 补齐
   `docs/capability-baseline.json`（可用与根夹具同构的最小基线），让负例只因**目标缺陷**被拒；
   测试断言具体 finding 码/路径，并（可行时）做一次“抽掉对应检查 → 反例不再被该码拒绝”的对照。

7. **P1 正式评审记录只评了 90 条 REQ 中的 8 条**，实际校验 165 条 finding；第 83 行把能力清单自身当生产者（自证）。
   重做 `reviews/PRD-0001.rev17.review.json`：
   - `artifact` 覆盖 PRD-0001 rev17（id/rev/hash 与机器块一致）；
   - `atomicity.candidates[]` 覆盖全部候选并逐条给结论（`keep` 也要 reason；`split/merge` 给 owner/due）；
   - `architecture.verdicts[]` 覆盖全部 90 条 REQ，每条 `rules[]` 非空（本仓 R1–R22）与结论；
     驳回必须有 debt 或 changed；
   - `capabilities[]` 的 `ref`/生产者从**真实已注册图纸**的 `produces[]`/`infrastructure` 派生，
     不得拿记录自身或夹具当生产者；
   - `blind_extraction` 差异逐条处置（闭集）；
   - `test_review_record.py` 对真实根 + 真实记录跑出 0 finding，不得靠放宽 validator 通过。
   记录是 M3 的人工/codex 评审产物，内容要能逐条解释；若某条 REQ 无法判定，写结论与欠账，不要留空。

8. **P1 `evaluate` 静默丢弃坏图**：解析失败的图纸被跳过，仍报 100%。
   改成：任何 `drawings/DRW-*.md` 解析失败 → 该输入不合法（exit 2），错误里点名文件；
   合法但 `tasks` 为空、scope/链路缺口的图 → 进 `machine.checks` 的 fail（不是 100%）。
   补“坏图 → 2”与“空 tasks → 非 100%”的反例测试。

9. **P2 `minimal` 允许省略 `concurrency` / `deployments`**：两字段改为必填并校验类型
   （无并发 = 显式 `false`/0/`single` 之类的闭集），补缺字段反例。

## 流程

1. 逐条改；改完运行：
   - `$env:PYTHONPATH='F:\codist\src'`
   - 八条 AC 测试 + `tests.test_review_record` + `tests.test_prd_revision_impact`；
   - `py -m codist.drawing check --stage list dispatch/M3/B1c/DRW-0013.candidate.md --root F:\codist`（strict，必须 0）；
   - `py -m unittest discover -s tests`（必须全过）；
   - `py -m codist.prd_revision scan --root F:\codist`（0）。
2. 自己跑 codex 复审，参数：
   `Get-Content <你写的 fix 评审任务> -Raw -Encoding UTF8 | codex exec -m gpt-6-astra -c model_reasoning_effort="high" -s read-only -C F:\codist -o dispatch/M3/B1c/codex-fix.md -`
   评审任务要逐条点名上面 9 条 + 要求判“测试是否真的能失败”。
3. 按 codex 的 P0/P1 继续改，直到 `P0=0 / P1=0`；P2 可留但要在报告里逐条说明。**不要**用“评审者看错了”结束，
   除非给出可复核证据并让 codex 在下一轮确认。
4. 写 `dispatch/M3/B1c-fix/report.md`：逐条 finding 的处置、命令与 exit code、全量测试数、最终 P0/P1/P2；
   最后写 `dispatch/M3/B1c-fix/DONE.md`（一行 `P0=0 P1=0 P2=n` + 报告路径 + codex 输出路径）。
5. 不注册、不复制到 `drawings/`、不写账本；督导复核后自己注册。

## 边界

- 不放宽任何既有检查；`--no-strict` 只能用于诊断。
- 不新增 `E_REVIEW_*` 码（`drawing_codes` 写权不在本图）；复用既有码并在 message 点名判据。
- 如果发现候选/PRD 本身有矛盾，先在报告里写清，再改候选文档（`dispatch/M3/B1c/**` 可改），不要改 `prd/**`。
- 所有测试离线、确定性、无墙钟、无网络。
