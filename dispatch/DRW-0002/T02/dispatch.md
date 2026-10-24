# 派工记录：DRW-0002 / T02

| 项 | 值 |
|---|---|
| 图纸 | `drawings/DRW-0002.md` **rev14** |
| drawing_hash | `953991a67afbe233a59d71fc13601a82f07255663434110d73bc982c7fba8c12` |
| 账本 | `drawing.validated` **seq 60** |
| 任务 | **T02**「属主派生与仓库级 OWNERS」（`depends_on: [T01]`） |
| 任务书 | `dispatch/DRW-0002/T02/prompt.md` |
| DSH 会话 | `session-bc7a68f4-e072-4238-b97a-66a855fcd71e` |
| 派工时刻 | 2026-10-24 18:20 +08（`10:20Z`） |
| 派工依据 | T01 复核通过（`T01/review.md`）；rev14 冻结、无待评项 |
| 前置基线 | `a6b5615` |

## 范围（只做这些）

- 交付 D-01…D-05；C-01…C-08 全部真跑并留收据；另加 §5 的 `scope_drift` 自审。
- 允许写：`src/codist/ownership.py`（新建）、`src/codist/scope_drift.py`、D-05 的 8 份夹具 + 3 份测试、`OWNERS.json`（由 full check 物化）。
- **书面例外一处**：`src/codist/drawing.py` 只许改顶部 import 与 `_commit()` 尾部一行（物化钩子）。理由：D-02 要求「任何一次 full check 物化」，组合根在 `drawing.py`，而 T02 的 authority 只有 `ownership#owner_of` / `scope_drift#check`。rev15 把该符号与 wiring 边补进合同（R15-1/R15-4）。
- 禁止：`prd/**`、`reqdiscuss/**`、`drawings/**`、`ledger/**`、共享夹具 `tests/support.py` 与 `tests/drawing_support.py`。

## 三条绑定约束（T01 复核留下）

1. `ownership.check_registration(block, findings)` 签名与名字固定（注册口第六项检查，只判不写）。
2. 码名与 fix 以 `docs/DRAWING-CODES.md` 为准，不新造。
3. 收据必须含 `scope_drift` 自审（在 `a6b5615` 的临时 worktree 里跑，避开"提交后 created 失效"的假阳性）。

## 派工后的验收

1. 收 `T02/receipt.md` 与最终报告（C→命令→退出码、变更文件、两处 hunk、提交哈希、自审结果）。
2. 督导复跑：`drawing check` 两图、`plan --check`、全量 `unittest`（≥470）、`ledger verify --full`，外加对 T02 diff 的 `scope_drift` 复核。
3. 通过则进 T03；失败只回退本任务改动，不改合同。
