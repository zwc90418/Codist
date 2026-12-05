# 第 13 轮只读复审请求（`fix-round-2026-11-05a`，M1 在 `@5` 下收口）

你是独立只读复审者。仓库根是 `<仓库根> 背景（不是结论，需你自行核对）

- operator 2026-11-04T21:14 授权：“也把 M1 也照 M2 的方式收一遍吧”。授权记号 `capability_ref = operator@2026-11-04T21:14+08:00:authorize-round13-m1-close#milestone-override`。
- 目标：`DRW-0001` 升到 `codist/drawing@5`，`codist.drawing audit DRW-0001` 从 101 条降到 0；M1 重收口 `event_digest_matches:true`。
- 边界：不动 `DRW-0002`、不动 M2 的图、不动 PRD、不动账本前 143 行；账本新增 ≤6 条；override ≤2 条。
- 实际落地：`DRW-0001` rev26（`operator.override` seq 144 / `drawing.validated` seq 145）与 rev27（seq 146 / 147）；M1 `milestone.closed` seq 148；M2 因 `DRW-0004/T05/C-05` 的 `plan --stdout` 派生输出随账本变化，追加了 M2 的新收口事件（注册后回填 seq 见 `dispatch/M1/round-2026-11-05a-report.md`）。旧 seq 75（M1）与 seq 143（M2）保留为历史。

## 可读材料

- 基线/复查：`dispatch/M1/audit/DRW-0001.before.json`（rev25，101 条）、`dispatch/M1/audit/DRW-0001.after.json`（rev27，0 条）。
- 图纸：`drawings/DRW-0001.md`；产物 `drawings/DRW-0001.rev26.json`、`drawings/DRW-0001.rev27.json`；交付物 `drawings/archive/DRW-0001.rev25.md`（历史正文快照）。
- 干跑与评审：`dispatch/DRW-0001/dry-run.md`（rev26 段缺口 7–12、rev27 段缺口 13）、`reviews/DRW-0001.rev26.md`、`reviews/DRW-0001.rev27.md`、`dispatch/DRW-0001/rev26/scope-change.md`。
- 工具改动：`src/codist/drawing.py` 的 `_read_historical_block` 与 `_read_referenced_drawing`；用例 `tests/test_entrypoint_reference.py::LoadReferencedDrawingsTest` 的两条历史快照用例。
- 账本：`ledger/current.jsonl`（`py -m codist.ledger verify --full` 只读）；收口投影 `docs/closure/M1.json`、`docs/closure/M2.json`。

## 请逐条回答（带 `文件:行` 证据；不要把报告里的数字当事实，自己重算）

1. **101 条是否真的清零？** 逐码核对 `E_DELIVERABLE_NO_REQ` 70 / `E_AC_NOT_EXECUTED` 10 / `E_ENTRY_CROSS_AUTHORITY` 9 / `E_E2E_MISMATCH` 6 / `E_WIRING_UNWALKED` 6：每类是靠“补真实回指 / 补真跑步骤 / 本图内有序 `resolution_by` / e2e 与 invoke 同签名 / 真跑步骤走到 wiring”解决的，还是靠别的？有没有哪一条只是把 finding 藏起来（例如把 AC 从 `traces.ac_refs` 摘掉、删交付物、把需求换了归属但没有真实兑现）？
2. **有没有靠“删 AC / 删交付物 / 放宽检查 / 改旧夹具期望”过的？** 对比 rev25 与 rev27 的 `scope`、每任务 `traces`、交付物数量与 `verify.cmd`（PRD 未动）；对比校验器与 `_covers` 是否被改过（`git diff` 只能看到本轮工作区，用 `git log -p` 也行）；特别注意 `E_AC_NOT_EXECUTED`、`E_DELIVERABLE_NO_REQ`、`E_ENTRY_CROSS_AUTHORITY`、`E_E2E_MISMATCH`、`E_WIRING_UNWALKED` 的判定代码是否没变。
3. **`DRW-0001` 的入口创建者语义是否成立？** EP-01/02/03（`created_by:"T01"` + `resolution_by:["T02"]`）、EP-04/EP-08（`created_by:"T04"/"T06"` + `resolution_by:["T01"]`）、EP-09（`created_by:"T06"` + `resolution_by:["T01"]`，`invoke` 从 `milestones confirm` 改成只读的 `milestones check`）；EP-05/EP-06 的 `invoke` 改成与 e2e 逐字一致的具体命令。`created_by` 是否仍表示“创建者”？有没有变成“谁跑过谁创建”？`milestones confirm` 的创建能力是否因为 EP-09 改成 `check` 而失去声明（看 `authority_of`、wiring、负例与 T06 的测试收据）？
4. **M1 收口证据是否与账本一致？** `docs/closure/M1.json` 的 `evidence_digest` 与 `milestone.closed` seq 148 的 payload 是否一致；`closure check --milestone M1` 的 `event_digest_matches` 是否真为 `true`（你可以只读地重算或读现有输出，但不要 `confirm`）；旧 seq 75 是否原样保留；`counts`（41 AC / 32 REQ / 166 任务证据）是否自洽。
5. **scope 纠偏是否成立？** rev27 的 `scope.req_refs` 去掉了 REQ-06（`docs/plan.milestones.json` 属 M3）。这算“纠偏”还是“缩 M1 的 scope”？M1 的 32 条 REQ 有没有少；`closure check --milestone M1` 的 L0 是否仍覆盖 32 条。
6. **工具改动有没有放宽引用校验？** `drawings/archive/<id>.rev<rev>.md` 历史正文快照：它是否必须通过 `drawing_hash` 与账本事件核对？在主 md 升版后，`@5` 引用旧 revision 的 `E_ENTRY_REF_RESOLUTION` 是否被“猜”过去了？两条新用例是否真的锁住“不猜”？`DRW-0002`/`DRW-0003` 的 `audit` 是否仍为 0。
7. **还有没有未处置 P0/P1？** 例如：M2 的新收口是否该写、`DRW-0002/0003` 仍引用 rev25、claims 条款级（REQ-76）、`E_ENTRY_RELABELED` 的 CLI 家族边界。给出 P0/P1/P2 计数与逐条位置；如果只是记录型欠账（有 owner + 到期），标 P2 并说明。

## 输出格式

- 开头一行：`P0=<n> / P1=<n> / P2=<n>`。
- 然后按上面 7 问逐条回答，每条给“结论 + 证据（文件:行）”。
- 最后列“未处置的 P0/P1”（没有就写“无”）。
- 不要建议“跑某个会写账本的命令”；不能执行的检查写“未执行 + 原因”。
