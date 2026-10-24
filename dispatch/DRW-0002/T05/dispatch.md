# 派工记录：DRW-0002 / T05

| 项 | 值 |
|---|---|
| 图纸 | `drawings/DRW-0002.md` **rev14**（`953991a6…`，seq 60） |
| 任务 | **T05**「PRD 升版不追溯与失效求交」（`depends_on: [T01]`） |
| 任务书 | `dispatch/DRW-0002/T05/prompt.md` |
| DSH 会话 | `session-1562efc5-fcbc-4197-8cf3-edf332ae7136` |
| 派工时刻 | 2026-10-24 20:07 +08（`12:07Z`） |
| 基线 | `e41dde4`（596 tests OK / 0 skip，工作树干净） |
| 前置 | T01/T02/T03/T04 + T-R1 + T04-R2 全绿 |

## 1. 范围

- 交付 D-01…D-04；收据 C-01…C-08；`scope_drift` 自审。
- 允许写：新建 `src/codist/prd_revision.py`、`tests/test_prd_revision.py`、`tests/fixtures/prd-revision/{stale,early,unknown,close-bootstrap}/`。
- 禁止：`drawing.py` 及一组既有模块、码表、共享夹具、`prd/**`、`drawings/**`、`ledger/**`、`docs/plan.milestones.json`、`reqdiscuss/**`。

## 2. 六条硬约束

1. 检查器签名 `(block, findings, root)`，函数名 `check_milestone`（`CHECK_MODULES` 已钉死），不改 `drawing.py`。
2. 两图 `drawing check` 必须仍 `pass`；`--stage list` 也跑它，故不得依赖 `confirmation`。
3. 码名以码表为准：只许 `E_MILESTONE_UNKNOWN` / `E_MILESTONE_NOT_READY` / `E_PRD_HASH_MISMATCH` 等既有码；新码走 proposal。
4. 不动共享夹具与别人的测试；`test_check_registry` 的缺项从 2 变 1 应自行变绿，红了报告不改。
5. AC-54 的反例只在临时目录/夹具里证；不在真仓库造 PRD rev2，不给 DRW-0003 建真图。
6. 收据必须含 `scope_drift` 自审（基线=开工 HEAD）。

## 3. 督导已定死的语义（详见任务书 §4）

- `scan` 枚举 `drawings/DRW-*.md`，不看 registry；缺目录退 3。
- 失效 = 差集 ∩ (scope.req_refs ∪ scope.ac_refs) 非空；旧版机器块用 `drawing_prd.read_prd_block`，不重算历史哈希。
- "新 revision 钉最新" 只在 `block.revision > registry 里该图最大 revision` 时判；其余两态不判（收窄，收据要点名）。
- 里程碑门：plan 缺失/坏即拒（不跳）；已收口 = 账本 `milestone.closed` 事件（当前恒为空，REQ-56 未交付）；例外 `BOOTSTRAP = {"DRW-0003": "DEC-10"}` 只跳前置一条，到期 M1 收口。
- 退出码 0/2/3，参数错误也 3；首行 `CODE path: message`。

## 4. 派工后

1. 收 `T05/receipt.md` → 督导复跑 C-01…C-08 + `scope_drift` 复核。
2. 派 codex 通道做整体审查（第 4 轮）。
3. 评审 + 复核合并，给未决/风险处置，再决定 T06。

**进度（2026-10-24 21:15）**：worker 已交 `6de013a`/`132ea84`/`d745336`，C-01…C-08 全绿、`scan --root .` = 0；全量 636 tests / 634 OK / **2 FAIL**（`tests/test_check_registry.py` 的夹具根缺 `docs/`），`scope_drift` 字面自审退 3（`ownership` 拒 `created` 目录条目）。两条阻断项我已独立复现，裁决见 `ruling-r1.md`：均批准按 A 最小修 + 显式跨任务授权（`tests/test_check_registry.py`、`src/codist/ownership.py`、`tests/test_ownership.py`）；已发 R1 修轮指令。

## 5. T07 之后立即清算（操作员 2026-10-24 指令）

操作员要求「T09 过后马上清这些」。**督导更正**：六项检查器在 **T05 + T07** 落地后即齐（缺项实测只剩 `drawing_relations` / `prd_revision`），所以 `(id, rev)` 首次注册的锁在 **T07 之后**就开了，不必等 T09。

T07 一收口就开一批合同清算（rev15 + 可能的 PRD rev12），清掉：

- G-29 八问/字段认领的适用面；G-30 十个必填字段的 REQ 认领；G-31 AC-79「没有记录即拒」。
- R15-1…R15-11（含 `ownership.py` 拆分、`decision` 空记录、`drawing_relations` 接线、T05 新增的 wiring 边与 `changed_refs` 符号）。
- DRW-0001 rev24（另受 AC-05 `capability.denied` 硬阻塞）。

这批由督导写 `drawings/**` 与 PRD，worker 只施工。
