# DRW-0056/T02 · R44d 收尾轮（按 `adjudication-r44c.md` 收口）

本班职责：按督导裁定关掉 C-1 的最后一条红，跑完自评审，写 `report-r44.md`。**五条 P1 的实现不许回退。**

仓库根 `F:\codist`；图纸 `DRW-0056` rev5；ARCH rev70（`doc_receipt_binding` 仍 planned，**不许**转正/`arch register`）。

## 0. 环境

```powershell
cd F:\codist
$env:TEMP='F:\codist\.tmp'; $env:TMP='F:\codist\.tmp'
$env:PYTHONPATH='F:\codist\src'
```

## 1. 先读裁定（原文，不要另立口径）

`dispatch/DRW-0056/T02/adjudication-r44c.md` §2.1：**第 5608 行准予“移动检查面”**——

- 保留 5602–5607（stale / 零派发 / `coverage.tasks` 为空）。
- 5608 换成两条：
  1. 该响应的 findings **恰好一条**绑定拒绝，`path` 以 `/input/doc_receipt/independence/reviewers` 结尾；
  2. **另加**一条 `require_execution=False` 的显式重建：同一批分片记录里 T01 必须作为未覆盖项出现
     （`E_FIELD_MISSING` + `path == "/coverage/tasks"` + `"T01" in message`）。
- **5623 行（3c）一字不许改**。
- 必须**先红后绿**：新断言先落红证据 `run/r44/41-red-s4b.out`，再改实现使其绿。

`review_schema.py` 的 3 行改动由督导接受（§2.2），**保留**，不得扩大；写集遗漏由督导记债 A11，你不用处理。

## 2. 七条硬顶（逐文件复量，不许压行/删注释/一行多语句）

`doc_receipt_binding ≤400`、`review_checks ≤1817`、`doc_delta ≤400`、`doc_snapshot ≤400`、
`doc_review ≤400`、`doc_facts ≤400`、`doc_materials ≤400`、`review_schema` 只许上面那 3 行不动。

## 3. 收口判据（全落新证据）

| # | 命令 | 判据 | 证据 |
|---|---|---|---|
| C-1 | `-m unittest tests.test_doc_review_run` | `Ran N … OK`（N ≥ 44） | `run/r44/42-doc.out` |
| C-2 | `-m unittest tests.test_m6_review` | 66 OK | `run/r44/43-m6.out` |
| C-3 | `-m unittest tests.test_review_channel tests.test_review_run_path tests.test_milestones tests.test_review_model tests.test_milestones_confirm` | 93 OK | `run/r44/44-regression.out` |
| C-4 | `-m codist.arch check arch/ARCH-0001.md --root .` | exit 0（两条预期告警） | `run/r44/45-arch.out` |
| C-5 | `git diff --check -- src/codist tests` | exit 0 | `run/r44/46-diff-check.out` |
| C-6 | 八文件行数 | 全在硬顶内 | `run/r44/47-budgets.out` |

## 4. 自评审（必须带 `--timeout 1800`，否则会被 300s 切断，见 B10）

```powershell
E:\python\python.exe -X utf8 scripts/review.py --prompt-file dispatch\DRW-0056\T02\review-task-r44c.md `
  --out dispatch\DRW-0056\T02\astra-r44c.md --model gpt-6.2-astra --effort high --repo . --timeout 1800 --retries 2
```

`review-task-r44c.md` 你已写好；**追加一节**：S4 3b 的检查面移动（旧断言 → 两条新断言 → 为什么更强）、
`review_schema.py` 的 3 行改动及为什么必须（否则“仅换序”会被序列化器抹平），并请评审重点检查
“这两条新断言是否真的到达目标分支、`require_execution=False` 重建是否也断言了零签发/零 `.raw` 读”。

**P0/P1 必须修到 0**；修完覆盖同名证据再评一次，最多两轮；不收敛写 `blocked-r44d.md`（不要改判据）。

## 5. 报告（`dispatch/DRW-0056/T02/report-r44.md`，首行 `STATUS: done`）

R43 §8 七节 + 四节增量：

1. `## 上一轮 blocked 的归因`（66/93 的假红归因、`test_c4` 的 rev70 记录来源）。
2. `## astra-r44 的五条 P1 与非阻断 P2`：旧行为 → 修法 → 新用例 → 目标 finding 路径。
3. `## S4 3b 的检查面移动`：按裁定逐条对照，证明新断言更强。
4. `## review_schema.py 的 3 行`：改了什么、为什么必须在序列化层、对不带 `doc_receipt` 的报告无影响。

## 6. 硬规矩

不 commit、不动账本/图纸/ARCH/`reviews/`/`arch/REGISTRY.json`、不跑 `arch register`、不碰
`dispatch.py`/`submit.py`/`tests/test_m10_cross_dispatch.py`、不开宿主 Goal。做完就停。
