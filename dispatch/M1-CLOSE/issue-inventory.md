# 当前问题排查（2026-10-23 23:21 · PRD rev11、DRW-0002 rev11 注册之后）

> 目的：operator 要求把"现在还有哪些问题"一次交代清楚。每条给现状、归宿与状态。
> 这份表只记未关闭项；已关闭项写在末尾的"已关闭"一节，避免下次从头再查。

## 未关闭

| # | 问题 | 现状（可复核） | 归宿 | 状态 |
|---|---|---|---|---|
| 1 | rev23 两路评审判「不能收」的 5 条 p1：`forced` 后门、`created` 死类、`modified` 只认围栏、C-17/C-18 共用模块且漏 `cf6bf27`/`b097631`、`b786728` 在注册之后提交 | 原文在 `dispatch/DRW-0001/review-rev23/`；rev23 已入库但不收 | DRW-0001 **rev24**（等 0002 的机制落地） | 未修 |
| 2 | `forced` 是绕过 `writes` 收紧的后门，可认领任意 `src/**` | rev23 `T03.declarations.forced`；`scope_drift.py:304-340/425-426` | 0002 T01/T02 删 `forced`，换闭集 + OWNERS | 0002 rev10 已写，待施工 |
| 3 | 入口级测试（`test_cli_exit`、`test_scope_reverse`）没有属主 | REQ-51 只给了 `tests/test_<模块>_*.py`；rev23 把 `tests/test_*.py` 一律禁认领 | 0002 T02：仓库级 OWNERS（30 条） | 0002 rev10 已写 |
| 4 | `created` 在注册态是死码（没传 `head_paths`），补丁态又通过 `git ls-tree` 读 HEAD | reviewer-2 P1-2/P1-3；rev23 回执 §6 自认 | 0002 T01：闭集 + `--baseline`，不读 git | 0002 rev10 已写 |
| 5 | `modified` 只判"`+` 行是否在围栏里"，纯删除与围栏内改任意字段都能过 | reviewer-1 p1-2 | 0002 T01：判定目标字段/行区间并覆盖纯删除 | 0002 rev10 已写 |
| 6 | C-17/C-18 共用 `tests.test_scope_reverse`，且清单缺 `cf6bf27`/`b097631` | rev23 回执 §3/§6 自认；reviewer-1 d-P1-2 | rev24：拆模块或合并，并把两条提交纳入清单 | 未修 |
| 7 | `b786728`（代码）在注册提交 `e7c3fc4` 之后 71 秒才提交 | `git log --format='%h %ci %s' -6`；reviewer-2 P1 | rev24 用新 rev 重新登记，旧 rev 冻结 | 未修 |
| 8 | `confirmation.at` 写的是"拟写盘时刻"而不是真实注册时刻 | rev23 图纸 `confirmation.at`；reviewer-1 | rev24：用真实时刻，并由校验器写 | 未修 |
| 9 | `AC-29` 未进 0001 的 scope/traces；`milestones propose --prd` 仍退 2 | `drawings/DRW-0001.md` rev23；命令实测退 2 | 0001 rev24 补 AC-29 进 scope/traces/任务；修 `milestones.py` 归 rev24 的 T05 | 未修 |
| 10 | `AC-02`（要 M5 tick）与 `AC-61`（要 M3 状态机）在 M1 无法验证 | 两条都在 0002 的 scope 里，manual | **督导**在 M1 收口时写 `docs/closure/M1.json` 的 `ac_deferred[]`（AC-02→M5、AC-61→M3，含 owner/destination）；PRD rev11 的 AC-72 L1 已授权 | 待收口 |
| 11 | 13 条 manual AC 没有人工判定记录（0002 的 10 条 + 0001 的 AC-05/07） | `dispatch/M1/manual.jsonl` 未建；AC-72 要求"谁、何时、依据链接" | 0002 T04 建文件；记录由督导草拟、operator 签 | 待记录 |
| 12 | M1 的正式收口门禁 `milestone.closed` 只在 DRW-0003（M2 首图） | `EVENT_TYPES` 无 `milestone.closed`；DEC-10 只允许 0003 在 M1 收口前注册/开工 | DRW-0003，REQ-56 为 entry | 待排期 |
| 13 | 干净副本 12 条依赖 `.git` 的测试失败 | `test_contract_author`×8、`test_declaration_tightening`、`test_gitignore_lock_rule`×2、`test_cli_exit` | DEC-22：owner=supervisor、到期=rev24 注册时、destination=rev24 的任务 | 已挂账 |
| 14 | `.tmp-secret.txt` 的删除已做，**轮换收据仍缺** | 文件不在工作树；`fb5b8eb` 留痕 | operator 动作；M1 收口阻塞条件（DEC-05） | 等 operator |
| 15 | DRW-0002 rev11 的双路评审结论未回 | 任务书 `dispatch/DRW-0002/review-prompt.md`（rev11，seq 57，`cf86beab…`）；codex + 1 路 DSH 在跑 | 能派 → 派工；不能派 → rev12 只修 p1 | 评审中 |

## 已关闭（本轮）

| 项 | 结果 |
|---|---|
| P4 写权口径 | 记录 v6 #21；PRD rev11 / AC-78：模块 `path_prefix` **且**该图 `modules` 声明；`authority_of` 只作引用 |
| P5 AC 级延后 | 记录 v6 #22；PRD rev11 / AC-72 L1：`docs/closure/<里程碑>.json` 的 `ac_deferred[]`，有记录计入覆盖、不算已验证 |
| PRD rev11 | seq 53，61 REQ / 80 AC，hash `975fdf07…` |
| 里程碑 rev2 | seq 54，6 个里程碑，M1 = 32，重钉 rev11 |
| DRW-0002 rev9 | seq 55，11 条必改全落，钉 rev11 |
| DRW-0002 rev10 | seq 56，独立干跑后重签，hash `8b70745…` |
| DRW-0002 rev11 | seq 57，**注册表门禁定稿**（独立干跑四轮复核：固定对象→事件窗→注册表），hash `cf86beab…` |
| rev8 两路评审原文 | `dispatch/DRW-0002/review-rev8-{codex,dsh}.md` 已入库 |
| 交接书 | §2 端口改成按运行时提示；§3/§5/§6/§7/§8/§9 按当前状态重写 |

## 门禁快照（本文件写时）

| 门禁 | 结果 |
|---|---|
| `prd check` | 0（24 warn，全是未来目标的 `E_AC_UNREACHABLE`） |
| `sources check` / `--prd` | 0 / 0（234 锚点） |
| `milestones check` | 0（钉 rev11） |
| `plan --check` | 0 |
| `drawing check`（DRW-0001 / DRW-0002） | pass / pass（rev23 / rev11） |
| `ledger verify --full` | 0（57 事件） |
| `unittest discover` | 446 OK |


