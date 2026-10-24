# M1 收口：manual AC 人工判定记录（**已签 9 条** · 2026-10-25）

> **状态：operator 2026-10-25 指令"你代我签"，督导按"有机器证据才签"的原则签了 9 条**，记录在 `dispatch/M1/manual.jsonl`（`by = operator（代签：supervisor，2026-10-25 指令）`）。
> 未签 **1 条**：AC-57（术语表，REQ-52）——`prd_checks` 里没有该判定，属 T08 交付面；不签就是"不签"，不用 DEC 冒充。
> 延后 **2 条**：AC-02→M5、AC-61→M3，写进 `docs/closure/M1.json` 的 `ac_deferred[]`。
> 本图 M1 的收口状态以 `docs/closure/M1.json` 为准（当前 `status: incomplete`）。

## 0. 已签与未签（2026-10-25）

| AC | 判词 | 依据（都会复跑） |
|---|---|---|
| AC-05 | pass | `tests.test_ledger_capability_denied`（4 条：拒绝必留痕）+ `ledger_store._record_denial` |
| AC-07 | pass | 删 HEAD → `recover` 0 条 `system.recovered`；改坏 HEAD → 恰 1 条；`verify` 0 |
| AC-33 | pass | `tests.test_drawing_checks`（缺 `deliverables` → `E_FIELD_MISSING`） |
| AC-34 | pass | `drawing check tests/fixtures/declarations/missing-scope.md --stage full` → 2，只有 `E_SCOPE_EMPTY` |
| AC-37 | pass | `tests.test_drawing_contract`（缺 `capability_ref` → `E_CONFIRMATION_BY_INVALID`） |
| AC-54 | pass | `tests.test_prd_revision`（旧钉版放行 / 升版仍钉旧版被拒 / 钉最新通过） |
| AC-58 | pass | `tests.test_contract_checklist`（无认领 / `intent` / `prerequisite` 三面） |
| AC-59 | pass | `tests.test_drawing_relations` + 夹具退 2 首行 `E_STEP_USES_LATER_ENTRYPOINT` |
| AC-60 | pass | `tests.test_drawing_relations`（缺失/未处置/多表从严/稿次 token）+ rev15 首签真跑 |
| AC-57 | **未签** | T08 未交付：`E_TERM_UNDEFINED` 不存在 |



> 督导起草，**签字只能是 operator 本人**。未签的条目不得计入 M1 收口。
> 来源：`prd/PRD-0001.md` rev11 的 `acceptance[]` 里 `verify.kind == manual`，且所在 REQ 属 M1 —— 共 **12 条**。
> 其中 **AC-02→M5、AC-61→M3** 已由 AC-72 L1（rev11）许可延后，写进 `docs/closure/M1.json` 的 `ac_deferred[]`，**不要求人工签字**；余下 **10 条**要签。
> 记录落点与形状见 §3（G-18：合同未定义，暂按本文件建议；T04 交付后以它为准）。

## 1. 十条待签（operator 在"判词/签字/时间"三列填）

| AC | 判什么（一句话） | 督导建议判词 | 现在能真做吗 | 判词 | 签字 | 时间 |
|---|---|---|---|---|---|---|
| AC-05 | worker 越权追加 `prd.registered` 被拒，**且拒绝留痕** | **不能签（缺口）** | 否：拒绝只抛 `E_CAPABILITY`，账本无 `capability.denied` 事件 | | | |
| AC-07 | 删 `HEAD.json` 冷启动不写 `system.recovered`；`HEAD.last_hash` 与链不符才写 | pass | **是（我已干跑）** | | | |
| AC-33 | 任务缺 `deliverables` → `E_FIELD_MISSING`，不落 rev 产物 | pass | 是（单测在，CLI 可复现） | | | |
| AC-34 | 缺 `scope` → 只报结构错，不夹带语义错，不落产物 | pass | **是（我已跑夹具）** | | | |
| AC-37 | supervisor 代确认缺 `capability_ref` → `E_CONFIRMATION_BY_INVALID` | pass | 是（单测在，夹具另需一份） | | | |
| AC-54 | PRD 升版后，钉旧版本的已注册图纸仍通过；升 rev 必须钉新版 | 待 T05/T10 | 否：PRD 版本绑定未交付 | | | |
| AC-57 | PRD 里出现 glossary 未定义术语 → `E_TERM_UNDEFINED` 并点名 | 待 T08 | 否：术语检查未交付 | | | |
| AC-58 | 字段无 REQ 认领 / `intent` 越界 / `prerequisite` 越界，三者都拒 | 待 T04 | 否：认领与八问未交付 | | | |
| AC-59 | 步骤用到后置任务创建的入口 → `E_STEP_USES_LATER_ENTRYPOINT` | 待 T07 | 否：关系层未交付 | | | |
| AC-60 | 无干跑记录 / 缺口未处置 → `E_DRY_RUN_MISSING` / `E_DRY_RUN_OPEN` | 待 T07 | 否：干跑门禁未交付 | | | |

两条延后（不进签字表，只进 `ac_deferred[]`）：

| AC | 为什么不能在 M1 验 | destination | owner |
|---|---|---|---|
| AC-02 | 步骤要求"启动督导跑一个 tick"，M1 没有督导循环 | M5 | supervisor |
| AC-61 | 步骤要求 `task.accepted` 状态链，M1 没有状态机 | M3 | supervisor |

## 2. 已跑过的证据（2026-10-24，只读真仓库 / 写只在临时副本）

**AC-07** —— 两份临时副本，各复制 `ledger/`：

```
A 删 ledger/HEAD.json → python -m codist.ledger recover --root <副本>
  exit 0；system.recovered 0 → 0（冷启动只重建缓存，不写事件）✓
B 把 HEAD.json 的 last_hash 改成 64 个 0 → python -m codist.ledger recover --root <副本>
  exit 0；system.recovered 0 → 1（只写一条）✓；随后 verify --full exit 0 ✓
```

**AC-34** —— 真仓库夹具，只读：

```
python -m codist.drawing check tests/fixtures/declarations/missing-scope.md --stage full
→ exit 2，只有一条 E_SCOPE_EMPTY；无语义错夹带；未写任何 rev 产物 ✓
```

**AC-37 / AC-33** —— 现有断言（可现场复跑）：

```
python -m unittest tests.test_drawing_contract     # 188、199 行断言 E_CONFIRMATION_BY_INVALID
python -m unittest tests.test_drawing_checks       # test_missing_deliverables 断言 E_FIELD_MISSING
```

**AC-05** —— 缺口已确认：

- `ledger.append()` 遇角色不符直接抛 `E_CAPABILITY`，**不写任何事件**；`codist.ledger` 只有 `rotate / verify / recover`，没有 append 入口。
- 结论：AC-05 的"拒绝本身留痕"今天**不成立**。归宿：DRW-0001 **rev24** 的 `capability.denied` 事件（事件闭集 31→33）。在 rev24 之前 AC-05 不能签 pass。

## 3. 记录形状（建议）

`dispatch/M1/manual.jsonl`，一行一条，UTF-8 无 BOM：

```json
{"ac_id":"AC-07","verdict":"pass","by":"operator","at":"2026-10-24T18:00:00+08:00",
 "steps":["删 HEAD.json → recover：0 条 system.recovered","改坏 last_hash → recover：+1 条","verify --full 退 0"],
 "evidence":["dispatch/M1-CLOSE/manual-evidence/AC-07.log"],
 "note":"临时副本执行，真仓库字节未变"}
```

字段最小集：`ac_id` / `verdict`（`pass|fail|deferred`）/ `by` / `at` / `steps` / `evidence`。缺任一项即视为未记录。

## 4. 签字顺序（建议）

1. 先签**今天就能真做**的三条：AC-07、AC-34、AC-37（+ AC-33 复跑一次 CLI）。
2. T04/T05/T07/T08 收口后补齐 AC-58 / AC-54 / AC-59 / AC-60 / AC-57；每签一条，判词写"当时跑的命令 + 退出码"。
3. **AC-05 等 0001 rev24**；rev24 不落地则 M1 不收口（这条是硬阻塞，不是"待办"）。
