VERDICT: fail

## P0
（无）

## P1
- r1 P1-c 未关闭：`#19` 写清了裁定 A，`REQ-142` 也已回指，但取代关系指错了对象；“前报限于本次派发”实际在 `#03#c07`，仍判给 `REQ-12`，不是 `#05`。｜证据：`reqdiscuss/codist/2026-11-23-m8-worker-review-channels.md:59`、`reqdiscuss/codist/2026-11-23-m8-worker-review-channels.md:202`、`reqdiscuss/codist/claims.json:9061`、`prd/PRD-0001.md:1793`｜建议：追加勘误，明确只取代 `#03#c07` 的同派发限制，保留 `#05` 的轮内自审规则，并同步版本记录与影响说明。
- `#19` 五条虽已填写判定，但均缺 `kind`、`full_digest`、`section_digest`，按严格校验会报 `E_CLAIM_SHAPE` 和 `E_CLAIM_STALE`；c01–c04 指向 `REQ-142`、c05 将“不改历史、不建并行机制”列为 `out_of_scope`，判定方向本身恰当。｜证据：`reqdiscuss/codist/claims.json:9821`、`reqdiscuss/codist/claims.json:9849`、`src/codist/claims_check.py:250`、`src/codist/claims_check.py:265`｜建议：按修正后的讨论正文重新生成五条绑定，保留判定及理由，再过 `claims check --strict`。
- r1 P2 在 rev42 新版本行已改正，但留存的 rev41 正式收据与原报相反：原报是 `fail`，收据写 `pass`，且绑定的是空文件摘要；其记录时间 15:30 也晚于当日 13:35 的注册，不支持“注册前完成”。｜证据：`prd/PRD-0001.md:3`、`prd/PRD-0001.md:4`、`dispatch/M9/REVIEW-PRD41/astra-r1-rev41.md:1`、`reviews/PRD-0001.rev41.review.json:6`、`reviews/PRD-0001.rev41.review.json:23`、`ledger/current.jsonl:697`｜建议：保留历史并追加纠错记录，绑定真实 r1 原报及其 `fail` 结论，明确旧 `pass` 收据不得用于钉版。

## P2
（无）

## P3
- r1 P1-a 在契约层已关闭：工具按任务发布序唯一选前报，c11 同时要求跨派发取最近一份可接受、指定更早一份或跳轮必须拒绝，调用方不能靠自报轮号满足合同。｜证据：`prd/PRD-0001.md:1788`、`prd/PRD-0001.md:4703`、`reqdiscuss/codist/2026-11-23-m8-worker-review-channels.md:203`｜建议：R30 用同一段已发布 R1、R2 的历史验证取 R2 成功、改选真实 R1 失败。
- r1 P1-b 作为合同缺陷已关闭，作为实现证据仍未完成：`AC-207` 已有先列验收命令、后落用例的先例，但 rev42 自己明确约定 c11 落盘前不作为钉版依据。｜证据：`prd/PRD-0001.md:3`、`prd/PRD-0001.md:4759`、`prd/PRD-0001.md:5944`；静态检索未见 c11 指名方法，`Test-Path tests/test_supervisor_adhoc.py` 为 `False`｜建议：保留 c11，由 T01/R30 交付指名用例及验证收据，不把验收命令当作已通过证据。
- 范围与基线复核通过：`REQ-142` 为 298/300 字，仍是 181 REQ、207 AC；相对 rev40 仅 `REQ-142` 和 `AC-167` 两个条目变化，三个范围字段未改，53 条债逐项相同且基线哈希匹配 rev42。｜证据：机器块独立比对输出 `statement 298 scope same true debts 53 true pin matches true`；`docs/prd-contract-baseline.json:377`｜建议：保留本次复算结果，与运行验收收据分开记录。
- `three_defenses` 结合新旧配对足以说明 ARCH 面零变更：影响记录只把配对中的 PRD 从 41 移到 42，ARCH 均为 46；这不等于 ARCH 正文内部的 PRD pin 已从 40 改到 42。｜证据：`arch/impacts/PRD-0001.rev42__ARCH-0001.rev46.json:19`、`arch/impacts/PRD-0001.rev42__ARCH-0001.rev46.json:281`、`arch/impacts/PRD-0001.rev42__ARCH-0001.rev46.json:309`、`arch/ARCH-0001.md:1322`｜建议：交接时写“只移动影响配对的 PRD pin”，不要写“ARCH 已重钉”。

## 理由
rev42 现在不能作为钉版依据。前报选择权和 c11 的合同写法已合格，但旧条款的取代关系指错、五条判定缺严格绑定，且 r1 正式收据与原报相反。修正后还须履行本版自设的 c11 落盘条件；已有注册事件不能替代这些证据。本轮只做静态评审，未运行测试。