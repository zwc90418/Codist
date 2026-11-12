# T02-claims 只读复审（r2）

你是只读评审者。**不要跑测试套件**（会挂死，也不在本轮范围）；只读文件，可以跑
`git diff` / `git status` / `git log` 这类只读命令。

先读 `dispatch/PRE-M6/2026-11-12/T02-claims/codex-r1.md`（你上一轮的 P1/P2 发现），
再核对本轮修复。对象：

- `refresh.py`：重点看新增的历史全文守卫（`DOC_HISTORY` / `_history_clauses`）是否真的
  能挡住“首行没变、续行或整节正文变了”的情况；`--baseline` 失败是否已失败关闭；
  `--check` 是否仍不写盘；脚本是否仍不会自动改 `verdict`/`target`。
- `req-claims.md`：17 条认领对照；heading 的“标题 + body_digest 绑定整节”说明。
- `proposal.md`：REQ-106 的边界案例与“不能新增 clause”的约束说明。
- `receipt.md`：新增的「自评审 r1 的处理」表与数字。
- `judgments.tsv`、`reread.md`、`report.md`。
- 数据 diff：`git diff -- reqdiscuss/codist/claims.json`。
- 只读参考：`src/codist/claims_check.py`、`src/codist/anchor_claims.py`、
  `src/codist/claims_store.py`。

请逐条回答：

1. r1 的 P1（旧回填 digest 守卫不完整）是否已被历史全文守卫真正修掉？有没有新的绕过路径？
2. r1 的 P1（REQ-106 heading 证据不足）在“不能新增 clause、`init` 必须仍报新增 0、
   strict 必须 0”三条约束下，是否只能接受 heading + `body_digest`？`proposal.md` 的
   记录是否足够，还是仍应视为阻塞？
3. r1 的 P2（baseline 失败退回当前文件）是否已失败关闭？有没有别的 0 差异漏报路径？
4. r1 的 P2（`ac-contract#04#c01` / `audit-gaps#05#c01` 仍 `prd`）在合同
   “锚点是任何 REQ 的 `source_refs` 时不许降级”下是否成立？如果仍认为应降级，
   请说明是否愿意承担“违反合同明文”的代价。
5. 重新核对四问：judgments 的正文依据 / 有没有把承载需求的条款降级 / 脚本可复跑与
   误伤 verdict/target / 17 条认领一一对应。
6. 核对 `receipt.md` 的数字与 `claims.json` 是否一致。

输出格式（Markdown，中文）：

```
## 结论
（一句话：可接受 / 仍不可接受）

## r1 修复核对
- P1-1: 已修 / 未修 / 部分修 —— 依据
- P1-2: ...
- P2-1: ...
- P2-2: ...

## 新发现
### P0
...
### P1
...
### P2
...
### P3
...

## 四问逐条回答
1. ...
2. ...
3. ...
4. ...

## 计数
P0: n / P1: n / P2: n / P3: n
```

不要改任何文件，不要 `git commit`。
