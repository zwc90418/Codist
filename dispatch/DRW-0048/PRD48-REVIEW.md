角色：独立只读评审者。对象是 PRD-0001 **rev48**（2026-11-29 注册，seq 1289），本轮只看**新增的 19 条 REQ（REQ-183…REQ-201）与 19 组 AC（AC-209…AC-227）**，以及它们与既有 182 REQ / 208 AC、ARCH rev49、既有代码契约的关系。不运行测试、不改文件、不写代码、不执行任何写操作。

背景（必读，用来判断「这条 REQ 是否忠实于操作员拍板」）：
- `reqdiscuss/codist/2026-11-29-m10-release.md`（v2，22 个 `##` 锚点，含 §21 操作员决定 Q1–Q7 与六项追加决定）。
- `docs/M10-BACKLOG.md`（A0–H：门禁一致性、运行时缺陷 D1–D12、记账债、排期）。
- `run/investigations/ASTRA-gate-audit/audit.md`（六条「时间旅行」缺口与带债授权三约束）。

请读：`prd/PRD-0001.md`（rev48）、`prd/PRD-0001.rev48.json`（注册快照）、`arch/ARCH-0001.md`（rev49 的 components/modules/target_state）、上面三份输入、
`src/codist/ledger_shapes.py`（事件形状闭集）、`src/codist/arch_review.py`（LINE_LIMIT）、`src/codist/review_placeholder.py`（`require_record`）、
`src/codist/drawing.py`（`close_drawing` 与 `_closing_task_id`）、`reqdiscuss/codist/coverage.json` 与 `claims.json`（本文件的判定）。

必须逐条回答（是/否 + 依据，指到行号或字段名）：
1. 19 条新 REQ 里，有没有哪一条的 `statement` 与讨论文档对应小节**语义不符**（漏掉硬约束、或写进了文档没有的口径）？逐条点名有问题的即可，没问题的说「其余未见不符」。
2. 有没有哪条 REQ 与既有 REQ / ARCH / 事件形状**直接冲突**？重点核这六处：
   ① `REQ-185` 的 `evidence.waived` 是**新增事件类型**（现有 `review.waived` 强制 `expires_at`，`ledger_shapes` 是否允许新增？）；
   ② `REQ-186` 给 `drawing.closed` 加可选 `basis`（现有 Shape 的 `optional` 是空集，加可选字段算不算破坏历史事件？）；
   ③ `REQ-188` 给 `finding.adjudicated` 加可选 `source`/`code`/`artifact`（不升事件版本是否成立？）；
   ④ `REQ-201` 复用 `grant.recorded`（只允许 supervisor 角色）而命令由操作员触发——REQ 里是否说清了落账角色？
   ⑤ `REQ-184` 把 `arch_review.LINE_LIMIT=400` 改成 `.codist/agents.json` 的 `arch.line_limit`（是否与 R13、与 `arch_ratchet` 的固定基线机制冲突？）；
   ⑥ `REQ-190` 的 `BLOCK_NO_ROUTE` 加进 `flow_model.BLOCKED_CODES`（闭集扩展是否需要别的门同步？）。
3. 19 组 AC 的 `criterion` 是否逐个点名了自己的 `cN`、`cases[].cmd` 是否都能定位到「本图/后续图要交付的测试模块」（允许目前不存在，但必须可指认）？有没有 AC 的 case 命令指向**已有测试**却被写成新文件？
4. `REQ-187` 写的「在本节 REQ 与配套 ARCH rev 注册成功之后生效、不追溯存量、登记一条 REQ 取代 REQ-100 的占位放行」是否**可执行**？（即：现在不改 REQ-100 原文，等 M10B 落地时再标 `superseded_by`，会不会让两条 REQ 同时有效？）
5. 既有 182 REQ / 208 AC 是否**逐字未改**？rev47→rev48 是否只做了「追加 19 条 REQ + 19 组 AC + `confirmation` 重签 + 版本记录」？
6. 现在若用 rev48 作钉版依据注册 M10A 的第一张图（`DRW-0048`，钉 `REQ-186/190/192/201`），还剩什么**会阻断或误导施工**的硬伤？不要重复已关闭项。

输出格式（严格，不要多余章节）：
- `VERDICT: pass|pass-with-notes|fail`
- `COUNTS: P0=<n> P1=<n> P2=<n> P3=<n>`
- `FINDINGS:` 每条 `- [P1] <位置> | <问题> | <依据>`；没有写 `-（无）`
- `COVERAGE: <实际核对范围>`

只读、不执行测试、不修改文件。
