# DRW-0003 第 1 轮评审记录（2026-11-01）

> 对象：`drawings/DRW-0003.md` rev1 草稿（未注册，无 confirmation、无干跑记录）。
> 通道一：Claude Code `claude-opus-5-5` / `xhigh`（只读，后台任务）。通道二：DSH 子代理（只读，独立评审）。干跑：第三个子代理（无出图上下文）。
> 结论：**修完能签**。机器校验只报 `E_DRY_RUN_MISSING`（list 阶段），P0 全靠评审发现——这正是 M2 要消灭的"机器全绿但跑不起来"。

## 一、通道二（DSH 评审）的 P0

| # | 问题 | 修法 |
|---|---|---|
| P0-1 | 入口模块名不存在：12 处写 `{python} -m codist.close`，而模块表与 created 只有 `closure`（`src/codist/closure.py`） | 12 处统一改 `codist.closure`；不造 `close.py` 薄壳（无模块归属） |
| P0-2 | C-03（期望 2）与 C-05（期望 0）是同一条命令、相反期望；C-05/C-06 又在 `done_when.evidence` 里，L1 复跑 = 自己跑自己 | 拆 `--dry-run`（只判不写）与 `close confirm`（写事件，不进 evidence）；幂等用事件计数证明 |
| P0-3 | "持锁内完成判据"与"复跑证据"互斥：M1 的 15 条证据会跑 `drawing check`（full），它无条件取账本锁（非阻塞），嵌套会 `E_LEDGER_BUSY` | 判据与复跑放锁外，只把 append 放锁内；或 L1 在隔离副本跑 |
| P0-4 | L0 第 1 句（示意图 scope ⊆ 里程碑 REQ 集）不是 AC-72 的内容（是 REQ-65 的），且现在必红：DRW-0001 rev24 的 scope 含 REQ-06，plan 把 REQ-06 放 M3 | 删掉第 1 句（归 DRW-0004/REQ-65），或用带 owner/due/destination 的 deferred 让 L0 消费；不许改 M1 图纸 |
| P0-5 | 新错误码 `E_CLOSE_INCOMPLETE`/`E_CLOSE_ALREADY_DONE` 无码表归宿（`drawing_codes` 归 DRW-0002/T01，已收口） | T01 的 D-01 补"码表+fix+收据"，并在 DRW-0002 rev17 移交 `drawing_codes` |
| P0-6 | 收口事件 payload 契约缺失：唯一消费者读 `payload["milestone_id"]`（`prd_revision.py:281`），D-04 没写字段 | 写死 `{milestone_id, evidence_digest}`，`validate_payload` 加分支，断言 `_closed_milestones()` 读到 M1 |
| P0-7 | 移交窗口要关了：本图还要 `drawing.py`（冻结门）、`checklist.py`（M2 manual）、`prd_revision.py`、`declarations.py`（@3）、`ownership.py`（HANDOVER 本身），全归已收口的 DRW-0002 任务；且当前树里 HANDOVER 仍是 `(DRW-0002,T09)` | 在 M1 冻结前注册 **DRW-0002 rev17**，一次把 ledger_core / drawing / checklist / drawing_codes / ownership 的写权交出来 |
| P0-8 | M1 证据在收口后反转并写脏库：`milestone-not-ready.md` 在 M1 收口后 findings 变空，full 会给 DRW-9990 写事件与产物 | fixture 改自足 root（自带 plan + 空账本），L1 在隔离副本跑（随 rev17） |
| P0-9 | @3 自举死锁：`SCHEMA_VERSIONS` 只有 @1/@2，首次注册要求 LATEST=@2 → DRW-0004 以 @3 注册必被拒 | 0004 rev1 用 @2、rev2 再升 @3；或 rev17 先交 `declarations` 让本图交 @3 |

## 二、通道二的 P1（会卡 M2 收口）

1. AC-72 的"stderr 首行必须是对应的码"没兑现：现有 CLI 把 findings 打到 stdout，M1 有 9 条红证据。兑现要么加 `expected_code` 新键（@3），要么改 AC-72（PRD rev14 + operator 当版确认）——**这是唯一真正会卡无人值守 M2 的 PRD 改动**。
2. `ac_deferred` 细节缺：`due_milestone` 必须晚于当前里程碑、"有记录才计入 L0 覆盖不计已验证"、`deferred[]` 字段、对应变异。
3. M2 的 6 条 manual AC 登记不了：`MANUAL_PATH`/`MANUAL_AC_IDS` 写死 M1（`checklist.py:51`）→ M2 收口 L1 永远 unverified。
4. 冻结没有注册侧执行点：没给 `drawing.py` 的 `CHECK_MODULES` 加检查器；`operator.override` 的 payload 无人校验。
5. `unique=["milestone"]` 与 L2"override 后重新收口"矛盾（一辈子只许一条事件）。
6. C-08（`plan --check`）不稳：本图注册新增事件后 PROGRESS 又过期，而本图无权重生成。
7. 属主声明两处必红：T01 的 `created tests/test_closure_event.py` 按模块测试前缀派生给 T02；T02 的 `modified docs/closure/M1.json` 缺 lines/fields 且不是本任务条目（实测两条 `E_SCOPE_DECL_INVALID`）。G-5（`docs/closure/**` 与 `dispatch/**` 收据属主）本图没补。
8. M2 没有收口任务：本图只收 M1，0004/0005 没人被指定 `check --milestone M2` → M3 起不来。
9. DEC-02 半绕门禁：八问本可指 REQ-56/AC-72/DEC，只有字段认领表锁死 M1 REQ；应先补八问、把字段认领登记成缺口。
10. 跨图依赖不能表达：`depends_on:["DRW-0004/T01"]` → `E_DEPENDS_UNKNOWN`，`task_accepted(DRW-0004/T01)` → `E_PREREQUISITE_UNKNOWN`；REQ-36/AC-53 要的跨图依赖必须进 @3 新键/新谓词。

## 三、干跑的 17 条缺口（摘要）

最硬的六条：入口模块名（同 P0-1）；C-03/C-05 同命令反向期望；e2e 六处期望 0 与 C-03 期望 2 对撞；`E_CLOSE_*` 无码表归宿；图纸 `forbidden` 含 `ledger/**` 而 D-04 要写账本事件（豁免规则没写）；M1.json 的 `status: closed` 与"以事件为准"未定义、且它没有 `deferred[]` 键。

## 四、结论与下一步

- 现在**不能签**；修完 P0-1…P0-9（含 DRW-0002 rev17 的移交与 fixture 自足化）+ 补干跑记录 + 签名后，本图才是"可执行、可收口"的合同。
- 关键结构发现：**写权移交不能只移一个模块**。`ledger_core` 只是入口，真正要做收口的图还需要 `drawing`（冻结门）、`checklist`（M2 manual）、`drawing_codes`（新码）、`ownership`（HANDOVER 表）、`declarations`（@3）。这些模块的属主任务全部已收口，而 HANDOVER 表本身就归其中之一的 `ownership`——**单点移交会自锁**。正确做法是一次 rev17 把"收口需要的写权窗口"整体交出来，趁 M1 还没冻结。
