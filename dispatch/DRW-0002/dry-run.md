# DRW-0002 干跑记录（rev7）

> 对象：`drawings/DRW-0002.md` rev7（本文件写于 rev7 签署之前，满足 REQ-44 的"干跑先于 `confirmation.at`"）。
> 上一稿：rev5（seq 49，`e1336d8b…`），三路评审判"不能派"。本记录是 **rev7 的增量干跑**：只列 rev5 之后两路评审（codex、1 路 DSH）报的缺口与 rev7 的处置，不重复 rev5 那轮已闭环的项。
> 方式：codex 与 DSH 在没有出图上下文的情况下只读干跑 rev5（原文 `review-rev5-codex.md`、`review-rev5-dsh.md`），督导合并成 10 条必改项；本文件逐条给处置。

## 0. rev7 相对 rev5 的 delta

| 面 | rev5 | rev7 |
|---|---|---|
| 属主 | 规则①只写"一个模块一个任务"，跨图靠 rev24 让出 | `owner_of(drawing_id, path)`：只在本图任务里判；跨图按"最新注册且声明该模块的图"取有效属主，旧图只保留历史证据权限（DEC-13 + T02 自检 C） |
| 注册链 | T01 的挂点直接 import 后置模块 | `drawing#register_check` + 延迟导入 + `--require-checks`；T10 用一条 C 证明六个检查器全挂上（DEC-14） |
| `@2` 自举 | 只有 `@1` 通过 | T01 增一条 C：把本图块改成 `@2` 后跑 full；负例夹具显式 `@2`；旧图改成 full check 而不是 `--stage list`（DEC-03） |
| 证据面 | T01/T04/T06 的 discover 会被 `PROGRESS` 过期拖红 | `docs/PROGRESS.md` 进 OWNERS + T01 `writes`；T01 第一步先 `plan --write`；T04/T06 的 discover 收窄到本任务模块（DEC-15） |
| manual | 只定义了格式，没有文件 | T04 `created` `dispatch/M1/manual.jsonl`，12 条待填（本图 10 条 + 0001 的 AC-05/07），字段 id/owner/due/by/at/evidence/status（DEC-16） |
| `writes`/OWNERS | "不许认领 OWNERS 路径"与 T06 的 8 份 docs 自相矛盾；`OWNERS.json` 无写者 | 改成"不许认领**别的任务**在 OWNERS 里的路径"；`OWNERS.json` 由 full check 物化（DEC-20）；T10 receipt 改 `created`；`leaky` 夹具进 `created` |
| 幂等 | T03 断言"校验后 +1"（该版本早已注册） | 复跑 `+0`；首次 `+1` 放进隔离夹具（T03 C-02 + 单元测试） |
| 接缝 | W-06/W-22 借别的入口证明 | 两条都从 `drawing check <坏图夹具>` 进入并断言拒绝码（DEC-14） |
| AC-02 | 机器半要造 `ledger/snapshot.json`（无实现） | 机器半改指真实缓存 `ledger/HEAD.json`；snapshot 的差异写成 DEC-17 |
| 口径 | 盘符 67/28、测试文件 33→23/10、模块 18 | 盘符 21 文件/100 处（`dispatch/**`、`reqdiscuss/**` 明确排除）；测试文件 48 → 31 派生 / 17 进表；模块并集 23 与"本图 18"分开写（DEC-05/04/07） |

## 1. 缺口与处置（逐条）

| # | 缺口（codex / DSH） | 处置 | rev7 的落点 |
|---|---|---|---|
| 1 | DEC-01 只列三张表，0001 的每条接线与入口没定去向 | 补 wiring 与入口的逐条去向表 + 模块换属主的过渡规则 + 一条自检 C | DEC-13、T02 C-07、正文 DEC-01 的四张表 |
| 2 | 干跑对象是 rev2/rev3，签的是 rev5 | 本文件重写为 rev7 的对象；正文所有"rev3 自述"改掉 | 本文件 + 正文首段 |
| 3 | `@2` 从未验过本图 | T01 增 C（本图块改 `@2` 跑 full）；负例夹具写 `@2`；旧图 C 改 full | T01 C-06、D-02/D-05 |
| 4 | `PROGRESS` 过期让 T01/T04/T06 的 discover 必红 | `docs/PROGRESS.md` 进 OWNERS + T01 `writes`；T01 先 `plan --write`；T04/T06 的 discover 收窄 | T01 C-01、T04 C-04、T06 C-06、DEC-15 |
| 5 | 10 条 manual AC 没有人工记录 | T04 `created` `dispatch/M1/manual.jsonl`，12 条待填 | T04 D-03、DEC-16、映射表加"人工半"列 |
| 6 | `writes` 与 OWNERS 互斥；`OWNERS.json` 无写者；receipt/leaky 声明错 | 改措辞 + 给 `OWNERS.json` 物化写者 + receipt 改 `created` + leaky 进 `created` | 正文规则⑤、DEC-20、T02 D-02、T06 D-05、T10 D-02 |
| 7 | T03 的 `+1` 与幂等合同冲突 | 复跑 `+0`，首次 `+1` 进隔离夹具 | T03 C-02、X-02 |
| 8 | W-06/W-22 不从注册口进入 | 两条负例改成 `drawing check <坏图夹具>`，断言拒绝码 | W-06、W-22、T02/T05 夹具 |
| 9 | 盘符数、测试派生数、模块并集口径不符 | 改成实测口径并写清排除集合 | DEC-05、DEC-04、DEC-07 |
| 10 | 残留：T08 "8 条 AC"、`rev1…revN`、`at` 措辞、AC-02 机器半、AC-30/62 只证旧门、AC-61 无 baseline 夹具 | 逐条改真值 + 补夹具 + 口径说明 | T08 D-03、T01 X-02、正文签名段、DEC-17、DEC-19、T07 D-04 |

## 2. 未处置/转出的缺口（都写明 owner 与到期条件）

| 缺口 | 归宿 | owner | 到期条件 |
|---|---|---|---|
| AC-29 的 `milestones propose --prd` | 移交 rev24 | supervisor | rev24 注册时（DEC-11） |
| REQ-03 的 `capability.denied` 留痕 | 移交 rev24 | supervisor | rev24 注册时（DEC-18） |
| 干净副本 12 条依赖 `.git` 的测试 | 移交 rev24 | supervisor | rev24 注册时（DEC-15） |
| `milestone.closed` 的实现 | DRW-0003 | supervisor | M1 收口轮（DEC-10） |
| `.tmp-secret.txt` 的删除与轮换 | operator | operator | M1 收口阻塞条件（DEC-05） |

## 3. 结论

rev5 的两路 p1 里，属于 0002 的 10 条全部有落点（8 条落在合同里，2 条转 DEC 并写明 owner/到期）；属于 001/rev24 与 0003 的 5 条只作交接，不在本图。**未处置缺口 = 0**，允许签署 rev7。

签署顺序：本文件写盘 → rev7 写 `confirmation.at` → `drawing check` 注册（事件 `at` 晚于本文件与 `confirmation.at`）。
