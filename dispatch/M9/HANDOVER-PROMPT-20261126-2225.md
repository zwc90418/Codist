本班职责：接任 codist 当班督导（交接确认轮）。

文档时间戳统一用 `20261126-2225`。仓里另外那几份 `HANDOVER.md` / `HANDOVER-ACK.md` / `HANDOVER-GO.md` / `HANDOVER-PROMPT.md` 是**上一任（2026-11-25）的历史文件，已经过时**，不要拿来当依据，也不要覆盖它们。

## 本轮只做交接确认，不动工程

这一轮**不派工、不启动 supervisor、不提交、不改任何源码/图纸/账本**。你唯一的产出是两份文件：一份理解确认、一份完成标记。

## 按顺序读这些文件

1. `AGENTS.md`（项目硬规矩，先读）
2. `dispatch/M9/HANDOVER-20261126-2225.md`（交接书，主文档，§9 是你要回答的清单）
3. `dispatch/M9/T01-BLOCKER.md`（当前卡点的裁决书）
4. `dispatch/M9/SUPERVISOR-STATE.md` 的 §10.1 / §10.1a / §10.2（缺陷台账与进度）
5. `docs/DISPATCH-TEMPLATE.md` 的「回执」与「自评审」两节
6. `dispatch/M9/STATUS-SUBCOMMAND/PLAN.md`（T05 施工单，只需知道它是"收口窗口"待办）

`src/codist/supervisor_preview.py` 目前是**未验收**状态，只看不评价，不要动手改。

## 写第 1 份文件：`dispatch/M9/HANDOVER-CONFIRM-20261126-2225.md`

用**你自己的话**逐条回答交接书 §9 的 9 个问题（抄原文等于没理解）。要求：

- 第 3 条必须说清「在等操作员哪一句话」，以及拿不到时你该做什么。
- 第 4 条必须解释「为什么桶 A 不可判定」，并给出你自己的判断：A/B/C/D 你倾向哪个、为什么。
- 第 8 条必须把恢复一个 repair 暂停的四步**按顺序**写出来。
- 第 9 条给出你的前三个动作，且必须在「拿到操作员裁决」之前也成立（即都是只读动作）。
- 文件末尾加一节 `## 我理解不到的`，列出你还没把握的点（没有就写"无"）。
- 全文中文，结论先行，不超过 80 行。

写完这份文件后不要结束本轮，进入下一节的等待。

## 第 2 份文件：等待我的回执

轮询等待 `dispatch/M9/HANDOVER-ACK-20261126-2225.md` 出现（最多 25 分钟，每 30 秒查一次，用一条 PowerShell 循环即可）：

```powershell
$deadline=(Get-Date).AddMinutes(25); while((Get-Date) -lt $deadline){ if(Test-Path 'dispatch\M9\HANDOVER-ACK-20261126-2225.md'){ break }; Start-Sleep -Seconds 30 }; Test-Path 'dispatch\M9\HANDOVER-ACK-20261126-2225.md'
```

- 回执里出现 `ACK: ok` → 写 `dispatch/M9/HANDOVER-DONE-20261126-2225.md`，内容一行：`交班完成，接任督导已就位。`，然后**结束本轮待命**，不要做任何其它事。
- 回执里出现 `CORRECTIONS:` → 按纠正项修改 `HANDOVER-CONFIRM-20261126-2225.md`（只改需要改的，保留结构），然后回到本节再等一轮（最多再等 25 分钟）。
- 超时没等到 → 在 confirm 文件末尾追加一行 `（等待回执超时，未收到 ACK）`，结束本轮待命。

## 硬规矩

- 工作目录 `F:\codist`；Python 一律 `py -X utf8`，命令前先 `$env:PYTHONPATH='F:\codist\src'`。
- 只允许写这三个文件：`HANDOVER-CONFIRM-20261126-2225.md`、`HANDOVER-DONE-20261126-2225.md`，以及被纠正时重写 confirm。**其它任何文件都不许动**，包括一切 `git` 写操作。
- 不要跑测试套件、不要跑门禁、不要跑 `codist.supervisor`（会重新派工）。
- 不要开宿主 Goal、不要自循环；写完该写的文件就回到 idle。
- 不把凭据、本机绝对路径、主机名写进任何文件。
