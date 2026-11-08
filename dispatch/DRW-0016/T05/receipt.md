# DRW-0016 / T05 收据：上游 pin 与里程碑确认（REQ-114 / AC-138）

> 图纸：`drawings/DRW-0016.md` T05（`touches: output`，`authority_of: milestones#check`）。
> PRD：PRD-0001 rev28（`6a8772192b1b926b5db773b6976c300858244e115109a4b441e2c163542603ff`）。
> 本文件只记**实际跑过**的命令与退出码；逐条输出全文见 `exit_commands.txt`。

## 1. 合同里的两条步骤

| 步骤 | 命令 | 期望 | 实际 |
|---|---|---|---|
| C-01（AC-138 c1…c6） | `py -3 -m unittest tests.test_audit_fixes.UpstreamPin -v` | 0 | **0**（6/6 ok） |
| C-02（计划 pin 与账本不一致） | `py -3 -m codist.milestones check --root tests/fixtures/audit/stale-prd` | 2 | **2**（`E_MS_PRD_MISMATCH /prd/rev`） |

C-02 变体（D-03 的「账本不可读」）：`--root tests/fixtures/audit/stale-prd-ledger-broken`
→ **2**（stderr 首行 `E_SEGMENT_TAMPERED: current.jsonl seq=1: 当前段缺失`）。

## 2. 退出条件（四条，全部实跑）

| # | 命令 | 期望 | 实际 |
|---|---|---|---|
| 1 | `py -3 -m unittest tests.test_audit_fixes.UpstreamPin -v` | 0 | **0** |
| 2 | `py -3 -m unittest tests.test_milestones_confirm tests.test_anchor_baseline tests.test_prd_registration` | 0 | **0**（59 tests OK） |
| 3 | `py -3 -m codist.milestones check --root .` | 0 | **0** |
| 4 | `py -3 -m codist.prd check prd/PRD-0001.md` | 0 | **0**（10 条 `E_AC_UNREACHABLE` 均为 warn，退出码语义不变） |

回归（既有门跑在改动后的代码上）：`tests.test_milestones test_prd_register test_sources
test_milestone_arch_gate test_milestone_hold test_audit_impact_channel` → **0**。

## 3. 三方 pin 对照表（真实仓库，只读）

| 口径 | 来源 | revision | hash | 账本 seq |
|---|---|---|---|---|
| PRD 账本 | `prd.registered` | rev27 | `7b6cda073dbb4f1e0bc72891fb942e5edecd142f4ae010f2c8dc5df5cbea93c4` | 202 |
| ARCH 账本 | `arch.registered` | rev13 | `a5482b66781028a05618c78ad045aca1226bf56719a7fd2916139173e02c1741`（prd pin rev27 `7b6cda07…`） | 203 |
| PRD 账本 | `prd.registered` | rev28 | `6a8772192b1b926b5db773b6976c300858244e115109a4b441e2c163542603ff` | 205 |
| ARCH 账本 | `arch.registered` | rev14 | `95b368277f247de1aa86a8e26c782bcef71dd830fce4fc486a714e98a2441667`（prd pin rev28 `6a877219…`） | 206 |
| 已确认计划 | `docs/plan.milestones.json` | rev28 | `6a877219…`（= 205 / 206） | — |
| 计划工作稿 | `docs/MILESTONES.draft.md` | rev28 | `6a877219…` | — |
| PRD 工作稿 | `prd/PRD-0001.md` | rev28 | `6a877219…` | — |

三方（PRD 账本 / ARCH 注册事件 / 计划）在真实仓库上逐字一致，所以退出条件 3、4 退 0。
表由 `dispatch/DRW-0016/T05/pin_table.py` 现场打印（只读账本与文件）。

## 4. 改了什么（判据落在哪）

| 文件 | 改动 |
|---|---|
| `src/codist/milestones.py` | 新增 `registered_prd` / `upstream_pin_findings`（`_working_draft_findings`、`_arch_pin_findings`）：计划 pin 只认账本里**已注册的那一版**；工作稿与它引用的已注册版本不一致即拒；ARCH 注册事件的 `prd` pin 与 PRD 账本逐对核；任一侧读不到即拒。`check` 与 `confirm` 都走这份判定，`check` 因此**只读但读账本**（半账本带码拒）。 |
| `src/codist/sources.py` | `VERDICT_RANK`：判定只许升不许降（`prd` → `to_prd` / `out_of_scope` / `merged` / 未决都拒；`retired` 与 `out_of_scope` 同级）。新增 `registration_baseline(root)`：基线缺失 / 不可读 / 锚点消失 / 降级一律拒（判不了即拒）。 |
| `src/codist/prd.py` | `register_file` 的新版本分支接上 `registration_baseline`（B4 的断点：以前只调 `gate_findings`）。重放已注册版本不受影响（ratchet）。 |

新增/补齐的测试：

- `tests/test_audit_fixes.py::UpstreamPin`：c1…c6 六条真断言（不再 `_pending`）。
- `tests/test_milestones_confirm.py`（20 条）：纯判定逐条反例 + `check`/`confirm` 的 CLI 面。
- `tests/test_prd_registration.py`（10 条）：注册门的单调基线（绿路径、删锚点、降级、基线缺失/不可读/schema 错、重放、未采用 reqdiscuss）。
- `tests/test_anchor_baseline.py::VerdictRankTest`（7 条）：判定强度的正反向。
- `tests/fixtures/audit/stale-prd/` 与 `stale-prd-ledger-broken/`：由 `dispatch/DRW-0016/T05/make_fixtures.py` 生成（幂等）。

## 5. B5 复现（这条夹具不是随手编的坏 JSON）

`tests/fixtures/audit/stale-prd` 的构造：`prd/PRD-0001.md` 是 **rev2**，`docs/MILESTONES.draft.md`
的 `prd{id,rev,hash}` 与这份 rev2 工作稿**逐字吻合**，账本只注册了 **rev1**。

- 旧实现（`git archive HEAD` 解到临时目录后跑同一夹具）：`codist.milestones check --root <夹具>` → **exit 0**（只比计划与工作稿，未注册内容被当成上游事实）；
- 本实现：**exit 2**，`E_MS_PRD_MISMATCH /prd/rev: PRD-0001 rev2 不在账本已注册版本 [1] 里`。

## 6. 行为变化与理由（不是顺手改的）

1. **`codist.milestones check` 现在读账本**（REQ-114 c5 要求确认读账本；图纸 C-02 又要求
   `check --root …stale-prd` 退 2，只有读账本才能判）。因此
   `tests/test_cli_exit.py::test_milestones_check_does_not_read_ledger` 改写为
   `test_milestones_check_reads_the_registered_pin`，`milestones check` 进 `LEDGER_COMMANDS`
   （半账本必须带码拒）。这是合同要求的方向，不是放宽。
2. **没有 `reqdiscuss/` 的项目不受注册新门影响**（未采用 ≠ 通过）；采用了但**没有**基线时
   按「判不了即拒」处理（与 `sources check --prd` 同口径，B4 的原文是「接上单调基线」）。
3. 全部发生在既有的码表内：新判定复用 `E_MS_PRD_MISMATCH` / `E_ANCHOR_MISSING`，
   没有发明新码、没有改 `docs/` 的码表文档。

## 7. 没有做的事（留给督导判）

- 未 `git add` / `git commit`；未改 `prd/`、`arch/`、`drawings/`、真实 `ledger/`、
  `reviews/`、`docs/`、`dispatch/AUDIT-2026-11-08/`、其它任务的 `dispatch/DRW-0016/T0[1-4]/`。
- 未自判通过：AC-138 的 `verified` 归收口（`codist.closure`），由督导/评审复核。
