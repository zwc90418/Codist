# 修复 A3：PRD rev51（关 r3 的 3 条 P1 + 2 条 P2，含操作员 23:31 决定）→ ARCH rev52 / plan rev35

你是本仓施工 worker（codex，`gpt-6.2-sol`，effort high，`-s workspace-write`）。只改需求/讨论文档与架构 pin、只注册，不写实现、不改图纸、不 Git、不自评审。

## 事实

- `prd.registered` rev50 = seq 1299、`arch.registered` rev51 = 1301、plan rev34 = 1302。目录 `F:\codist`；每条命令前 `$env:PYTHONPATH='F:\codist\src'; $env:PYTHONIOENCODING='utf-8'`，统一 `py -X utf8`。
- 上一份评审 `dispatch/M10/PRD50/astra-r3.md`：`fail`，`P1=3 P2=2`。**已关闭**的项不要再动（原 3 / 原 5 / 原 7 / 原 8 / P2 原 9 等）。
- **操作员已于 2026-11-29T23:31 +08:00 授权**（授权原文写进版记与 §23/§24）：
  1. `AC-167/c11` **以实现为准**：改为"同一派发内取上一轮前报"；"跨派发取前报"另立一条 **M10B 新需求**。
  2. `AC-167/c7–c10`、`AC-178/c1–c3` 共 7 条命令指向重构后不存在的 `Lifecycle`/`Dispatch` 类 → 按**等价断言**改指向真实测试方法；确实无等价断言的记为已知缺口并在报告里列出（不许用相似方法名冒充）。
  3. `REQ-187` 切点改为"由该 REQ 的实现任务在 **M10B** 落地并注册后生效"，并追加讨论小节记录该决定。

## 要做的事

**F1｜讨论文档追加两节**（`reqdiscuss/codist/2026-11-29-m10-release.md`，只许追加，不改任何既有标题与正文）：
- `## 23. M10A 注册门切点归属（2026-11-29 操作员决定）`：写明切点由 REQ-187 的实现任务在 M10B 落地并注册后才切换；此前按 REQ-100；首图仍必须全版独立评审。
  `## 24. 跨派发取前报另立需求（2026-11-29 操作员决定）`：写明 c11 以实现为准（同一派发内），跨派发取前报作为 M10B 新需求单独登记，不在 M10A 验收。
- 同步 `reqdiscuss/codist/coverage.json`：两个新锚点（`codist/2026-11-29-m10-release#23`、`#24`）判定 `prd`，`target` 分别 `REQ-187`、`REQ-202`；`title` 必须与标题逐字一致（含编号前缀）。
- 同步 `reqdiscuss/codist/claims.json`：用 `codist.claims_store.document_claims` 的切分补这两节的条款条目（kind/text/digest/full_digest/section_digest 齐全），判定 `prd` + 目标 REQ；`claims check --strict` 必须 0。

**F2｜REQ-187 / AC-213**：`statement` 改切点（M10B 实现任务落地并注册后生效；此前按 REQ-100；首图仍须全版独立 `review@2`），`source_refs` 指向 `#23`（保留 `#06`），`AC-213.c4` 同步。不写 `supersedes` 字段。

**F3｜AC-167**：`c11` 按实现改（"新派发以**同一派发内**上一轮已落盘报告作前报；跨派发取前报不在本条要求"），case 指向真实存在的测试方法；`c7–c10` 四条命令改指向真实测试方法（`tests/test_worker_contract.py` 里 `SelfReview`/`Events`/`Stage`/`ReviewEntry` 等类，按断言语义逐条选，方法名必须真存在），逐条写明为什么等价。无等价断言的在报告里列出，不许改判据迁就方法名。

**F4｜AC-178**：`c1–c3` 改指向 `tests.test_worker_contract.Events` 里真实覆盖该断言的方法（例如 started/ended 三事件、缺 started 拒、历史两事件回放），逐条给等价理由。

**F5｜新需求**：新增 `REQ-202`（跨派发取前报：新派发可用同任务最近一份已落盘报告作 delta 前报；指定更早或跳过中间轮次被拒）+ `AC-228`（cases 全部指向 `tests.test_m10_cross_dispatch` 待交付模块，`cN` 与 case id 按序）。`source_refs` 指向 `#24`。**必须分配给 M10B**（不进 M10A、不进首图 scope）。

**F6｜P2 两条**：`REQ-02` 的"payload 内零时间戳"要与 `grant.recorded.expires_at` 区分（授权到期事实 vs 事件发生时间）；`REQ-20` 的里程碑 ID 文法改为允许大写字母后缀（`M<N>[A-Z]?`，如 `M10A`），与实际语法和已确认计划一致。

## 注册与跟 pin（`--at` 取真实墙钟，禁止倒填）

```powershell
$env:PYTHONPATH='F:\codist\src'; $env:PYTHONIOENCODING='utf-8'
py -X utf8 -m codist sources check
py -X utf8 -m codist claims check --strict
py -X utf8 -m codist prd check prd/PRD-0001.md
py -X utf8 -m codist prd confirm --resign --by operator --authorized-by "operator@2026-11-29T23:31+08:00:c11-以实为准+旧case重定向+REQ187切点M10B" --at <now> prd/PRD-0001.md
py -X utf8 -m codist prd register prd/PRD-0001.md
```

- 之后：复制 `run/m10/arch_rev49.py` → `arch_rev52.py`（`REV=52`、父基线 rev51、prd pin 51、新快照 `ARCH-0001.rev52.json`、marker、grant reason = `arch_ratchet._reason(marker,parent_sha,_changes(parent,new))`），`arch check` 0 → `arch register`。
- 复制 `run/m10/plan_rev32.py` → `plan_rev35.py`：`docs/MILESTONES.draft.md` 追加 rev35 段与机器块（pins PRD rev51 + ARCH rev52；**M10B 增加 REQ-202**，M10A 仍 10 条、M10C 6 条；scale_hint 16 条 REQ 分配相应核对），`milestones check` 0 → `confirm` 注册，`plan --write` 后 `plan --check` 0。
- 影响面：`impact_cone record --pair PRD-0001.rev51__ARCH-0001.rev52`（沿用 rev50→51 的参数口径，先读 `src/codist/impact_cone.py`）。
- 新占位：`reviews/PRD-0001.rev51.placeholder.json`、`reviews/ARCH-0001.rev52.placeholder.json`、`reviews/MILESTONES.rev35.placeholder.json`（用 `review_placeholder.make_placeholder`）。

## 收尾

八道门 exit 0：`prd check` / `arch check` / `milestones check --now <now>` / `plan --check` / `ledger verify --full` / `sources check` / `claims check --strict` / `impact_cone check --pair ...`。写 `dispatch/M10/PRD51/report.md`：F1–F6 逐条落地位置、7 条旧 case 的新旧命令对照与等价理由、无等价断言清单、新 seq/哈希、门禁输出、`git status` 只出现允许路径（`reqdiscuss/codist/*`、`prd/*`、`arch/*`、`docs/MILESTONES.draft.md`、`docs/plan.milestones.json`、`docs/PROGRESS.md`、`docs/prd-contract-baseline.json`、`reviews/*占位*`、`run/m10/*`、账本、报告）。做不下去写 `dispatch/M10/PRD51/blocked.md` 并停。
