# DRW-0049 / T01 第五轮：关掉复审的 1 条新 P0 + 3 条 P1 + 1 条 P2

复审 `dispatch/DRW-0049/T01/astra-r2.md` 仍判 rejected。上一轮你做的继承、跳过坏引用、45 类都对，**没关的是更深的几层**。逐条给裁定，照做，不要自选替代方案。

## 1（新 P0）一次特批只能用一笔：`single_grant` 绑定唯一分配

现状：一条 `single_grant=true` 的授权，可以被 A、B 两个文件各写一笔 `400→800` 分别通过。

改法：
- **追加端**：若被引用授权的 `scope.single_grant is True` 且该授权名下**已有**一笔 `ratchet.allocated`，拒追加（锁内判）。
- **回放端**：同一授权名下若历史里已有多笔，**只认 `seq` 最早的一笔**，其余不授予额度。
- 补用例：同一特批授权下第二笔被拒；人为写入两笔时只有第一笔授予。

## 2（P0-1 未关）额度基数必须用"分配前实测"，不能用自报 `from`

现状：`from=700, to=900`，但文件在分配前已缩到 450 → 按 `max(700,400)+200=900` 放行；按实测应为 `max(450,400)+200=650`。

改法：
- 回放时 `basis = min(from, measured)`，并要求 `from <= measured`（`from` 大于实测 = 该分配无效）。
- `measured` 由 `check_repository` 的 `splitlines()` 供给 `pick_allocation`，不再只在 `arch_ratchet` 里用。
- 补用例：`from=700, to=900, measured=450, limit=400` → 无效（上限 650）。

## 3（P1 未关）追加端的时间序：授权必须**先于**分配发生

现状：只校验 `grant.seq < allocation.seq`，倒签（`grant.at` 晚于 `allocation.at`）能入账，只有回放才拒。

改法：追加端在锁内加 `grant.at <= allocation.at`（同一时间戳口径），不满足就拒且不落事件。到期与撤销仍留在回放端，不进 io 层。
补用例：倒签分配追加被拒，事件数不变。

## 4（P1 未关）行限改动不许"追认"旧的超限额度

现状：`400→601` 在 `L=400` 时无效，把回放行限改成 401 就通过——用今天的配置追认昨天未获批的额度。

改法：
- `ratchet.allocated` payload 增**可选正整数** `limit`，表示**批准时的生效行限**。
- **追加时必填**（新事件一律带）；回放用 `payload["limit"]`，缺失才回落到调用方注入的行限（只对已有的历史 4 条，报告里要写明这一点）。
- 补用例：`limit=400` 的分配在 `L=401` 注入下仍然无效（因为它记的是 400）。

## 5（P1 未关）锚点覆盖：`from > anchor` 的候选要跳过，但**不许**跳过合法收紧

现状：锚点 400、实测 550，旧额度 `400→600` 有效；追加 `500→650` 后新项算术合格却不覆盖锚点，文件判红且不再尝试旧项。

改法：`pick_allocation(..., anchor=…)` 跳过 `from > anchor` 的候选；**但**若某条候选本身合法且 `to < measured`，那是**刻意收紧**，文件必须红，**不许**回退到更旧的更大额度。
补用例：`from > anchor` 被跳过 → 旧额度生效；`to < measured` 的合法分配 → 红，不回退。

## 6（P2）公开判据与生产门一致

`allocation_valid(events, allocation, now, *, limit=LINE_LIMIT, measured=None)` 也要执行上限检查：`to <= allowed_to(min(from, measured if measured is not None else from), limit)`。让公开判据对 `400→801` 也返回假，别再出现"公开函数说有效、生产门说无效"。

## 7（P0-2 未关）里程碑范围：用"收口即失效"这条可核事实收紧

继承保留（分配不带 `milestone` 则继承授权的），但额度**在该里程碑收口后失效**：回放时若 `milestone.closed` 已覆盖该有效里程碑，则该分配不授予额度。这条把"收口后还能吃旧额度"关死，且只用账本既有事实。

未收口期间**跨段借用**（M10B 的工作吃 M10A 的额度）是账务问题，不是门禁能判的事实——请把这个判断写进回执，别假装它关了。补用例：里程碑收口后同一分配不再授予。

## 写集与额度

仍在 rev3 写集内：`arch_headroom`、`ledger_core`、`ledger_shapes`、`arch_ratchet`、`ledger_store`、`tests/test_m10_ratchet_engine.py`、`tests/test_event_payload_shapes.py`、`tests/test_arch_schema_versions.py`、`tests/test_ledger_core_closure.py`、`dispatch/DRW-0049/T01/**`。

行数上限（我已抬过额度）：`arch_headroom ≤400`、`ledger_core ≤1040`、`ledger_shapes ≤580`、`ledger_store ≤520`、`arch_ratchet ≤400`。

**`tests/test_m10_grant.py` 一行都不许改**（已受理任务的证据）。若它因新判据变红，说明判据太严，回来找我，不要动它。

## 证据（四组必须全绿）

```
py -X utf8 -m unittest tests.test_m10_ratchet_engine
py -X utf8 -m unittest tests.test_event_payload_shapes tests.test_arch_schema_versions tests.test_ledger_core_closure
py -X utf8 -m unittest tests.test_m10_grant tests.test_arch_review tests.test_arch_v4_gates tests.test_arch_ratchet_anchor
py -X utf8 -m codist.arch check arch/ARCH-0001.md --json
```

回执覆盖 `dispatch/DRW-0049/T01/report-r5.md`，逐条对上 1–7，并单独写一节"第 7 条没关掉的部分"。不要写账本、不要改 `arch/`、不要跑 `scripts/review.py`、不要开宿主 Goal。
