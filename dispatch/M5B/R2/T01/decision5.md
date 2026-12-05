# 交接：从本轮起，评审由你（worker）自己跑

督导指令（2026-11-09 23:55）：**后续 codex 评审由当班 worker 自己派、自己修，全部修完再向督导汇报一次。**
督导不再逐轮跑评审。

## 当前事实

第 4 轮评审：`reviews/DRW-0017.rev1.review.r4.json`（fail，0 p0 / 1 p1 / 0 p2）。
RV-05、RV-06 已 fixed；只剩一条 p1：

**RV-15（p1，`src/codist/drawing_checks.py:667`）**
`kind=test` 的 ref 只看字符串前缀 `tests/`，`tests/../src/codist/demo.py`、
`tests/./../src/codist/demo.py` 这类带 `..` 的路径会被判通过，实际指向 `src/` 文件。
要求：ref 先规范化——拒绝绝对路径、盘符、任何 `..` 段；解析后必须真实位于 `tests/` 下，
且（存在时）是文件；`kind=test` 不接受 `src/` 归宿。补两条反例测试（`tests/../src/...`
与 `tests/./../src/...` 都必须 `E_DELIVERABLE_INDEX`）。

## 你要做的循环（直到 pass）

1. 修 RV-15（以及你在复跑中发现的任何 p0/p1/p2）。
2. 自己跑评审（这条命令在本机可用；prompt 用 stdin 传，避免 PowerShell 解析 `>`）：

```powershell
Get-Content -Raw -Encoding UTF8 'dispatch\M5B\R2\reviewer\prompt5.md' |
  codex exec -C 'F:\codist' -m gpt-6-astra -c model_reasoning_effort=high `
    -s workspace-write --skip-git-repo-check - *> 'dispatch\M5B\R2\reviewer\codex5.log'
```

评审 prompt 要求：
- 只读仓库，只写 `reviews/DRW-0017.rev1.review.r5.json` 与 `.md`（下轮 r6，以此类推）；
- 逐条验收上一轮 findings（fixed / not_fixed / partially_fixed），并复跑真实入口；
- 仍按 p0/p1/p2 分级；p2 必须给 owner 与到期；
- **不要在评审 JSON/散文里写反斜杠转义串**（会被 portability 扫描器误判成 UNC，
  已有 `docs/PORTABILITY-EXEMPTIONS.json` 的 supervisor 豁免，别再新增豁免）。
3. 评审 fail → 按 findings 全修（p0/p1/p2 都修）→ 再跑下一轮，直到
   `conclusion = pass` 且 `counts.p0 = p1 = p2 = 0`。
4. 每轮都重跑：`py -m unittest tests.test_m5b_checks`、`py -m unittest`、
   `py -m codist.drawing check --stage full drawings/DRW-0017.md`、
   `py -m codist.arch check arch/ARCH-0001.md`，全量必须 0 失败。
5. 收据 `dispatch/M5B/R2/T01/receipt.md` 追加“自主评审轮次表”：r5/r6… 的结论、findings、
   处置与复跑证据。

## 边界

- 仍不许 commit、不许改 `prd/`、`arch/`、`drawings/`、`ledger/`、`reqdiscuss/`；
  评审记录只写 `reviews/DRW-0017.rev1.review.rN.*`。
- 仍不许为过关删用例、放宽断言、跳过检查、伪造证据；不许新豁免 portability。
- 只有“确实需要改未授权文件”时才停下写 `propose(repair)`。
- **全部修完、拿到 pass 后**，向督导汇报：最终 rN 文件、4 条命令结果、全量测试数、
  仍未修的 p2/p3（应为 0 或已给 owner/到期）。汇报前不要停。
