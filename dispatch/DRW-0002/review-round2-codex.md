# 整体审查（codex 通道）· T01–T03

> 通道：`codex exec --sandbox read-only --skip-git-repo-check`（只读，未改任何文件）。
> prompt：`dispatch/DRW-0002/review-round2-prompt.md`（提交 `48fce1a`）。
> 覆盖：`1a93ac3..48fce1a` 的 T01/T02/T03 交付。
> 全量对话日志（16200 行，含它自己跑的复现）：`F:\codist-dryrun\review-round2-codex.log`（不入库）。

## 它的结论（原文）

> 已复现三处影响验收的问题：有 rev14 账本事件但 registry 为空时，仍被"首次必须 rev1"拒绝；旧图任务仍能通过审 diff 改动已移交模块；`writes=["docs/"]` 能绕过子文件的 OWNERS 属主检查。跨版本裁决约束还需确认是否能在正常校验链中生效。

## 它跑出来的复现（日志摘录，退出码/输出原样）

| # | 复现 | 它的观察 |
|---|---|---|
| 1 | 空 registry + `drawing.validated` 事件（rev14） | `confirmed=True` 却 `['E_REVISION_NOT_MONOTONIC']` |
| 2 | `owner_of("DRW-0001","src/codist/ledger.py", blocks=[old,new])` | 属主已是 `DRW-0002/T09`，但旧图 `T01` 的 `judge(diff)` 仍 `[]` |
| 3 | `writes: ["docs/"]` + `OWNERS` 里 `docs/private.md` 有主 | `declaration_issues` 与 `judge` 都是 `[]` |
| 4 | `decisions = [None] / [1] / ['not a record']` | `decision.check` 全 `0 finding`（它没写进结论，trace 里有） |
| 5 | 新版本改写 `decision` 段，只走 `decision.check` | 只报 `E_DECISION_MISSING`；`check_supersession` 不接线就抓不到改写 |
| 6 | `check_registration` 在"没有 `owners` 声明"的图上 | 双声明检查整段被跳过（`at2 duplicate with no owners → []`，`owners=[]` 时才报） |

## 我的独立复核（`F:\codist-dryrun\verify_codex_findings.py`，只读）

| 条目 | 我的复核 | 判定 |
|---|---|---|
| F1 registry 空 + 事件 | 复现：`ledger_confirms=True` 仍报 `E_REVISION_NOT_MONOTONIC` | **p1 成立** |
| F2 旧图改已移交模块 | 复现：属主 `DRW-0002/T09`，旧图 `declaration_issues=[]` | **p1 成立** |
| F3 `writes:["docs/"]` 吃掉别人文件 | 复现：`declaration_issues=[]` | **p1 成立** |
| F4 `decisions` 非对象 | 复现：`[1]`/`[None]`/`['not a record']` 全 0 finding | **p1 成立** |
| F5 跨版本改写没执行面 | 复现：`check_supersession` 无调用者 | **p2 成立** |
| F6 `--root` 被忽略 | 复现：仓库外跑 `drawing check --root F:\codist` → 11 条 `E_OWNER_UNKNOWN` | **p1 成立（我另发现）** |

> F6 是督导复核补的：`ownership.check_registration` 写死 `_latest_blocks(".")`，`--root` 只影响 registry/账本定位，不影响属主派生。

## 处置

- 结论：**不能收**（4 条 p1 + 2 条 p2），T03 单任务通过但整体审查不过。
- 已开 **T-R1 复核修正轮**（同一 DSH 会话 `session-7052af05`），逐条修 F1–F6，并把检查器签名统一成 `(block, findings, root)`（F6 的连带改动，T04–T09 任务书照此写）。
- 修完由督导复跑 + 复核，再把结论并入 `T02/review.md`、`T03/review.md` 的附记。
