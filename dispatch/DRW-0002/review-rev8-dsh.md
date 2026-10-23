## 结论

**不能派**：rev8 在上一轮 8 条 p1 中，只有 ③④⑥ 在合同层面形成闭环；①⑤⑦⑧ 仍未闭环。其中，T02 D-01 仍写“或 `authority_of` 符号”，这会让 0001 rev24 按 AC-78 重新取得被移交模块的写权，是直接阻断项。

机械基线已复核：重算 `b74add…` 与 `confirmation.drawing_hash`、账本 seq 52 一致；`drawing check --stage list` 退 0；`plan --check` 当前退 2；`milestones propose --prd` 退 2；`.tmp-secret.txt` 不在工作树；两图 scope 合计覆盖 M1 的 **32/32 REQ、40/41 AC**（缺 AC-29）。

## 上一轮 8 条 p1 核对

① **未闭环**：F1/F2；② **部分**：F5；③ **闭环**（`milestone-not-ready.md` + T07 C-05）；④ **闭环**（`illegal-writes.md` + C-05/W-11）；⑤ **部分**：F4；⑥ **闭环**（9 个入口级新测试都有 `created`，模块派生的测试按规则②不需要 `created`）；⑦ **未闭环**：F3/F8；⑧ **未闭环**：F6。

## findings

| # | severity | 位置 | 现象 | 依据 | 建议修法 |
|---|---|---|---|---|---|
| 1 | **p1** | [DRW-0002.md:1540](F:/codist/drawings/DRW-0002.md:1540)（T02 D-01）、[:356](F:/codist/drawings/DRW-0002.md:356)、[:2189](F:/codist/drawings/DRW-0002.md:2189)；[PRD-0001.md:1640](F:/codist/prd/PRD-0001.md:1640)（AC-78） | T02 交付物写“模块 `path_prefix` **或** `authority_of` 符号”，规则①却要求“且该图声明该模块”，DEC-13 又说符号只作引用；AC-78 原文也是“或”。按 D-01 实现，0001 rev24 只要在 `authority_of` 保留 `ledger_core`/`dsh_bridge` 六符号，就会重新取得模块写权；C-08 只判当前 rev23+rev8，不判 rev24 之后。 | AC-78；DEC-13；T02 C-08 | D-01 改成“模块 `path_prefix`，且该图在 `modules` 声明该模块、该任务在 `authority_of` 引用其符号”；把 AC-78 的“或”限定为“已声明模块的符号”，或由 operator 走 PRD rev11；**0001 rev24 的六符号只放 wiring，不放 `authority_of`**；C-08 加“模拟 rev24 删 6 模块、留符号”的断言。 |
| 2 | **p1** | [:438-454](F:/codist/drawings/DRW-0002.md:438)、[:429-434](F:/codist/drawings/DRW-0002.md:429)、[:2988](F:/codist/drawings/DRW-0002.md:2988)、[:350](F:/codist/drawings/DRW-0002.md:350) | 第四张表缺 W-03/W-12/W-20/W-21；W-02/W-04/W-07 要求“双属主声明”，但 0002 T07 明说不实现 REQ-58（M2），21 键闭集也没有 `resolution_by`；EP-01/02/03/06 的链仍穿过本图接管的 `ledger#main`/`ledger_core`/`dsh_bridge`。 | REQ-58/AC-74；T07 must_not；21 键闭集 | 把整条链（EP-01/02/03/06 与 W-01/02/04/05/06/07/10/12/13-15）一起移交本图，或把模块留在 0001、取消接管；不要留下只有 M2 字段才能表达的双属主；补 W-03/W-12/W-20/W-21 行和链级自检。 |
| 3 | **p1** | [:363](F:/codist/drawings/DRW-0002.md:363)、[:1519-1521](F:/codist/drawings/DRW-0002.md:1519)、[:2868-2877](F:/codist/drawings/DRW-0002.md:2868)、[:1854-1857](F:/codist/drawings/DRW-0002.md:1854) | 正文仍绝对禁止 `writes` 认领 OWNERS 路径；T01 写 `docs/PROGRESS.md`、T06 写 8 份 docs 都在 OWNERS 里，按这句都非法。 | 规则③/⑤的“属主本人可以”；T01/T06 declarations | 改成“不得认领**别的任务**在 OWNERS 里的路径”；补一条 OWNERS 路径越权反例。 |
| 4 | p2 | [:3823-3825](F:/codist/drawings/DRW-0002.md:3823)、[:1519-1521](F:/codist/drawings/DRW-0002.md:1519)、[:1854-1857](F:/codist/drawings/DRW-0002.md:1854)、[:360](F:/codist/drawings/DRW-0002.md:360) | T10 把 `docs/PROGRESS.md` 声明为 `generated`，T01 用 `writes` 声明同一路径、OWNERS 属主也是 T01；规则⑤只给属主 `writes/modified` 例外，`generated` 与属主的关系没写，T10 C-15/C-16 可能被判越权。 | 规则⑤/③；DEC-15/20 | 明确 `generated` 不是路径写权（属主仍是 T01，任何任务可重生成），或给 T01/T10 双角色；补“非属主 `generated` 放行、非属主 `writes` 拒绝”的反例。 |
| 5 | **p1** | [:1198](F:/codist/drawings/DRW-0002.md:1198)、[:2197](F:/codist/drawings/DRW-0002.md:2197)、[:476](F:/codist/drawings/DRW-0002.md:476)、[:27](F:/codist/drawings/DRW-0002.md:27)、[:89](F:/codist/drawings/DRW-0002.md:89) | 默认门禁有了，但自举例外按“declaration 里写了 `capability_ref` 的这一版”识别；AC-37 要求每张代签图都有 `capability_ref`，任何新图都能套这个例外。476/27/89 还写“缺模块记 `pending_checks`，`--require-checks` 才是强断言”，与默认门禁相反。 | AC-77/79/80；T01 X-09；DEC-14 | 例外钉到 `(DRW-0002, 8)`；补“另一张有 `capability_ref` 但缺检查器的新图 → `E_CHECK_MISSING`”的反例；删旧口径。 |
| 6 | **p1** | [:2181](F:/codist/drawings/DRW-0002.md:2181)、[:2221](F:/codist/drawings/DRW-0002.md:2221)、[:397](F:/codist/drawings/DRW-0002.md:397)、[:2253](F:/codist/drawings/DRW-0002.md:2253)、[:219](F:/codist/drawings/DRW-0002.md:219) | DEC-12 说 AC-02“不 defer”，DEC-17 说“AC-02 记为 deferred”；T07 散文说 AC-61 的“状态链由人工记录（DEC-16）”，DEC-21 说“不用人工记录替代原文行为”。AC-72 的 L1 只给 REQ 留 deferred，manual AC 必须有判定记录；`status=open` 就是未验证。 | AC-72 L1；AC-02/AC-61 原文 | 统一到 DEC-17/21，删 DEC-12 的“不 defer”和 T07 的“人工记录”句；要合法只能 operator 改 PRD（rev11）把两条移出 M1/允许 AC deferred，或实现原文行为；否则 M1 L1 仍红。 |
| 7 | **p1** | [:226](F:/codist/drawings/DRW-0002.md:226)、[:3154](F:/codist/drawings/DRW-0002.md:3154)、[:3290](F:/codist/drawings/DRW-0002.md:3290)；T08 steps [:3195-3240](F:/codist/drawings/DRW-0002.md:3195) | `docs/anchors.baseline.json` 是 `sources check --prd` 的硬前置（缺失即拒），但 T08 没有一条 C 运行 `sources baseline --write`；当前 `sources` CLI 也没有 `baseline` 子命令，C-02 会退 2。 | REQ-60/AC-76；T08 D-04；M1 元规矩 | 在 C-02 前加 `{python} -m codist.sources baseline --write`（0），进 evidence，并接入 EP-05/wiring；若由测试生成，证明写的是真实文件。 |
| 8 | p2 | [:360](F:/codist/drawings/DRW-0002.md:360)、[:2658-2673](F:/codist/drawings/DRW-0002.md:2658)、[:2896](F:/codist/drawings/DRW-0002.md:2896)、[:3481-3485](F:/codist/drawings/DRW-0002.md:3481) | 规则说目录条目以 `/` 结尾，T05 的 4 个 `prd-revision/*`、T06 的 `leaky`、T09 的 `oversize`/`bad-envelope` 都没写 `/`；按规则会被当文件，目录下的夹具不在 created 覆盖内。 | 规则⑤；T05/T06/T09 created | 7 条目录 created 补 `/`（或加 `kind: dir`），加一条“目录前缀覆盖子树”的单测。 |
| 9 | p2 | [:113](F:/codist/drawings/DRW-0002.md:113)、[:1546](F:/codist/drawings/DRW-0002.md:1546)、[:2117](F:/codist/drawings/DRW-0002.md:2117)、[:1984](F:/codist/drawings/DRW-0002.md:1984)、[:2010](F:/codist/drawings/DRW-0002.md:2010)、[:412](F:/codist/drawings/DRW-0002.md:412)、[:2091](F:/codist/drawings/DRW-0002.md:2091)、[:106](F:/codist/drawings/DRW-0002.md:106) | 事实数残留：OWNERS 实际 30 条（20 入口测试 + 9 文档 + PROGRESS），写 27；实际 33 既有 + 18 新 = 51 个测试模块，DEC-04 写 48/31+17；DEC 记录 21 条，T03 X-02 写 20、步骤写 12；符号 10 个，标题写 9、DEC-01 gap 写 4；T01 已注册 rev 是 1–8，不是 1–5。 | 仓内实测；DEC-04；T03 declarations | 计数从集合派生；至少改 27→30、17→20、48→51、20/12→21、9/4→10、rev1–5→rev1–8。 |
| 10 | p2 | [:488](F:/codist/drawings/DRW-0002.md:488)、[dry-run.md:43](F:/codist/dispatch/DRW-0002/dry-run.md:43)、[review-prompt.md:12](F:/codist/dispatch/DRW-0002/review-prompt.md:12)、[PRD-0001.md:62](F:/codist/prd/PRD-0001.md:62) | 干净副本 12 条失败写“交接 rev24（DEC-15）”，DEC-15 是 PROGRESS，不是这 12 条；没有 owner/到期/去向。任务书写 PRD rev9，实际 rev10（0001 rev23 钉 rev8）；让 rev24 重钉 rev9 会违反 T05 的“新 revision 必须钉最新”。 | DEC-15；PRD `revision=10`；T05 D-01 | 给 12 条失败单独立 DEC 或并入 DEC-18；任务书改 rev10，rev24 重钉 rev10。 |

## 001 / M1 判定

**001 rev24 仍不能收，M1 也不能因此 close。** rev24 还差：

1. 重钉 PRD **rev10**（不是 rev9；0001 rev23 钉的是 rev8，PRD 已是 rev10），否则 T05 的“新 revision 钉最新”门直接拒。
2. scope 去掉 **REQ-06（M3）**，把 **AC-29** 加进 scope/traces；修 [milestones.py](F:/codist/src/codist/milestones.py) 的 `propose --prd`（当前退 2）。
3. 用 0002 的机制重写声明：删 `forced`、`created`/`modified` 用真实基线与行区间、补 OWNERS；同时修 rev23 两路 p1：C-17/C-18 拆分并纳入 `cf6bf27`/`b097631`、`b786728` 注册后提交、contract-author 派生、`head_paths` 不读 git、真实持锁、`confirmation.at` 用真实时刻。
4. 补 `capability.denied`/AC-05 + AC-05/07 人工记录（DEC-18）；12 条 manual AC 全部要有记录。
5. 12 条干净副本测试；rev24 注册后重新 `plan --write`，否则 `plan --check` 又红。
6. `.tmp-secret.txt` 轮换的 operator 收据（删除已做，轮换未证）。

**L0/L1/L2**：

- **L0**：rev24 补 AC-29、去掉 REQ-06 后才是 32/32 REQ、41/41 AC；当前 40/41。
- **L1**：12 条 manual AC 仍全 open；AC-02/AC-61 不能用人工记录代替原文行为；0001 的 p1、0002 的施工收据、干净副本 12 条测试也都还没清。**L1 红。**
- **L2**：`milestone.closed` 仍只能由 **DRW-0003** 写；DEC-10 只让 0003 在 M1 收口前注册/开工，不产生事件。**`milestone.closed` 仍是硬依赖**；0002+rev24 不改变这一点，除非 operator.override（那不是正式 closed）。

**AC-02/AC-61 的 deferred 合法性**：记录形式（owner/到期/去向）有了，但作为 M1 收口依据**不合法**。AC-72 的 L1 只允许 REQ deferred；manual AC 必须有“谁、何时、依据链接”的判定记录，`status=open` 就是未验证。要合法只有三条路：operator 走 PRD rev11 把两条移出 M1/允许 AC deferred；实现原文行为；或明确 M1 不收口。现行 DEC-17/21 只是把缺口显式化，不能算闭环。

## 设计风险处置

- **跨图重叠**：**必须改**，见 F1/F2；当前不是“列了符号”就等于解决，调用链仍穿过 0002 接管的模块。
- **`@1` 自举**：**可接受受限过渡**，但例外必须钉到 `(DRW-0002, 8)` 并补“别的图缺检查器仍拒”的反例（F5）。
- **码表 48→约65**：**可接受**；PRD rev10 已取消固定 48，T01 C-07 是收据。
- **18 模块 >15**：**可接受有期限例外**；DEC-07 有 owner、到期日、capability_ref、理由，不能报成“未超限”。
- **`.tmp-secret.txt`**：**operator 处置可接受**；文件已不在工作树，但轮换收据仍缺，仍是 M1 收口阻塞条件。
- **AC-65**：**方案可接受，未验收**；T10 C-14 是真复跑，但不覆盖干净副本那 12 条失败。

## 如果只能改三处

1. **属主/移交模型**（F1+F2）：T02 D-01 的“或 `authority_of` 符号”改成“且该图声明该模块”；AC-78 的“或”限定为“已声明模块的符号”，否则由 operator 走 PRD rev11；0001 rev24 的六符号只放 wiring、不放 `authority_of`；C-08 增加“模拟 rev24 删 6 模块、留符号”的断言，并补 W-03/W-12/W-20/W-21 与链级自检。
2. **声明/门禁边界**（F3+F4+F5+F8）：[:363](F:/codist/drawings/DRW-0002.md:363) 改成“不得认领**别的任务**的 OWNERS 路径”；写清 `generated` 不是路径写权、T10 可重生成 T01 属主的 `docs/PROGRESS.md`；自举例外钉到 `(DRW-0002, 8)`；删 476/27/89 的 `pending_checks` 旧口径；7 条目录 `created` 补 `/`。
3. **收口证据**（F6+F7+F9/F10）：DEC-12/17/21 统一成一个口径，删“不 defer”和 T07 的“人工记录替代状态链”；给 T08 加 `sources baseline --write` 的 C；把 12 条干净副本测试与 PRD rev10 重钉写进 rev24 的明确条目，并把 OWNERS/测试/DEC 计数改成实测值。
