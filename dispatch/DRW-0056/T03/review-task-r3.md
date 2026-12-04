# DRW-0056/T03 · R3 复审（只判上轮 3 条 + 统一解析器是否名副其实）

只读评审。**不改文件、不跑整包、不写 Git、不碰账本**。允许 `git diff`、读文件、纯内存输入调函数。

## 对象

当前工作树（`git diff -- src/codist tests`，12 文件 / +1060 −187）。你上轮结论 `dispatch/DRW-0056/T03/carbon-r2.md`：
P0=0、P1=3、P2=0。本轮只修那 3 条。施工报告 `dispatch/DRW-0056/T03/report-r4.md`；
变异证据 `run/t03-r4/mutations.out` 与 `run/t03-r4/mutations.py`。

**督导自查（可抽查）**：`test_doc_review_run` **78 OK**（74→78）、`test_m6_review + test_m8_review_formal_guard` **69 OK**、
五套回归 **93 OK**、`arch check` 0、`drawing check --stage full` pass、`git diff --check` 0；
行数 `review_checks.py` **1804**（≤1817）、`review.py` 2089（≤2105）、`review_inputs.py` 371（≤400）、`doc_review.py` 386（≤400）；
`run/t03-r4/protected-paths.out` 显示账本 3 个文件 SHA 未变、禁写集 `git status` 为空。

## 判据闭集（J1–J4，只判这四条）

**J1 上轮 3 条是否真关（用你上轮的重放路径）**

1. **显式 `prior_report`**：与自动查找**必须走同一解析器**。对“缺 `receipt_hash` 的成功行”和
   “`custom-cli` + `declared`”两种前报，显式与自动两条路径的 **拒因码、path、loader 调用次数、原文读取次数**必须一致；
   不得再出现“显式路径 loader 0 次 + 原文被读 + `receipt_verified=True` + 继承前版 REQ/AC”。
2. **历史收据**：对象时点 12:00（缺 `receipt_hash` 的旧格式）+ 13:00 生效事件 → 必须 **pass**（不误拒）。
3. **未来生效事件**：完整原生收据 + **错误**的 `trusted_exec_sha256` + 13:00 的**未来**生效事件（对象时点 12:00）
   → 必须仍 **stale 在 `/input/doc_receipt/exec`**，不得变 pass。

**J2 统一解析器是否名副其实**（`review_inputs.py:107` 起）：签名是否真的以
`(events, artifact, object_at, caller_trusted_exec, caller_author)` 为输入、输出 `applies / policy / trusted_exec / author`；
`review_checks` 是否只剩**调用**而没有第二份策略逻辑；**不变量**是否写进 docstring：
「生效与否只看对象时点；绑定来源只看生效与否」。若实际是“又加了一层包装、旧分支仍在”，按 P1 记。

**J3 无新漏（重点）**：+1060 行里有没有新增的
① `try/except` 吞掉 staleness；② 生效前允许“无收据也 pass”的新口子；③ 被放宽的既有断言
（3b/3c、唯一 `SealedBytes` 构造点、唯一 `.raw` 读点、`attempt_count`、pins 顺序、字节冻结）；
④ `doc_review.py` 那 +16 行改的是什么、有没有把策略判断挪进 doc_review（那会变成第二真值）。
抽查最少 3 条反例（其中至少 1 条与本轮改动直接相关）。

**J4 反误杀 + 预算 + 禁写集**：生效后合法原生收据、生效前合法历史收据、code 段统一入口复用仍 pass；
`review_checks ≤1817`、`review.py ≤2105`、`review_inputs ≤400`、`doc_review ≤400`；
禁写集（`ledger/**`、`**/REGISTRY.json`、`drawings/**`、`arch/ARCH-*`、`prd/**`、`reviews/**`、`OWNERS.json`、
`.codist/agents.json`）未动；改动行无一毫米级压行、无删注释凑额度。

## 输出

首行 `pass` / `fail`；`P0/P1/P2` 清单（`file:line` + 重放路径 + 影响 + 最小修法）；末尾 `J1`–`J4` 打勾表。
判 `pass` 时明确写：“上轮 3 条 P1 关闭（显式/自动前版路径同码同计数；历史收据不误拒；未来生效事件不放行）；
统一解析器为单一真值；未见新 fail-open；预算与禁写集无问题”。P0（注册端旁路）仍归 `toolfix-b9`，只在表里标注即可。
