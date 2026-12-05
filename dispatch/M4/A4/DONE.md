# A4 DONE：M4 图纸 DRW-0014（worker 轮交付完毕）

> worker 轮状态：**delivered**（候选、AC-91 测试、干跑、过渡豁免的边界核验与收据齐全；
> codex 四轮最终 `P0=0 / P1=0 / P2=0`，第 3 轮 `waiver-ok`、第 4 轮 `final-ok`）。
> 注册状态：**督导在 A4 会话进行中并发完成**（`drawing.validated` seq 173，
> `drawing_hash = 16f0e1f9…`），随后收口 M4（`milestone.closed` seq 174）；都不是 worker 的动作。
> 注册后的 8 条测试失败是注册派生副作用，督导已收尾；收尾后全量 **2035 例 / 0 失败**。

## 1 交付物核对

| # | 交付物 | 验收 | 结果 |
|---|---|---|---|
| 1 | `dispatch/M4/A4/DRW-0014.candidate.md` | 候选，`codist/drawing@6`，pin ARCH rev4 | 已交；注册前 `--stage list` 只剩 1 条 PRD rev19 评审门（`blocked.md`）；注册后 `drawings/DRW-0014.md` 与本候选**逐字节相同**（SHA256 `08bf7224…`），`--stage list` = 0 |
| 2 | `tests/test_artifact_review.py` | AC-91 的 verify 目标 | 13 例，`unittest` = 0 |
| 3 | `dispatch/M4/A4/logs/*.txt` | 命令 + 退出码 | 13 份（stage list、AC-91、注册后全量、12 张旧图、副本演练、waiver 测试、**09/10 两份副本演练**、收尾后全量、codex 四轮尾部） |
| 4 | `dispatch/M4/A4/codex-task.md` / `codex.md`（+`codex-round1/2/3.md`、`codex-task-round2/3/4.md`） | P0=0 / P1=0 | 轮 1：0/0/2（已处置）；轮 2：0/0/0；轮 3（豁免 diff）：0/0/0 `waiver-ok`；轮 4（最终）：**0/0/0** `final-ok` |
| 5 | `dispatch/M4/A4/report.md` | 督导可逐条复跑 | 已交（含并发注册观察、§5.1 收尾清单、§7.3 豁免复核） |
| 6 | `dispatch/M4/A4/blocked.md` | 对象/规则/证据/决定 | 已交；§8 逐条对照裁决的 7 项边界与收据 |
| 7 | `dispatch/DRW-0014/dry-run.md` | 缺口逐条处置 | 已交（6 条缺口，含阻塞项与注册前置） |
| 8 | `dispatch/M4/A4/registration/reviews/DRW-0014.rev1.placeholder.json` | 注册前置占位 | 已交（hash 与候选一致；督导已复制到 `reviews/`） |

## 2 过渡豁免（裁决 A 的收窄版）核验结论

`src/codist/prd_revision.py` 的 `_m4_placeholder_waiver` 在首图评审门的缺正式记录分支里，
**同时**要求：`prd.registered` seq 早于 `arch_impact.adoption_seq`；占位
`schema=codist/placeholder@1`、`kind=prd`、`id/rev` 匹配、`hash` 等于事件里的 `prd_hash`。
账本读不到 → 不放行；adoption 之后（rev20+）仍必须有正式评审。M5 仍需补 rev19 的正式评审
（`REVIEW-DEBT.json` 的 PRD 行仍在）。实现由督导按裁决直接写入，worker 不重复实现/不改该 gate；只逐条核验、
补 172 基线演练收据，并把该 diff 纳入 codex 第 3、4 轮的只读复核范围（两轮都 0/0）。

## 3 关键命令（详情见 `report.md` §5）

```powershell
$env:PYTHONPATH = (Resolve-Path .).Path + '\src'
py -3 -m unittest tests.test_artifact_review          # 13 例 OK
py -3 -m unittest tests.test_prd_review_waiver        # 4 例 OK（放行/缺占位/哈希不符/post-adoption）
py -3 -m unittest discover -s tests -t .              # 注册前 2031 例 OK
py -3 dispatch/M4/A4/tools/rehearse.py                  # 当前树副本：list 0 / full 0 / 173→173
py -3 dispatch/M4/A4/tools/rehearse_from_172.py       # 172 基线副本：list 0 / full 0 / 172→173
py -3 -m codist.drawing check --stage list drawings/DRW-0014.md   # 注册后 pass
```

## 4 未做（明确）

- **worker 未注册、未写账本、未提交 Git、未改已注册产物**；注册、`prd_revision.py` 的
  过渡豁免、`tests/test_prd_review_waiver.py`、`reviews/**` 的变更都是督导并发完成的。
- 注册后的派生收尾（督导已做）：`plan --write` 重生成 `docs/PROGRESS.md`（`plan --check`
  = 0）；`test_review_debt` 计数、`test_owner_handover` 期望、`test_review_record` 已更新；
  收尾后全量 **2035 例 / 0 失败**（`logs/12-full-suite-after-cleanup.txt`）。
- `drawing_arch_pin` 进 ARCH（M5 / ARCH rev5）；M5 评审机器化；新增 DSH 发送。

## 5 结论

图纸合同本身可交：17 条 AC 逐条真实认领、12 条 REQ 全覆盖、baseline 声明诚实、
pin/模块/层是 ARCH rev4 子集、T08 的 13 条门禁都是真命令。挡注册的
“PRD rev19 首图评审记录”由督导裁决成“占位感知的过渡豁免”，边界经 codex 第 3、4 轮复核
（`waiver-ok` / `final-ok`，两轮都 `P0=0 / P1=0`）；临时副本的 `--stage list` / `--stage full`
都是 0，注册与 M4 收口由督导完成（seq 173 / 174）。
