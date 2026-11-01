# 修复轮 2 回执：里程碑 rev 从账本推导与 plan 钉 PRD rev12

> 任务书：`dispatch/M1-CLOSE/repair-2-2026-11-01.md`。
> 起点：`7d689e3`（任务书提交）；代码 + 测试提交 `486a4b9`，本收据与 confirm 派生物为第二个提交。
> 结论：R2-01…R2-05 全 0；`docs/plan.milestones.json` 从 PRD rev11 钉到 rev12；账本新增 `milestones.confirmed` seq=64、`object.rev = 2`；全量 850 OK（基线 847 + 3 条新用例）；`scope_drift` 只点名授权文件，没有第五个路径。
> 环境：Windows / PowerShell 7、`py -3.12`、`PYTHONPATH=<repo>/src`、`PYTHONIOENCODING=utf-8`；不联网、不装包、不 push。

## A. 改法：`object.rev` 从账本推导

`src/codist/milestones.py`：

- 新增纯函数 `next_rev(events)`：只取 `type == "milestones.confirmed"`、`object` 是对象且 `rev` 是 **≥1 的 int**（排除 `bool`）的事件，返回这些 `rev` 的最大值 +1；没有确认事件时返回 1。不是整数或小于 1 的值不参与推导——这类值只有篡改才会出现，正常写者（validator、本模块）不会产生。
- `main` 的 confirm 路径把原来丢弃的 `ledger.events()` 结果收进 `events`，`object` 改为 `{"kind": "milestone", "id": "PLAN", "rev": next_rev(events)}`，不再出现字面量 `rev: 1`。
- 删除字面量后，`milestones.confirmed` 的 rev 只有账本这一个来源；历史 12 条事件保持 `rev = 1` 不动（不重写历史），新事件从最大值 1 推到 2。

`tests/test_milestones.py`（只加 rev 用例，共 3 条）：

1. `test_empty_ledger_starts_at_one`：空事件表 → 1。
2. `test_rev_is_max_confirmed_plus_one`：非确认事件、rev 3/7 的确认事件混排 → 8（证明取最大值而不是计数）。
3. `test_consecutive_confirms_increment_rev`：临时账本连续 confirm 两次 → 两条事件 seq `[1, 2]`、`object.rev` `[1, 2]`。

**幂等性结论**：现有 confirm **不是幂等的**——每次成功都追加一条 `milestones.confirmed` 并递增 rev，即使草稿内容逐字未变。本轮保持该语义（任务书要求“如果现有语义是幂等则保持”，事实相反，故未新增去重）；第 3 条用例把“不重复追加”的反面钉住：两次 confirm 就是两条事件、两个 rev。若将来要做内容幂等，需要按 `prd.id/rev/hash + 里程碑内容哈希` 判重，属于 R7 的新能力，不在本授权内。

## B. 真仓库 confirm 与 plan 钉版

| 项 | confirm 前 | confirm 后 |
|---|---|---|
| `docs/plan.milestones.json` 的 `prd.id` | `PRD-0001` | `PRD-0001` |
| `prd.rev` | 11 | **12** |
| `prd.hash` | `975fdf07cbfeca0b659423aa93924c091e7f84458cb0db569a8cb8bdf3a8776e` | **`1eb25598c9a6d983fc1474fd0887932f764670d389f26c552c10b0ff1f29ea51`** |
| 文件 SHA-256 | `818bbcf7…a03cfa` | `d71644ab…d343d205` |
| 账本事件 | 12 条 `milestones.confirmed`，seq 2…54，`object.rev` 全是 1 | 新增 **seq=64**：`object = {"kind":"milestone","id":"PLAN","rev":2}`，`payload = {prd_id:"PRD-0001", prd_rev:12, milestone_count:6, requirement_count:61}` |

- plan 的 git diff 只有 `prd.hash` 与 `prd.rev` 两行；`milestones` 与 `requirement_milestone`（61 条 REQ→M 映射）逐字未变。
- `ledger verify --full` 退出 0：新事件接在 seq 63 之后，链完整。
- 图纸里“里程碑 rev2”从本轮起有可指认的事实：账本 seq 64 的 `object.rev = 2`（此前 12 条全是 1）。

## R2 表

| R | 命令 | 退出码 | 关键输出 |
|---|---|---|---|
| R2-01 | `{python} -m unittest tests.test_milestones` | 0 | `Ran 14 tests`，`OK`（原 11 + 3 条 rev 用例） |
| R2-02 | `{python} -m codist.milestones check` | 0 | 无输出（草稿全绿；confirm 前后各跑一次都是 0） |
| R2-03 | `{python} -m codist.milestones confirm docs/MILESTONES.draft.md` | 0 | `已写 docs\plan.milestones.json：6 个里程碑，61 条需求`；`账本事件 milestones.confirmed seq=64` |
| R2-04 | `{python} -m codist.plan --check` | 0 | `docs\PROGRESS.md 与派生结果一致` |
| R2-05 | `{python} -m unittest discover -s tests -t .` | 0 | `Ran 850 tests`，`OK`（847 基线 + 3 条新用例） |
| 附加 | `{python} -m codist.prd_revision scan` | 0 | `pass` |

## scope_drift

diff = `7d689e3..工作树`（含本收据，共 5 个文件）；判定图纸/任务取 `drawings/DRW-0001.md --task T06`（`milestones` 模块与 `tests/test_milestones.py` 的派生属主；plan 与 ledger 是校验器产物）：

```
git diff 7d689e3 --output=<临时>/repair2-round.diff
{python} -m codist.scope_drift check --diff <临时>/repair2-round.diff --drawing drawings/DRW-0001.md --task T06 --root .
```

结论：退出 **2**，findings 只点名**两个授权文件**，没有第五个路径：

| 路径 | finding |
|---|---|
| `docs/plan.milestones.json` | `E_OWNER_UNKNOWN`（`路径不属于任何已声明属主`）：它是 confirm 写的校验器产物，不是任务属主 |
| `ledger/current.jsonl` | `E_OWNER_UNKNOWN`（同上）：账本事件只由 validator 写 |
| `src/codist/milestones.py` | 无 finding（`milestones` 模块按 AC-78 派生给 DRW-0001/T06） |
| `tests/test_milestones.py` | 无 finding（模块测试按最长前缀归同一属主） |
| `dispatch/M1-CLOSE/repair-2-2026-11-01-receipt.md` | 无 finding（新增文件，不在别人前缀里） |

这两个 `E_OWNER_UNKNOWN` 是 `scope_drift` 的口径：`owner_of` 认得出 `validator` 产物（rule ⑤），但 `judge_file` 在 `repo_index` 里找不到任务属主时仍落到 `E_OWNER_UNKNOWN`。它们是本轮**被授权且只能由命令写**的文件，不是越界；工具能证的实质结论成立：diff 的路径集合恰好等于五个授权文件，`prd/**`、`drawings/**`、`reqdiscuss/**`、`docs/MILESTONES.draft.md` 与别的模块一个都没动。

## 剩余风险

1. **confirm 非幂等**：同一草稿重复 confirm 会继续追加事件、把 rev 推到 3、4……没有内容哈希去重。R7 的“写操作声明幂等键”在这一路径上仍缺；本轮只按任务书改 rev 来源，不扩语义。
2. **plan 漂移的根因只补了一半**：`milestones check` 仍只校验草稿，不校验落盘 plan；`plan --check` 只比 `docs/PROGRESS.md`。本轮把 plan 钉到 rev12 后二者一致，但下次 PRD 升 rev13 而无人重跑 confirm 时，同样的“草稿新、plan 旧”会再次静默出现。要关门禁需要在 `check` 里比对 plan 的 `prd.id/rev/hash`，那是新能力（M2）。
3. **rev 推导信任账本值**：`next_rev` 忽略非整数/小于 1 的 rev；正常写者不会产生这种值，链校验由 `ledger verify`/追加时的链校验兜住。若未来有第二个 validator 写 `milestones.confirmed`，推导仍会用最大值 +1，不会撞号，但会失去“只有 milestones.py 递增”的单一写者假设。
4. **`scope_drift` 对校验器产物一律报红**：`docs/plan.milestones.json`、`ledger/**` 在本命令下固定出 `E_OWNER_UNKNOWN`，本轮收据只能证明“只含授权文件”，不能让该命令退 0。这属于工具口径，未在本轮修改。
5. **未跑干净 clone**：全量 850 是在工作树里跑的；`ledger/HEAD.json` 仍不入库（本轮未动 `.gitignore`）。干净 clone 的复验沿用前一轮 `repair` 收据的 R-04 结论，本轮未重复。

repair2 回执结束。
