# DRW-0056/T02 · R50 复审（有界判据 F1–F10，收敛判定）

只读评审。不要修改文件、不要跑测试套件、不要写 Git、不要操作账本。允许 `git show`、读文件、用纯内存输入调用函数。

## 对象

`git diff aae864a0..a2c3e157 -- src/codist tests`（R44 全量 → R50）。当前工作树即该状态。
上一轮 `astra-r49.md`（P0=0 / P1=4 / P2=0，F 项 8/10）；本轮只修那 4 条（报告 `report-r50.md`，
证据 `run/r50/01`–`06`、`10`–`13`）。

## 判据（与上一轮同一份，不扩张）

**签发前必拦闭集 F1–F9 + 读边界 F10**，逐字见 `dispatch/DRW-0056/T02/review-task-r49.md` 的表格。
**收敛红线**：闭集外字段若篡改后**不返回 `ok=True`/`pass`**、且历史缺 `.raw` 时 `inherited` 恒为空集，
即判合规，**不得**以“读 `.raw` 前可推知”定 P0/P1。`inherited` 只对权威 `scope` 内项目生效
（ARCH 对称差外的未变项不要求写继承记录，见 `adjudication-r48.md` §1）。

## 三问

**Q1 — 上一轮 4 条是否关闭**（自己造反例，不要只读 diff）

1. F4：当前 rev3 + 已注册前版只有 `{1}` + 声明来源 rev2 → 是否在**签发前**拒、拒因是否
   `/input/doc_receipt/prior_source/artifact_rev`、是否零 `.raw` 读；并确认 `HostBinding.prev_revs` 现在真的非空。
2. F8：历史里程碑把 `upstream_lines` 由权威 `[11]` 改成 `[1..11]`（重绑收据、删 `.raw`）→ 是否拒而不是
   `missing_snapshot`；确认 `derive_lines=False` 捷径已删、生产与历史共用同一推导。
3. 三个派生字段篡改（`brief` 计数 `covered=0/4`、`independence.note`、`summary.inherited_count=1`）→ 重放是否
   `ok=False` 且落到具体字段；**并且** `gates(...)["registration"]` 是否也 `pass=False`（它必须消费该复核结果）。
4. 压行：`doc_receipt_binding.py` 原先 145/150 两处合并赋值是否已展开；本轮改动行里是否**又出现**新的
   一行多语句（用 AST 或逐行看）。

**Q2 — F1–F10 打勾表。** 逐条给“实现位置 + 你的反例 + 拦截时点”。有一条不达标即 P1。
特别复核 F6/F9/F10 这三条在 R50 的改动中没有被回退。

**Q3 — 预算与回归。** 七个文件实测行数（`doc_receipt_binding` 394、`doc_delta` 399、`doc_materials` 398、
`doc_snapshot` 393、`review_checks` 1807、`doc_review` 400、`doc_facts` 396）是否**净减或持平**；
本轮新增代码有没有靠一行多语句/删注释/删文档串换行数；R50 的改动有没有悄悄放宽前几轮的安全断言。

## 输出

首行 `pass` / `fail`；`P0 / P1 / P2` 清单（`file:line` + 触发路径 + 影响 + 修法）；末行给 `F1`–`F10` 打勾表与计数。
若判 `pass`，明确写：“F1–F10 全部成立、上轮 4 条关闭、三个派生字段篡改在读后与注册判定均被拒、预算净减或持平且未靠压行”。
