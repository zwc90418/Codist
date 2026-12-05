# 第 10 轮 blocked（`fix-round-2026-11-04c`）：codex round10 的 P1-1 需要 operator 定口径

> **结论先行**：M2 重收口本身已完成（`closure check` → `gaps:[]`、`event_digest_matches:true`，
> 新 `milestone.closed` seq 134），三张图也已按授权注册。但 codex round10 给出 **P1-1**：
> 为让步骤命令解析而新增的 4 个“无 wiring 入口”重新声明了既有已注册 CLI 的创建者
> （`created_by`），与 `reviews/DRW-0005.rev5.md` 已关闭的“既有入口换属主”同类。
> 这条**不能在现有授权内干净修掉**：要么超出 override 预算（A 方案差 1 条、B 方案差 3 条，
> 且都要第 2 条重收口），要么动 `DRW-0001`（红线），要么由 operator 明确接受一种口径。
> 请选下面的 A/B/C/E。

## 1. 事实

| 新增入口 | 同签名既有已注册入口 | 新 `created_by` | 原创建者 |
|---|---|---|---|
| `DRW-0002` EP-09 `codist.plan --write` | `DRW-0001` rev25 EP-04（`plan --check`；同 `plan` CLI 家族） | T01 | T04 |
| `DRW-0002` EP-10 `codist.plan --check` | `DRW-0001` rev25 EP-04 | T01 | T04 |
| `DRW-0002` EP-11 `codist.milestones check` | `DRW-0001` rev25 EP-09（`milestones confirm`；同 CLI） | T05 | T06（EP-09）/ T04（plan/milestones 移交） |
| `DRW-0003` EP-03 `codist.ledger verify --full` | `DRW-0001` rev25 EP-02 | T07 | T01 |

- 这 4 个入口都**没有 wiring**，唯一目的是让已有步骤命令通过 `E_STEP_CMD_UNRESOLVED`
  （`codist.plan`/`codist.milestones`/`codist.ledger` 不在本图 `architecture.modules` 里；
  加模块会撞 `E_MODULE_UNREACHABLE` 或别的图的属主/移交账）。
- codex 的判据：REQ-58 的 `created_by` 表示创建者；“没有 wiring”不能把消费既有命令变成创建入口。
  当前 `audit` 不识别这个矛盾（所以 audit 仍是 0）。
- 受影响的已注册版本：`DRW-0002` rev22（seq 133）、`DRW-0003` rev14（seq 131）；两图都已冻结，
  要改必须各升一版 + 各一条新 `operator.override`。

## 2. 可选的干净修法与代价

**A（改工具 + 两图各一版）**：把 `@5` 的引用形式（`ref`）扩展成“可以引用**更早里程碑**的已注册入口，
不要求本图 handover 边”；然后 `DRW-0002` rev23、`DRW-0003` rev15 用 `ref{DRW-0001,25,EP-04/EP-02}`
替掉 EP-09/10/11/EP-03。代价：**2 条 override**（预算只剩 1 条）+ 一次契约/检查器改动（属于放宽引用依赖边，
需要 operator 同意），并要重跑 M2 收口（digest 会再变一次，需要第 2 条 `milestone.closed`，
超出“7 条 override + 1 条重收口”的授权）。

**B（给“本图已移交的图”补入口 + 两图各一版）**：`DRW-0002` 已把 `prd` 移交给 `DRW-0004`、
`DRW-0003` 已把 `drawing`/`ledger_core` 等移交给 `DRW-0008`；给 `DRW-0004` rev4 加 `plan --check` 入口、
给 `DRW-0008` rev5 加 `ledger verify --full` 入口，再让 `DRW-0002` rev23 / `DRW-0003` rev15 用 `ref` 指过去。
代价：**4 条 override**（两个被引用图 + 两个引用图）或至少 3 条（若只修 0003/0002 之一），远超预算；
还要重跑收口（第 2 条 `milestone.closed`）。

**C（operator 明确接受一种口径）**：写下“无 wiring 的入口允许 `created_by` 记**本图实际执行该命令的任务**，
`created_by` 只表示‘本图里谁认领这条命令’，不声称创建 CLI”；把这条写进 `docs/DRAWING-CODES.md` §8.16
与 `entry_authority` 的说明，并把当前 4 个入口保留（不用新 revision、不用新 override、收口不变）。
代价：改变 REQ-58 的 `created_by` 语义（需要 operator 的需求级确认），且以后所有图都按这个口径判。

**D（只改步骤命令，不改入口）**：把受影响的步骤改成 `unittest`（如 `tests.test_plan` / `tests.test_milestones` /
`tests.test_ledger_e2e`），删掉 4 个入口。**但 `DRW-0002` 的 AC-65 的 `verify.cmd` 就是
`{python} -m codist.plan --check`，仍必须有一个步骤原样执行它**；所以 D 只能解决 0003 与 0002 的部分步骤，
不能单独关闭 P1-1，且要两图各一版 + override。

**E（认账，下一轮）**：保留现状（M2 已收口、账本已写），把 P1-1 写进 `docs/TODO.md`（owner=operator，
到期=M2 后第一个维护轮），本轮报告如实写“有 1 条未处置 P1”。

## 3. 已经做完、不受这条影响的

- M2 重收口：`closure check --milestone M2` → `ok:true`、`gaps:[]`、`event_digest_matches:true`；
  `milestone.closed` seq **134**（`20bd7597…`），旧 seq 108 未动。
- 三张图：`DRW-0008` rev4（128/129）、`DRW-0003` rev14（130/131）、`DRW-0002` rev22（132/133）；
  audit 全 0、full check 幂等。
- codex round9 的三条 P1 已修（`649d4e5`）；round9b 抓到的“负数取值与缺值签名碰撞”已修（`34936b6`）；
  round10 的 P1-2（历史引用缺 md 时 @5 整链静默跳过）已修（`34936b6`，按**声明** schema fail-closed，
  @4 旧口径不变）。
- 账本 127 → 134（3 override + 3 validated + 1 重收口），全量 **1246 tests OK**，六道门禁全 exit 0。

## 4. 请选

- **A**：授权 2 条 override + 第 2 条 `milestone.closed` + 放宽“引用更早里程碑入口”的依赖边；
- **B**：授权 4 条 override + 第 2 条 `milestone.closed`；
- **C**：接受“无 wiring 入口的 `created_by` = 本图认领者”的口径，写进契约，保留现状；
- **E**：认账到下一轮（本轮报告记 1 条未处置 P1）。
