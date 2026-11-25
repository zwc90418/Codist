# M9 收口缺口盘点（`closure check --milestone M9`，2026-11-25 22:35）

`closed=false`，**97 条 gap**。按可处置性分六组——这决定了「M9 还差多少」，也决定接下来要出几张图。

## A. 需求未被任何图纸覆盖（11 条）→ 还需 5–6 张图

`E_MILESTONE_NOT_READY L0`：`REQ-08`、`REQ-11`、`REQ-169`、`REQ-170`、`REQ-171`、`REQ-175`、`REQ-177`、`REQ-178`、`REQ-179`、`REQ-180`、`REQ-181`
没有任何已注册图的 `scope.req_refs` 覆盖。

- `DRW-0025` 只覆盖 REQ-172/173/174（+176）。剩下 10 条督导能力各需一张图（可与相邻能力合图）：
  - REQ-169 收口产 L4 / REQ-170 值班口径 / REQ-171 单 tick 单动作（一组，M9a 收口面）
  - REQ-175 收敛阶梯 / REQ-177 briefs / REQ-178 judge / REQ-179 authority / REQ-180 交接 / REQ-181 adhoc
  - REQ-08/11 是 M1 时代的 REQ，需确认是否本就该在 M9 覆盖（可能是 `requirement_milestone` 映射问题，不是真缺口）

## B. AC 指向的测试模块不存在（8 个）

`test_supervisor_judge`、`test_ledger_query`、`test_supervisor_preview`、`test_supervisor_briefs`、
`test_supervisor_authority`、`test_supervisor_converge`、`test_supervisor_handover`、`test_supervisor_adhoc`
—— 全是 A 组那些图的产物，随图落地即消。

## C. `DRW-0025` 自身的未完成 case（3 条）

`DRW-0025/T06/C-02`、`C-03`、`C-05` 退出 1 → **T06（soft budget + 值班熔断）还没施工**。T05 已收口即可派。

## D. `E_ARCH_RATCHET`：`src/codist/ownership.py` 例外已过期

`arch/ratchet.json` 里该例外的 `due` 写成 `M9@2027-03-31`，「锚定在当前收口里程碑 M9」——**M9 一收口它就到期**。
收口前必须二选一：把超限真正拆掉，或改锚到 M9b 并在 debt 里登记 owner/due。

## E. `teaching:M9` 缺失

`docs/teaching/M9.json` 读不到。收口前必须落教学材料（M6/M7/M8 都有先例文件）。

## F. 人工记录缺失（4 条）

`AC-13`、`AC-16`、`AC-17`、`AC-45` 缺有效人工记录（谁/何时/依据缺失或过期），另有 `AC-16` 的 unittest 目标
`tests.test_supervisor_judge` 不存在（与 B 组同因），`AC-13` 实际退出 2。

---

## 结论与顺序（写给下一任，也写给我自己）

1. **先收 T05**（全量套件 + 4 笔提交 + `task.completed`），然后派 **T06**。
2. T06 之后 **还不是收口**：要再出 **4–6 张图**（A 组）。每张图按既有节奏：PRD 已就绪（rev40）→ 出图 → 注册 → 施工 → 评审 → 收口。
3. 收口前最后一批：D（ratchet 例外）、E（teaching）、F（人工记录）、以及欠账销账（39 项 / 13 条占位）。
4. `REQ-08/11` 先判断是映射问题还是真缺口——**这一条不能靠猜**，要先读 `docs/plan.milestones.json` 的
   `requirement_milestone` 与 PRD 原文，再决定是补图还是改映射（改映射属于 PRD/计划变更，按禁区规矩先问 operator）。
