# A①-11 回执：DRW-0014 rev2（M4）

## 0. 结论与身份

| 项 | 值 |
|---|---|
| 图纸 | `drawings/DRW-0014.md` — **rev2**，`codist/drawing@7` |
| `drawing_hash` | `fa9746bdd75e739c17872e668dba41e7211e5632e0dc869fe49a389107dd2833`（前 8 位 `fa9746bd`） |
| md sha256 / 字节 | `55e297855b4df34b72eed2a45cd1cdf1d91b4b59ac472d3a1bb279ee772ef267` / `124242` |
| PRD pin | `PRD-0001` rev**33** `133accf162259510c299b9aa6e9f53af3bc6e1b913310a0cb1197e83be9c29a5` |
| ARCH pin | `ARCH-0001` rev**19** `9377c816663a4f264945071e4c75e271d3b6ceb62735f26d76ae5ea41d9cef2d` |
| 解冻授权 | `operator.override` 账本 seq273，`scope={drawing_id:"DRW-0014", revision:2}`（督导写，本 worker 未碰） |
| 评审记录 | `reviews/DRW-0014.rev2.review.json`（`codist/review@2`、`type=drawing`、`mode=delta`、`stage=已出图未开工`、`conclusion=pass`、`findings=[]`） |
| 结论 | `check --stage list` **0 finding**；`review check --type drawing --root .` 过；`%TEMP%` 副本 `--stage full` pass；目标模块 234 tests OK |

## 1. 4 条 findings 逐条处置

| # | 级别 | 真修 | 落点 |
|---|---|---|---|
| F1 | P1 | **如实收窄并写明边界**：T01/X-02 不再声称 arch 注册链会拒绝“回滚缺影响面记录”。arch schema 只判 `rollback_of` 与签字（`E_ARCH_CONFIRMATION_MISSING`）；影响面缺失由 T05 影响面门在 `(prd_rev,arch_rev)` 对上按 `E_IMPACT_MISSING`/major 挡住下游。T01/D-05 与 `must_not` 同步写清“不在 arch 注册链的 rollback 判据里”。没有删测试/断言；这是把不成立的断言改成可复核的事实边界 | `T01/X-02`、`T01/D-05`、`T01/must_not` |
| F2 | P1 | **改成真实覆盖**：T05/X-03、T07/X-02、T07/D-05 统一成“三档×四通道×两个被 hold 阻塞的制品（里程碑确认/图纸注册）”；PRD/ARCH 自身注册由 `POINTS` 闭集与 `tests.test_prd_registration`、`tests.test_arch_register` 两个既有注册入口测试复跑证明；T07/C-02 实跑三个模块（38 tests OK）。不再声称“四类制品矩阵” | `T05/X-03`、`T05/D-07`、`T05/step C-03`、`T07/X-02`、`T07/D-05`、`T07/step C-02` |
| F3 | P2 | **按实际调用点重接**：W-25 改为 `dispatch#impact_gate → arch_impact#check_hold`，W-26 改为 `closure#_impact_hold_findings → arch_impact#check_hold`；新增 EP-14/EP-15 与 W-38…W-41，走真实 `flow dispatch → dispatch.once → dispatch.impact_gate` 与 `closure check → _impact_hold_findings`。EP-14 直接接 `dispatch.once`，**不新声明 `flow` 模块**，避免再造跨图属主；W-38…W-41 正反例各自绑定 | `W-25`、`W-26`、`EP-14/EP-15`、`W-38…W-41` |
| F4 | P2 | **绑不可变事实**：T01/C-05、T02/C-04、T08/C-02 改读不可变快照 `arch/ARCH-0001.rev19.md`；T01/C-04、T08/C-03 的 `arch rebuild` 改 `--dry-run`，不写 `arch/`；T08/C-15 明确只验当前 pin 的 PRD rev33，不再冒充历史 rev19 | 三个 `run.cmd`、`T01/X-05`、`T02/X-04`、`T08/X-02`、`T08/X-15` |

没有删任何 case / 交付物 / wiring 边；步骤 42→44（T08 新增 C-16/C-17），交付物 45→48
（T07 新增两个既有注册测试的交付物），wiring 37→41（修正 2 条方向 + 新增 4 条），入口 13→15。

## 2. `ledger#main` 双属主怎么解的

- **选择“把该模块的声明交给 T07”**，不选“改 T08 的声明为集成/复跑”：T07 的 D-02 交付
  `src/codist/ledger_core.py`，是 ledger 模块真正的实现方；T08 只做集成门禁与离线复跑。
- 操作：T08 的 `declarations.authority_of` 删除 `ledger#main`；T07 增加 `ledger#main`
  （连同既有 `ledger_core#verify_events`、`drawing_codes#drawing_finding`）。W-31 的
  `from: ledger#main` 保留，`E_ORPHAN_AUTHORITY` 不出现。
- 结果：`probe-final.json` 只剩 `E_PLACEHOLDER_MISSING`（评审记录落盘前）；
  `%TEMP%` 副本 `DRW-0014 --stage full` **pass**、`DRW-0001 --stage full` exit 0，
  **`E_OWNER_DUPLICATE` 归零**（`run/04-full-copy.out` 有 copy_root、两条 exit）。

## 3. `@7` 各批 finding 的清零过程与计数

| 批 | 状态 | finding 数 | 主要码 |
|---|---|---|---|
| 0 | 督导探针（schema→@7、revision→2） | **223** | `E_STEP_INTENT` 126、`E_DELIVERABLE_INDEX` 45、`E_WIRING_NO_NEGATIVE_CODE` 37、`W_WIRING_NEGATIVE_REUSED` 12、`E_PRD_HASH_MISMATCH`/`E_ARCH_STALE`/`E_PLACEHOLDER_MISSING` 各 1（原文 `dispatch/A1-DRW-0014/probe-rev2.json`） |
| A | 首轮改 schema/pin/layers/步骤三件套/交付物索引/negative.error_code 后 | **96** | `E_ARTIFACT_UNUSED` 37、`E_CMD_NOT_PORTABLE` 32、`E_WIRING_DANGLING` 6、`W_ORDER_DECLARED_ONLY` 6、`W_WIRING_NEGATIVE_REUSED` 4、其余 11（`run/probe-1.json`） |
| B | 交付物改用 infrastructure；测试负例加 `{python} -m unittest`；authority 节点补齐 | **35** | `E_CMD_NOT_PORTABLE` 29、`E_WIRING_DANGLING` 1、`E_RESOLUTION_ORDER` 1、`E_ENTRY_CROSS_AUTHORITY` 1、其余 3（`run/probe-2.json`） |
| C | 去掉 W-33 的旧 `closure#impact_hold`，改 W-34；EP-06 resolution_by 收敛 | **2** | `E_DRY_RUN_OPEN`、`E_PLACEHOLDER_MISSING`（`run/probe-3.json`） |
| D | 新增 T07 注册测试交付物 / C-14 改目标模块 / BOM 修正 | **4 → 2 → 1** | `E_CREATED_COVERAGE` 2、BOM 1（`probe-4.json`、`probe-5.json`、`probe-6.json`） |
| E | 写 `## rev2 干跑`、44 步/41 负例、G-1…G-6 | **1** | 只剩 `E_PLACEHOLDER_MISSING`（`probe-7.json`…`probe-final.json`） |
| F | 落 `reviews/DRW-0014.rev2.review.json` | **0** | `run/01-check-list.out` = `pass` |

## 4. 重钉 pin 与哈希

- `prd.rev` / `prd.hash` → `33` / `133accf1…c29a5`；8 个任务的 `traces.prd` 同步。
- `architecture.arch` → `{arch_id:"ARCH-0001", revision:19, hash:"9377c816…cef2d"}`。
- `layers` 六层按 ARCH rev19：domain→[]、service→[domain]、io→[domain]、
  cli→[service,domain,io]、adapter→[io,domain]、agent→[cli,service]；22 个模块 id 都在 ARCH rev19。
- `drawing_hash = fa9746bd…`；md sha256 / 字节 = `55e29785…` / `124242`；
  `confirmation.drawing_hash` 与重算值一致。

## 5. 干跑

- 位置：`dispatch/DRW-0014/dry-run.md` 的 `## rev2 干跑`。
- 步骤：**44/44** 全跑；43 步 exit 0，C-11 在评审记录落盘前按设计 exit 2（G-1）；
  落盘后同一命令 `run/01-check-list.out` = `pass`。逐命令输出在 `run/dryrun/`。
- 接线：**41/41** 条 wiring 的 `negative` 实跑，exit 与 `negative.expect_exit` 逐条相等
  （`run/negatives/summary.json`、`run/negatives/W-*.out`）。
- 缺口：**6 条（G-1…G-6）**，逐条处置，处置行无「未决/待办/TODO/open」：
  G-1 C-11 顺序事实；G-2 真实 plan 过期 → `plan-fixture` 等价命令；G-3 真实 claims 漂移 →
  `tests.test_claims_strict` 等价命令；G-4 `drawing_arch_pin` 不在 ARCH rev19 modules →
  `infrastructure{owner:T05}`；G-5 全量套件不在本 worker 轮内 → C-14 跑 17 条 AC 目标模块；
  G-6 F3 新增 EP-14/EP-15 与 W-38…W-41 的走查。
- 旧命令失效映射：`arch rebuild` → `--dry-run`（不写 `arch/`）；`plan --check` 真实根 →
  `--root dispatch/A1-DRW-0014/run/plan-fixture`；`claims check --strict` 真实根 →
  `unittest tests.test_claims_strict`；`unittest discover` → 17 条 AC 目标模块。

## 6. 自评审轮数与最终计数

| 轮 | 结论 | P0 | P1 | P2 | P3 | 说明 |
|---|---|---|---|---|---|---|
| r1 | `pass` | 0 | 0 | 0 | 0 | codex gpt-6-astra / high / read-only，exit 0；`findings: 0` |

`codex-r1.md` 全文 4 行：`conclusion: pass` / `P0=0 P1=0 P2=0 P3=0` / `findings: 0`。
评审者只读、未跑测试套件；评审记录 `reviews/DRW-0014.rev2.review.json` 已落盘，
之后图纸与干跑记录未再改一个字节。

## 7. 没登记的拒绝码（不伪造）

本轮真实遇到、但**不在** `code_registry.KNOWN_REJECT_CODES` 的码：

| 真码 | 出处 | 处置 |
|---|---|---|
| `E_PROGRESS_STALE` | 真实仓库 `plan --check`（`docs/PROGRESS.md` 在 seq273 后过期） | 未写进 `error_code`；G-2 换 `plan-fixture` 的已登记 `E_DOC_BOM` 作为负例 |
| `E_CLAIM_SHAPE` / `E_CLAIM_STALE` / `E_CLAIM_UNDECIDED` / `E_REQ_NO_CLAIM` | 真实仓库 `claims check --strict`（M7 条款漂移） | 未写进 `error_code`；G-3 换 `unittest tests.test_claims_strict` 等价命令；W-09 入口负例用已登记 `E_USAGE` |
| `E_PROGRESS_STALE`（同） | T08/C-05 原始真实根命令 | 同上 |

41 条 wiring 的 `error_code` 全部在 `KNOWN_REJECT_CODES` 内（已逐条核）；
12 组 `W_WIRING_NEGATIVE_REUSED` 已用 method 级命令或 `negative_case` 的「同一条命令」说明消掉，
最终 0 warning。

## 8. 硬规矩自查

- **没注册**：没在真账本上跑 `drawing check --stage full`，没写 `drawing.validated`/`REGISTRY`，
  没写 `drawings/DRW-0014.rev2.json`；注册由督导执行。
- **没 Git 写**：只有 `git show` / `git status` / `git diff` 只读调用；没有 add/commit/checkout。
- **没碰账本**：`ledger/current.jsonl` 的 `M` 是本轮开始前督导写的 `operator.override` seq273；
  没有写 `gates.log`（不存在，未创建）。
- **只写了四类路径**：`drawings/DRW-0014.md`、`dispatch/DRW-0014/dry-run.md`、
  `dispatch/A1-DRW-0014/**`、`reviews/DRW-0014.rev2.review.json`。`src/`、`tests/`、`prd/`、
  `arch/`、`ledger/`、其它图纸、债务 JSON、`docs/PROGRESS.md` 的 `git status` 计数为 0。
- **`--stage full` 只在副本**：`%TEMP%\d14-final-*` 整仓子集里 DRW-0014 pass、DRW-0001 exit 0；
  `run/04-full-copy.out`。
- **目标模块测试**：234 tests `OK`（`run/05-target-tests.out`，exit 0）；全量套件由督导注册后跑。
- **落盘冻结**：评审记录写于 `2026-11-18T07:29:00+08:00`；`drawings/DRW-0014.md`（124242 字节）
  与 `dispatch/DRW-0014/dry-run.md`（15768 字节）此后未再改。
