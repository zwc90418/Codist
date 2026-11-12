# PRD-REV31 修正轮（fix-only）：把评审记录的 status 与评审者机读块对齐

你是本仓的施工 worker。这是一轮 **fix-only**：只修一个记录失真，不扩范围、不重开评审、
不动需求、不动图纸、不写账本。

## 事实（督导已复核，你不需要重新判断对错）

`reviews/PRD-0001.rev31.review.json`（154 474 B）是本轮 PRD rev31 的正式评审记录，
由 `dispatch/PRD-REV31/build_review_record.py` 从 codex 输出转换而来。

codex r1 的机读块（`dispatch/PRD-REV31/codex-r1.md`）对两条既有问题给的是：

```
"id": "RV-11",  "status": "open",  "owner": "supervisor",
"note": "本轮主体措辞已解决 … 原问题还包含账本权限成对验收建议（reviews/PRD-0001.rev30.review.json:3064）；
         AC-152 本轮冻结，不将该既有覆盖债误标为全部解决，也不计新增问题。"
"id": "RV-12",  "status": "open",  "owner": "supervisor",
"note": "本轮确定性措辞已解决 … 原问题中的 brief 超限反例建议仍未由本轮处理
         （reviews/PRD-0001.rev30.review.json:3080），保留既有覆盖债，不计新增问题。"
```

而记录里这两条被写成 `status: "resolved"`。记录确实在 `residuals` 里挂了
`RV-11-residual` / `RV-12-residual`，但 `status` 字段与评审者相反，
按字段聚合（或只看 status 的读者）会把"部分解决"读成"全部解决"。这就是要修的失真。

## 要做的事（只有这四件）

1. `reviews/PRD-0001.rev31.review.json`：把 `issues` 里 `RV-11`、`RV-12` 的
   `status` 改成 `open`（与评审者机读块一致），并补一个 `reviewer_status: "open"` 字段；
   `note` 保留原意但把"措辞已解决"明确成"**主体措辞**已解决，剩余部分见
   `residuals[RV-11-residual]`"，不要删掉既有残债条目。
   其余 14 条（RV-01…RV-10、RV-13…RV-16）不动；`residuals` 已有条目不动。
2. 同一文件：在 `residuals` 追加一条 `RV-17`，`severity: "p2"`，
   `target: "/process/review-record-transcription"`，`owner: "supervisor"`，
   `due: "M6 收口前"`，`why_not_this_round` 写清：本轮记录把评审者 `status: open`
   转写成 `resolved`；本轮改正字段并让转换脚本默认透传，后续记录需按机读块逐条核对。
3. `dispatch/PRD-REV31/build_review_record.py`：让转换默认**透传评审者的 status**，
   不再自行把"措辞已解决"推成 `resolved`；若确实要写 `resolved`，必须显式给
   `--mark-resolved <id>=<理由>`（或等价参数）并在记录里留下理由。
   这是派工侧脚本，不进 `src/`；不要为它新增测试文件。
4. 只改这两类文件。**不要**动 `prd/`、`drawings/`、`src/`、`tests/`、`ledger/`、
   `arch/`、`reviews/REVIEW-DEBT.json`，不要提交 Git。

## 证据（逐条跑，把命令与退出码写进 receipt.md）

```bat
set PYTHONPATH=src
py -c "import json,pathlib;d=json.loads(pathlib.Path('reviews/PRD-0001.rev31.review.json').read_text(encoding='utf-8'));print([ (i['id'],i['status']) for i in d['issues'] if i['id'] in ('RV-11','RV-12')]);print([r['id'] for r in d['residuals']])"
py -m unittest tests.test_review_placeholder tests.test_review_gate_roots tests.test_prd_revision tests.test_review_debt tests.test_review_record -v
py -m codist.review_debt check
py -m unittest discover -s tests -t .
```

全量套件必须 0 失败（当前基线：2530 tests，除 DRW-0016 rev4 正在修的两条外无失败；
你跑的时候若 rev4 已注册，应全绿；若仍有失败，先判是不是本轮引入的，写进报告不要掩盖）。

## 自评审（必须做，两轮）

题目写在 `dispatch/PRD-REV31/fix-r1/review-task.md`，只读、不许跑测试套件：

```bat
Get-Content dispatch/PRD-REV31/fix-r1/review-task.md -Raw -Encoding UTF8 | codex exec -m gpt-6-astra -c model_reasoning_effort="high" -s read-only -C F:\codist -o dispatch/PRD-REV31/fix-r1/codex-r1.md -
```

重点问：① 改后的记录是否与评审者机读块逐条一致（status/残债/计数）；
② 有没有把别的条目顺手改掉；③ 脚本的"默认透传"是否真的不会再推成 resolved。
P0/P1/P2 修完再复审一轮（`codex-r2.md`），P3 记录。

## 完工回执

写 `dispatch/PRD-REV31/fix-r1/report.md`，第一行 `STATUS: done`，≤1 屏：
改了什么（文件 + 字段级 diff 摘要）、证据命令与退出码、全量套件结果（tests/失败数）、
自评审轮次与最终 P0/P1/P2 计数、明确"没有碰 prd/drawings/src/tests/ledger/Git"。

再写 `receipt.md`：逐条命令 + 退出码 + 摘要 + 未证明事项。完工后不用等我。
