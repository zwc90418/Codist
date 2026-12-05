P0=0 / P1=2 / P2=2

- [P1] [src/codist/drawing.py:1055](/F:/codist/src/codist/drawing.py:1055)：冻结检查读取 `payload.task_id`，而真实派工事件使用 `payload.target`、`object.kind=dispatch`。纯内存复现：真实 producer 输出得到冻结集合 `[]`，修改已派工任务的 `expected` 未报错；显式传入任务号则报 `E_REVISION_DROPS_ACCEPTED`。→ 统一派工与冻结消费端的图号/任务号契约，补真实 producer 输出进入冻结门的接缝测试。

- [P1] [docs/closure/M1.json:10](/F:/codist/docs/closure/M1.json:10)：AC-61 仍延期至 M3，[人工记录:12](/F:/codist/dispatch/M1/manual.jsonl:12) 仍为 `open`，无签署人与证据；[路线图:38](/F:/codist/dispatch/M3/ROADMAP-2026-11-04.md:38) 明确要求 M3 收口补验。当前 17 REQ 覆盖统计未纳入这项到期承诺。→ 补 baseline 完整状态链的人工验收，或取得明确顺延决定并同步欠账，不能凭 M1 历史投影无缺口认定已处理。

- [P2] [docs/TODO.md:10](/F:/codist/docs/TODO.md:10)：M3 欠账表漏掉 [B3 保留的四档语义债务](/F:/codist/dispatch/DRW-0011/T05/codex-review.md:38)；现有 `crash→2`、`auth→4` 映射仍缺默认推进条件及认证/施工授权区分。→ 将该未关闭 P2 同步到 TODO、交接与 B6 缺口清单，指定 owner、到期及验收方式。

- [P2] [docs/TODO.md:4](/F:/codist/docs/TODO.md:4)：仍把 seq148/149、账本149条标成“当前”，并要求以旧状态段为准，与紧随其后的 M3 状态冲突；[路线图:161](/F:/codist/dispatch/M3/ROADMAP-2026-11-04.md:161) 也未追加实际收口及漂移处置。→ 将旧摘要明确标为历史，追加 seq165 实际结果、预算差异和未关闭事项。

六项判据结论：

| 判据 | 结论 |
|---|---|
| 1．账本/投影 | 通过静态一致性核对。seq164 对应历史投影，seq165 对应当前投影；两版仅两处 note 输出摘要变化。固定输出重算哈希吻合。`verify --full` 退出0。payload **没有 counts 字段**，重算为17 REQ／19 AC／64任务证据。 |
| 2．scope/AC | 通过。17条全部覆盖；10条命令AC、9条人工AC均有对应证据。另有上述到期 AC-61 未处理。 |
| 3．非自证 | 未发现所列循环。收据命令与步骤、退出码一致；候选与注册图的 drawing hash 相同，注册图另经 audit。90条 verdict、86条候选及3项能力分别与真实 PRD、注册图派生集合一致。 |
| 4．实现/图纸 | **不通过**：派工事件无法触发冻结，见 P1；四档语义仍有已知P2。 |
| 5．收口后状态 | M1/M2 历史投影摘要匹配 seq159/160，按保存证据静态重判无缺口；未重跑收口。当前 scan、ARCH check、三图 audit 均退出0。 |
| 6．文档/缺口 | 部分通过：TODO、交接已注明 review 留M4及摘要漂移；到期承诺、B3债务和旧摘要指向仍未同步完整。 |

阻断：派工→冻结契约断裂；AC-61 到期验收未完成且未见明确顺延处置。