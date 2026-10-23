# 当前问题排查（2026-10-23 18:40 · PRD rev9 注册之后）

> 目的：operator 要求把"现在还有哪些问题"一次交代清楚。每条给现状、归宿与状态。
> 这份表只记未关闭项；已关闭项写在末尾的"已关闭"一节，避免下次从头再查。

## 未关闭

| # | 问题 | 现状（可复核） | 归宿 | 状态 |
|---|---|---|---|---|
| 1 | rev23 两路评审判「不能收」的 5 条 p1：`forced` 后门、`created` 死类、`modified` 只认围栏、C-17/C-18 共用模块且漏 `cf6bf27`/`b097631`、`b786728` 在注册之后提交 | 原文在 `dispatch/DRW-0001/review-rev23/`；rev23 已入库但不收 | DRW-0001 **rev24**（等 0002 的机制落地后） | 未修 |
| 2 | `forced` 是绕过 `writes` 收紧的后门，可认领任意 `src/**` | 图纸 rev23 `T03.declarations.forced`；`scope_drift.py:304-340/425-426` | 0002 T01/T02 删 `forced`，换闭集 + OWNERS | 未修 |
| 3 | 入口级测试（`test_cli_exit`、`test_scope_reverse`）没有属主 | REQ-51 只给了 `tests/test_<模块>_*.py`；rev23 把 `tests/test_*.py` 一律禁认领 | 0002 T02：仓库级 OWNERS 表 | 未修 |
| 4 | `created` 在注册态是死码（没传 `head_paths`），补丁态又通过 `git ls-tree` 读 HEAD，违反"不读 git" | reviewer-2 P1-2/P1-3；rev23 回执 §6 自认 | 0002 T01：闭集 + `created` 的授权分支或删除 | 未修 |
| 5 | `modified` 只判"`+` 行是否在围栏里"，纯删除与围栏内改任意字段都能过 | reviewer-1 p1-2 | 0002 T01：判定目标字段/行区间并覆盖纯删除 | 未修 |
| 6 | C-17/C-18 共用 `tests.test_scope_reverse`，且清单缺 `cf6bf27`/`b097631`；"一条 C 一条可复跑命令"不满足 | rev23 回执 §3/§6 自认；reviewer-1 d-P1-2 | rev24：拆模块或合并，并把两条提交纳入清单 | 未修 |
| 7 | `b786728`（代码）在注册提交 `e7c3fc4` 之后 71 秒才提交，"登记即冻结"被违反 | `git log --format='%h %ci %s' -6`；reviewer-2 P1 | rev24 用新 rev 重新登记，旧 rev 冻结 | 未修 |
| 8 | `confirmation.at` 写的是"拟写盘时刻"而不是真实注册时刻 | rev23 图纸 `confirmation.at`；reviewer-1 | rev24：用真实时刻，并由校验器写 | 未修 |
| 9 | `docs/PROGRESS.md` 现在显示「M1 覆盖 0/61」 | 001 钉 PRD rev8，rev9 已注册；覆盖按当前 PRD 算 | rev24 重钉 rev9 后自动恢复 | 过渡态 |
| 10 | DRW-0002 尚未画；M1 未覆盖的 REQ 需要它认领 | M1 = 32 条（+REQ-60/61）；001 只覆盖一部分 | 本文件同批起草 | 进行中 |
| 11 | M1 的正式收口门禁（`close check --milestone M1`）在 DRW-0003（M2 首图），M1 的 `milestone.closed` 要等它 | 记录 #12/#19 的已定归属 | 收口顺序单独确认 | 待排期 |
| 12 | `docs/HANDOFF-SUPERVISOR.md` §3 快照过时（HEAD、账本 42、PRD rev9、61 REQ、warning 24、`sources --prd` 已转绿） | 见本文件"已关闭" | 已随本文件更新 §3 | 本轮修 |
| 13 | rev23 的两路评审是"两个 DSH"，违反 2026-10-23 新规 | `review-rev23/reviewer-{1,2}.md` | 不追溯；0002 起按三路（claude + codex + 1 DSH） | 已改流程 |
| 14 | `prd check` 有 24 条 warning：15 条原有 + 9 条新 AC 指向还没写的测试 | `E_AC_UNREACHABLE`，退 0 | 随对应测试落地自然消失 | 预期 |

## 已关闭（本轮）

| 项 | 结果 |
|---|---|
| PRD rev9 注册 | 账本 seq 41，61 REQ / 80 AC，hash `21ee469d…` |
| 里程碑 rev | seq 42：M2 改名「变更、预算与收口」并入 56/58/59；60/61 入 M1；57 入 M4；M1 32 条、M2 8 条、M4 8 条 |
| U-13 / U-14 | 按督导建议裁决：`created_by` 不变、加可选 `resolution_by`；`doctor` 加凭据三态探测。记录 v5 #17/#18，PRD `undecided[]` 已空 |
| 锚点账本 | 232 → 232，11 条 `to_prd` 翻转成 `prd`，`sources check --prd` 由红 12 转 0 |
| 评审通道 | 交接书 §9 改成 claude + codex + 1 DSH，claude 缺席退两路；claude 超时给到 30 分钟 |
| 全量测试 | 446 OK（PRD rev9 与里程碑 rev 之后复跑） |

## 门禁快照（本文件写时）

| 门禁 | 结果 |
|---|---|
| `prd check` | 0（24 warn） |
| `sources check` / `--prd` | 0 / 0 |
| `milestones check` | 0 |
| `plan --check` | 0 |
| `drawing check`（DRW-0001） | pass（钉 rev8） |
| `ledger verify --full` | 0（42 事件） |
| `unittest discover` | 446 OK |
