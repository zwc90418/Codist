# DRW-0007 rev4：阻塞与处置申请

申请 `propose(repair)`：账本 seq 282 授权图纸升版，不授权修生产代码。现行 REQ/AC 需要生产修改；按派工约束保留 `codist/drawing@5` rev3，不以改图纸或放宽断言绕过。

| REQ / AC 分句 | 缺失的生产判据 |
|---|---|
| REQ-77 / AC-96① | `src/codist/prd_duplicates.py:27` 的 `structural()` 只比归一化正文，未实现「`source_refs` 集合和归一化验收命令集合均相同」分支；且无生产调用方。临时只读探针验证前者仅 helper 出 `E_REQ_DUPLICATE`、机器块 list 无 finding，后者连 helper 也无 finding。 |
| REQ-77 / AC-96③ | `src/codist/evaluate.py:474` 只生成 `merge_decision`；无该结论消费者。`src/codist/prd.py:505` 的共用判据、`:534` 的来源门和 `:546` 的评审门均未复算该待处置项或核逐对「合并/保留」及依据。通用评审放行不能代替逐对结论。未运行注册；这是对实际注册调用链的源码判定。 |
| REQ-77 / AC-96②、④ | `src/codist/prd_duplicates.py:40` 只比较文本相似度，未检查共享源锚点；实测不同锚点和验收命令的相似对在 list 虽未被拒，但仍进入 `merge_decision`。若只补无结论拒绝而不先修候选范围，这类对将被误拦。 |
| REQ-76 / AC-95④ | 逐条判定已校验摘要，但 `src/codist/claims_check.py:37` 与 `:64` 让有效原子豁免跳过逐条摘要检查，而 `src/codist/claims_store.py:100` 只核 owner / due；原子节同标题改正文后注册使用的 claims 子门仍返回 `[]`。REQ-76 明定正文改动的节须重新逐条判定。 |
| REQ-76 / AC-95⑦ | `src/codist/claims_store.py:88` 只能重建未判条款骨架，`src/codist/claims_check.py:46` 只能报覆盖缺口；未找到按需求讨论中「节映射至少两条 REQ，或至少五条 claim」复算的存量优先回填清单。可复算条款与未认领 REQ，不等于复算棘轮清单。 |

复现：`python -m dispatch.A2-DRW-0007.tools.probe_audit`（`PYTHONPATH=src`），实际输出在 `run/04-audit-probe.out`。探针没有注册操作。

请督导另派生产修复：先实现这几项原判据，补注册门的真实红绿例（结构重复两个分支、同锚点近似无结论拒绝而有效结论可放行、异锚点对不入待办），并验证豁免正文漂移与回填清单；之后重跑本次迁移与逐条审计。
