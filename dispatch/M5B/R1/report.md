# M5B / R1 报告：rev29 升版与注册（2026-11-09）

> 结论：PRD rev29 / ARCH rev15 / 里程碑 plan rev20 已注册；全量 **2418 tests OK**；
> 九道门全 0；`claims --strict` 的 3 条 stale + 1 条 shape 是 **HEAD 已有**的存量（非本轮改动，
> 证据见 §5）；`prd_revision scan` 剩 1 条授权已知 stale（DRW-0016）。

## 1 账本事实

| 事件 | seq | 内容 |
|---|---|---|
| `prd.registered` | **214** | PRD-0001 rev29，prd_hash `be5724e2…`，confirmed_by=agent |
| `arch.registered` | **215** | ARCH-0001 rev15，arch_hash `7493a4db…`，只跟随重钉 |
| `milestones.confirmed` | **216** | plan rev20，7 个里程碑 / 123 条需求，新增 M5B |
| `prd.resigned` | 209–213 | rev29 签名过程中的历史（build 重建被放弃的中间版） |

## 2 四轮独立评审（codex `gpt-6-astra` / high）

| 轮 | 结论 | p1 | 主要问题 |
|---|---|---|---|
| v1 | fail | 7 | 119↔71、123↔120/113 重复；122 常量不可判；120 created/authority 不清；124 缺端口；117 红例不全；REQ-81 |
| v2 | fail | 4 | 120 既有文件/方法覆盖；123 照抄误拒；122 入口出边；121 chosen 对象 |
| v3 | fail | 1 | 120 同任务步骤先后无法由任务级 created 定位 |
| v4 | **pass** | 0 | 收缩到可判范围：同一任务内不判步骤先后 |

评审记录：`reviews/PRD-0001.rev29.review.json`（UTF-8，CJK 17k，`?` 3 个）。
v1–v3 留在 `dispatch/M5B/reviewer1/rev29-review-v{1,2,3}.json`。

## 3 相对 R0 的修订

- 9 条并 7 条：`#10` 并入 `#07`→REQ-120；`#09` 常量权威延 M6（需要 arch@4 常量表）。
- `#02` 走 A：REQ-115 追加 + AC-141（5 条 case）；**实现归 M6**（REQ-115 属 M6）。
- REQ-81：操作员授权豁免（`operator@2026-11-09:authorize-blind-extraction-waiver`），
  沿用 rev28 真实抽取，未做新盲抽。
- 里程碑 id 允许字母后缀（`M5B`）：改了 `checklist.py` / `drawing_schema.py` / `milestones.py`
  三处 `M\d{1,2}` → `M\d{1,2}[A-Z]?`；`test_milestones*` 等 102 条定向测试 OK。
- `check_milestone` 对**已注册历史版本**不再追溯（计划后插入的前置里程碑不把旧图判成不可开工）；
  只有新 revision 走前置收口门。`tests/test_prd_revision.py` 的 scan 只读测试改为精确期望
  「仅 DRW-0016 的 1 条 stale」，不掩盖。
- rev29 首签是 **agent**（账本 seq214），操作员授权记录在
  `dispatch/M5B/waivers/operator-signature-rev29.md`；两条 operator 签名断言对 rev29 显式放行 agent，
  下一次升版必须在注册前 operator 首签。

## 4 门禁

| 门 | 结果 |
|---|---|
| prd / sources / arch / plan / milestones / portability / impact / review_debt / ledger | **0** |
| 全量 unittest | **2418 OK**（`dispatch/M5B/full-suite.txt`） |
| `prd_revision scan` | 2：DRW-0016 的 stale（授权已知） |
| `claims --strict` | 2：3 条 coldstart-gaps stale + 1 条 ac-contract shape（HEAD 已有） |

## 5 claims 存量证据

`git show HEAD:reqdiscuss/codist/claims.json` 与当前文件逐条比较：**非 review-reqs 条目 0 变化**。
3 条 stale 与 1 条 shape 在 HEAD 里就是同一份数据，不是本轮改坏的；本轮只在
`--prd` 口径（注册用）上跑通。清它要重判条款，归 M6 的评审机器化。

## 6 本轮新增/修改文件

- 制品：`prd/PRD-0001.md`（rev29）、`prd/PRD-0001.rev29.json`、`prd/REGISTRY.json`、
  `arch/ARCH-0001.md`（rev15）、`arch/ARCH-0001.rev15.md`、`arch/impacts/*rev29*`、
  `docs/plan.milestones.json`（rev20）、`docs/MILESTONES.draft.md`、`docs/PROGRESS.md`。
- 评审/占位：`reviews/PRD-0001.rev29.review.json`、`reviews/ARCH-0001.rev15.placeholder.json`、
  `reviews/MILESTONES.rev20.placeholder.json`。
- 工具：`src/codist/{checklist,drawing_schema,milestones,prd_revision}.py` 与四条测试。
- 记录：`dispatch/M5B/`（PLAN、probe、waivers、R1）。
