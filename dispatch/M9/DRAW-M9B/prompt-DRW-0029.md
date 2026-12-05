# DRW-0029 草稿：代决权与四禁区、未收敛阶梯、判断接口与单动作 tick（REQ-178 / REQ-179 / REQ-08 / REQ-11）

> 共用规则见 `dispatch/M9/DRAW-M9B/README.md`，**先读它**。本文件只给这张图的专属范围。

## 前置：ARCH 要先有一次 rev41（督导做，你不用做）

这张图要落三个**新模块**，ARCH 现版（rev40）里还没有它们：

| 模块 | 层 | 职责 |
|---|---|---|
| `supervisor_judge` | `domain` | 可替换的判断接口（判 findings 真假、插 repair、叫停、选通道、图纸代签、升级）+ 离线假实现 |
| `supervisor_authority` | `domain` | 四禁区代决权校验（PRD 代签授权串 / ARCH 禁区 / 缩范围与免 P2 / 二次 argue） |
| `supervisor_converge` | `domain` | 未收敛轮键 `dispatch_id` 阶梯、`amend` 动作闭集、`task.skipped(deferred,resume_after)` |

督导已出 **ARCH rev41** 把 `supervisor_judge` / `supervisor_authority` / `supervisor_converge` 三个模块登记为 `planned`
（现行为 rev42，另有 `ledger_query`）。你起草时按 `arch/REGISTRY.json` 最新一条钉 `architecture.arch`（读法见 README §1）。
**你起草时若 `drawing check` 报模块不存在，立刻 stop 并在 `report.md` 首行写 `STATUS: blocked`（说明具体缺哪个模块），不要自己改 ARCH。**

## 范围

- 需求：`REQ-178`、`REQ-179`、`REQ-08`、`REQ-11`
- 验收：`AC-204`（c1–c5）、`AC-205`（c1–c5）、`AC-13`、`AC-16`
- `REQ-11` 的另外两条验收 `AC-17` / `AC-45`（交接）**不归本图**，由 `DRW-0030` 的交接任务证；
  在 `scope` 里写明这条分工，别把交接写进本图。
- AC 命令逐字照 PRD：

```
tests/test_supervisor_judge.py                                      AC-16（模块名固定，别改）
{python} -m codist.supervisor dry-run --ticks 1                     AC-13
tests/test_supervisor_authority.py::Denied.test_four_zones_blocked                      AC-204 c1
tests/test_supervisor_authority.py::LedgerView.test_adjudication_rebuilds_l1_to_l3_normal_and_l4_on_close_with_debt  AC-204 c2
tests/test_supervisor_authority.py::Denied.test_no_self_signed_review                   AC-204 c3
tests/test_supervisor_authority.py::Denied.test_supervisor_direct_code_edit_rejected    AC-204 c4
tests/test_supervisor_authority.py::Allowed.test_authorized_prd_arch_neighbor_and_repair_exception  AC-204 c5
tests/test_supervisor_converge.py::Ladder.test_cumulative_k_with_intervening_convergence_blocks_resend  AC-205 c1
tests/test_supervisor_converge.py::Ladder.test_repair_and_deferred_paths                AC-205 c2
tests/test_supervisor_converge.py::Ladder.test_post_intervention_reset_and_second_nonconvergence_blocks AC-205 c3
tests/test_supervisor_converge.py::Ladder.test_amend_budget_exhausted_blocks            AC-205 c4
tests/test_supervisor_converge.py::Ladder.test_round_key_dedup_and_reset                AC-205 c5
```

## 建议任务分解（5 个）

| 任务 | kind | 模块 | 交付 | 证哪些 case |
|---|---|---|---|---|
| T01 | build | `supervisor_judge` | 判断接口（判 findings 真假 / 插 repair / 叫停 / 选通道 / 图纸代签 / 升级）+ 离线假实现；不启 LLM 跑完一整轮；tick 至多推进一个动作、空转不落账（`supervisor dry-run --ticks 1`） | AC-16, AC-13 |
| T02 | build | `supervisor_authority` | 四禁区硬拦：①PRD 代签只核授权串 `^operator@[^:\s]+:\S.*$` 与账本一致；②ARCH 拦删/推翻 ADR、删层或既有层间边、增删 technology；③缩范围/免 P2/调 REQ-39 上限须 operator；④二次 argue 挂 `BLOCK_VERDICT_CONFLICT`。拒则 `capability.denied` 或转 `BLOCK_*` | AC-204 c1 |
| T03 | build | `supervisor_authority` | 授权范围内裁决按 REQ-11 三层落账（事件摘要 / 快照段位 / 证据 path+sha256），经 CLI 记 `ops.jsonl`；两具夹具校验投影：普通阶段删缓存重建 L1–L3 且不加载 L4；`stage=close` 加受管债务表重建 L1–L4 逐层比对；禁自签评审、禁督导直改代码/测试（执笔 repair 改图为唯一例外） | AC-204 c2, c3, c4, c5 |
| T04 | build | `supervisor_converge` | 未收敛轮键 `dispatch_id`（`dispatch.requested`/`dispatch.started` 记并启动 `run_id` 映射）：同键 `review.received` 与终态信封计 1、异键 +1；同任务累计达 K（默认 2，REQ-39）停原样重派；`amend` 动作闭集（repair/独立图/改图/里程碑/架构/记债/`task.skipped(deferred,resume_after)`/换组/升人类）；仅 `accepted` 或介入（repair/改图/换组）归 0，再达 K 转 `task.blocked` | AC-205 c1, c2, c5 |
| T05 | integration | `supervisor_converge` + `supervisor_authority` | 改图次数撞 REQ-39 上限 → `BLOCK_AMEND_BUDGET` 并停机；`BLOCK_*` 不得被自动重派绕过 | AC-205 c3, c4 |

## `must_not` 必须包含

1. 督导**不得**自签 P2 豁免、缩小范围、调 REQ-39 上限（这些归 operator）。
2. 督导**不得**冒充评审、不得直改代码/测试/制品正文（按 REQ-38 已授权 repair 改图是唯一例外）。
3. 判断接口**不得**把落账权交给 agent：agent 只能申请动作，落账在代码里。
4. 阶梯计数**不得**只看连续失败（有中间收敛也要累计）；`accepted`/介入之外的中间收敛不归零。
5. `BLOCK_*` 之后**不得**原样重派同一轮键。

## 产物

`drawings/DRW-0029.md` + `dispatch/M9/DRAW-M9B/report-DRW-0029.md`。
