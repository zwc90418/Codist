# DRW-0048/T01 独立调查：REQ-184 接缝的语义边界（gpt-6.2-astra）

你是**独立调查 worker**（不是施工 worker）。本班职责：判定 T01 这条 REQ-184 只读接缝到底该怎么收口，并给督导一份可执行决定清单。
**只读**：不改任何文件、不写 Git、不跑整套测试（可以读代码、读账本、跑只读查询命令）。输出写到 `dispatch/DRW-0048/T01/investigation-r1.md`。

## 为什么叫你

T01 已经连修三轮（run2 / run3 / run4），每轮 astra 都清掉旧 P1、又冒出新的 P1，且都集中在同一处接缝：`src/codist/arch_ratchet.py` 的 `allocation_valid` 与「旧撤销引用的单目标解析」。督导判断这可能是**契约没定死**，不是单点手误。你要判的就是：这是能继续在本任务里修的代码缺陷，还是必须由图纸/契约先定死、否则永远补不干净。

## 已定事实（不要重跑）

- 图纸：`drawings/DRW-0048.md` rev2（`drawing_hash a3c829a8…`），T01 = REQ-201 / AC-227，rev2 把 `arch_ratchet` 经 handover 划给 T01，新增 D-04 与 W-10（`L583` 起 D-04、`L380` 起 W-10、`L688` 起 C-02）。
- 写集：`src/codist/grant.py`（新建）、`src/codist/ledger_shapes.py`（改）、`src/codist/arch_ratchet.py`（改）、`tests/test_m10_grant.py`（新建）。
- 三轮评审：`dispatch/DRW-0048/T01/astra-r1.md`（P1=4）、`astra-r2.md`（P1=4）、`astra-r3.md`（P1=4，最新）。
- 督导实测（直跑，可信）：`tests.test_m10_grant` **15/15**、`tests.test_event_payload_shapes` 18/18、`tests.test_arch_ratchet_anchor` 19/19，全退出 0。测试全绿，但 astra-r3 说这些用例覆盖不到它的反例。
- 现行草稿：`dispatch/DRW-0048/T01/draft.md`（`STATUS: draft`，无 `report.md`）。

## 必须回答的问题（逐条给结论 + 证据）

### Q1 r3 四条 P1 的归类
对 `astra-r3.md` 四条 P1 各判一个类别，并说明理由：
- `A` = 纯本地代码缺陷，本任务写集内一轮就能修死；
- `B` = 契约/图纸没定死，必须先改 `drawings/DRW-0048.md`（rev3）再修；
- `C` = 这条接缝不该归 T01，应移出（新任务/新图纸），T01 只交付授权命令与形状。

四条分别是：
1. `src/codist/arch_ratchet.py:146` 封套 `rev: true` 与 payload `revision: 1` 在字典比较里相等；
2. `src/codist/grant.py:97` 旧授权串候选集随**查询时刻**变化（撤销时刻只命中 A，B 生效后重放变歧义，A 未重新授权就复活）；
3. `src/codist/arch_ratchet.py:183` 旧注册门的行为被共享解析改变了（旧精确引用指 A、`cause_seq` 指 B 时，改动前拒绝 B，改动后只撤 A、B 可重新放行）；
4. `src/codist/arch_ratchet.py:184` 与 ARCH 授权无关的历史异常（例如别的对象上带旧式 `capability_ref` 的十进制撤销）会抛 `E_GRANT_HISTORY`，被吞掉后清空整份索引，误报 `E_ARCH_RATCHET_GROWTH`。

### Q2 真实账本里到底有没有「旧式撤销」
请直接查 `ledger/current.jsonl`（只读）：统计 `grant.revoked` 事件数、其中 `grant_id` 为十进制 seq 的数量、`grant_id` 形如 `grant.recorded#<seq>` 的数量、仅靠 `capability_ref` 命中的数量、`cause_seq` 非空的数量。
判：如果真实账本里**一条旧式撤销都没有**，则「旧式歧义/乱序/查询时刻」这一整类问题是不是**假设性**的？在这种情况下，T01 该采取哪种最小语义（例如：只保证十进制 seq；旧式事件一律报明确错误而不是猜）；如果**有**，请给出具体 seq 与它现在被哪条读侧怎么解释（列出来）。

### Q3 旧注册门要不要保持原行为
`src/codist/arch_ratchet.py:183` 的 `_authorize` 是既有 REQ-184 注册门，历史上被 `tests/test_arch_ratchet_anchor` 的 19 条用例覆盖。请判：
- 共享新解析之后，它对历史记录的裁定是否真的变了（举一条能区分的具体历史/夹具）；
- 应该 (a) 让旧门回到「只用原始本地逻辑 + 额外识别十进制撤销」，新解析只给新读侧用；还是 (b) 统一语义并由图纸 rev3 明确批准迁移、再补旧门回归？
给一个推荐并说明对既有 19 条用例的影响。

### Q4 这条接缝是否该留在 T01
T01 原始范围是 REQ-201（统一授权命令）/ AC-227。rev2 把 `arch_ratchet.allocation_valid` 塞进来，是为了让 C-02「同一笔分配撤销前通过、撤销后拒绝」有真实读侧。但 REQ-184 的完整分配写侧（`ratchet.allocated`）并不在范围内。
请判：继续在 T01 里补这条只读接缝，与「把接缝移出、T01 只交授权命令 + 形状、C-02 改为在后续图/任务里验收」相比，哪个更符合「一个事实一个权威」和「不为未来需求预造抽象」？给出你推荐的那条，并写出它对 C-02、W-10、D-04 的具体处置（保留/改写/移图）。

### Q5 决定清单
给督导 ≤6 条、每条都可直接执行的决定，形如：
1. `drawing amend` rev3 改哪几处（具体到字段路径）；
2. run5 写集与必须新增的负例（具体断言什么）；
3. 哪些行为**明确不承诺**（写进 report.md 的「未做」）；
4. 是否需要在 T01 之后单开任务/图；
5. 验收判据（哪几条命令 + 哪些断言才算 P0/P1 清零）。

## 输出格式

```
## 结论（≤5 行）
...

## Q1 归类
| # | file:line | 类别 A/B/C | 理由 |
...

## Q2 真实账本
计数表 + 判定

## Q3 旧注册门
判定 + 推荐 (a)/(b) + 对 19 条用例的影响

## Q4 接缝归属
判定 + 推荐 + 对 C-02/W-10/D-04 的处置

## Q5 决定清单
1. ...
```

判定只引用你实际读到的 `file:line` 与账本 seq；不确定就写「不确定」并说明缺什么证据，不要编。
