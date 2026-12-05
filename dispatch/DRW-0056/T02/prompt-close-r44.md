# DRW-0056/T02 · R44 收尾轮（沙箱已解除：`-s danger-full-access`）

本班职责：把 **R44 已落地的步骤 1、2** 自证清楚并收口（证据 + 自评审 + 报告）。
**不要重做设计、不要扩大改动**：代码已在工作树里，督导已在真实 shell 复跑确认全绿，本班缺的只是你的自证与回执。

仓库根 `F:\codist`；图纸 `DRW-0056` **rev5**；ARCH **rev70**（`doc_receipt_binding` 仍是 planned，本轮**不许**转正）。
R43 合同（`prompt-repair-r43.md` §2–§5）与 R44 裁定（`prompt-repair-r44.md` §1）继续有效。

## 0. 环境（照抄，本轮你拥有完整写权限）

```powershell
cd F:\codist
New-Item -ItemType Directory -Force -Path F:\codist\.tmp | Out-Null
$env:TEMP='F:\codist\.tmp'; $env:TMP='F:\codist\.tmp'
$env:PYTHONPATH='F:\codist\src'
```

**上一轮你被判 blocked 的两个原因都已消失**：

1. 你现在是 `-s danger-full-access` 跑，`TemporaryDirectory` 目录可写可删；上一轮 66 项里的 3 失败 1 错误、
   93 项里的 15 失败 3 错误**全部是沙箱假红**（`%TEMP%` 下 `os.link`/`os.replace` 被拒），不是你的实现问题。
2. `arch/REGISTRY.json` 投影已由督导 `arch rebuild` 重建（68 版，最高 rev70 = `c5d1cf63…`），
   上一轮 `ReviewInput.test_c4` 报“rev70 没有注册记录”已失效。

因此：**如果这一轮你仍然看到成片 `WinError 5` / `PermissionError`，先停下来检查命令是否漏了 `-s danger-full-access`，不要改代码。**

## 1. 四道门（逐条跑，逐条落新证据）

| # | 命令 | 判据 |
|---|---|---|
| C-1 | `E:\python\python.exe -X utf8 -m unittest tests.test_doc_review_run` | `Ran 38 tests … OK` |
| C-2 | `E:\python\python.exe -X utf8 -m unittest tests.test_m6_review` | `Ran 66 tests … OK` |
| C-3 | `E:\python\python.exe -X utf8 -m unittest tests.test_review_channel tests.test_review_run_path tests.test_milestones tests.test_review_model tests.test_milestones_confirm` | `Ran 93 tests … OK` |
| C-4 | `E:\python\python.exe -X utf8 -m codist.arch check arch/ARCH-0001.md --root .` | exit 0；允许 `W_ARCH_PLANNED_MATERIALIZED`（`doc_receipt_binding`）与 `W_ARCH_BUDGET_UNCALIBRATED` 两条告警，**不许 arch register** |
| C-5 | `git diff --check -- src/codist tests` | exit 0 |

证据：写到 **新文件** `run/r44/11-close-doc.out`、`12-close-m6.out`、`13-close-regression.out`、
`14-close-arch.out`、`15-close-diff-check.out`、`16-close-budgets.out`（七文件行数复量，格式照 `07-budgets.out`）。
上一轮的 `02`–`10` 号文件**保留不动**（它们记的是沙箱假红，事后要能对照）。

## 2. 行数预算（只复量，不许动上限、不许压行）

`doc_receipt_binding ≤400`、`review_checks ≤1817`（现 1803，净增 ≤0）、
`doc_delta ≤400`、`doc_snapshot ≤400`、`doc_review ≤400`、`doc_facts ≤400`、`doc_materials ≤400`。

## 3. 自评审（全绿之后，不许跳过）

```powershell
E:\python\python.exe -X utf8 scripts/review.py --prompt-file dispatch\DRW-0056\T02\review-task-r44.md `
  --out dispatch\DRW-0056\T02\astra-r44.md --model gpt-6.2-astra --effort high --repo .
```

- `review-task-r44.md` 已由督导写好，你**可以**补充“证据在 `run/r44/11`–`16`”，其余不要改口径。
- **P0/P1 必须修到 0**：修只许在 R43 §4 的七个文件内，且不得越过 R43 §3 + R44 §1 的授权范围；
  修完重跑 C-1…C-5 并覆盖同名证据文件，再评审一次。**最多两轮评审**；两轮仍不收敛就写
  `blocked-r44b.md`（哪条 P1、试过什么、你判断是判据问题还是实现问题），不要无限打补丁。
- P2 逐条在报告里说明“为什么不阻断”。

## 4. 报告（`dispatch/DRW-0056/T02/report-r44.md`，首行 `STATUS: done`）

按 R43 §8 的七节写，另加 R44 那节：**结构断言的四处改动原文对照**（旧断言 → 新断言，为什么是收紧）。
再加一节 **`## 上一轮 blocked 的归因`**：逐条说明 66/93 的假红分别由哪个沙箱拒绝造成、本轮哪条证据推翻了它，
以及 `test_c4` 的 rev70 注册记录为何现在存在。

## 5. 硬规矩（违反即作废）

1. 不 commit、不动账本/图纸/ARCH/`reviews/`/`arch/REGISTRY.json`、不跑 `arch register`。
2. 不碰 `src/codist/dispatch.py`、`submit.py`、`tests/test_m10_cross_dispatch.py`
   （0058 在途 WIP 已退基线，与你无关）。
3. 不许删测试、不许 expected-failure、不许为过测试加特判；不许删解释性注释或压成一行多语句。
4. 不开宿主 Goal / Stop-Hook。
5. 做完就停，不要顺手做第 3 步（材料派生去重）——那是下一轮的事。
