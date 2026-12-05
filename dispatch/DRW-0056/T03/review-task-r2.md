# DRW-0056/T03 · R2 复审（只判上轮 7 条 + 无新漏，判据不扩张）

只读评审。**不改文件、不跑整包、不写 Git、不碰账本**。允许 `git diff`、`git show`、读文件、纯内存输入调函数。

## 对象

当前工作树（`git diff -- src/codist tests`，11 文件 / +917 −166）。上一轮你的结论见 `dispatch/DRW-0056/T03/carbon-r1.md`：
P0=1（注册端旁路，已单列 `toolfix-b9`，**不在本轮**）、P1=7、P2=2。本轮只修 **P1-3 / P1-4 / P1-5 / P1-6 / P1-7 + P2-1 + P2-2**。
施工报告：`dispatch/DRW-0056/T03/report-r3.md`；变异证据：`run/t03-r3/mutations.out` 与 `run/t03-r3/mutations.py`。

**督导已自查（可抽查）**：`tests.test_doc_review_run` 74 OK、`test_m6_review + test_m8_review_formal_guard` 69 OK、
五套回归 93 OK、`arch check` 0、`drawing check --stage full` pass、`git diff --check` 0；
行数 `review.py` 2089 / `review_checks.py` **1807**（比上轮还降 10）/ `review_inputs.py` 312 / `review_record_gate.py` 279。

## 判据闭集（H1–H5，只判这五条）

**H1 P1-3 / P1-4 / P1-5 / P1-6 是否真关（用你上轮的复现路径重放）**

1. P1-3：`document_replay_options` 收到 `build_inputs()["ok"] == False`（带 `E_REVIEW_RECORD_STALE`）时，
   现在必须把重建失败原样传播，且**在 `verify_document_receipt` 与签发读取凭据之前**返回 stale；
   不能再出现 `expected_facts=None` 却照常重放成功。
2. P1-4：delta 前版签发凭据必须落实**按前版对象解析出的策略**（`require_native` 等），
   缺 `receipt_hash` 的成功行 / `custom-cli`+`declared` 的证明不得取得凭据、不得被继承。
3. P1-5：`doc_review_effective@1` / `doc_review_host@1` 消费前形状校验；候选 `rev` 必须**严格正整数**，
   `rev: true` / `"1"` / 缺键都不得匹配。
4. P1-6：首组失败 + 次组成功 + 候选随后不可读 → 首败报告仍在、正式报告未被写、CLI 非零。

**H2 P1-7 五条迁移（最重要）**：第 3、4、5、6(drawing 段)、8 条必须
①合法候选落在各自临时根、②传有效 `--at`、③断言**预期拒因**而不是 `/artifact` 的 `E_CAPABILITY`、
④断言对应失败记录。并核 `run/t03-r3/mutations.out` 的 11 条变异是否**真的**把对应用例跑红
（抽 2 条：读 `mutations.py` 确认它改的是生产代码而不是改测试/改期望；再核 `.out` 里确实 FAILED 到该用例）。

**H3 P2-1 / P2-2**：多分片里成功尝试不得被记成 fail 报告；`test_review_model.py` 的解释性注释已写回。

**H4 反误杀**：合法的“收据可读且一致”的文档评审、生效前 legacy 路径、code 段统一入口复用，仍必须通过；
新判据不得把合法空答卷以外的正常路径拒掉（给出你抽查的正例路径）。

**H5 无新漏 + 预算 + 禁写集**：`review_inputs.py` +180 行、`tests` +477 行里
有没有**新增**的 fail-open、被 `try/except` 吞掉的 staleness、放宽的既有断言（3b/3c、唯一构造点/唯一读点、
`attempt_count`、pins 顺序、字节冻结）；`review_checks ≤1817`（现 1807）、`review.py ≤2105`（现 2089）；
`ledger/**`、`**/REGISTRY.json`、`drawings/**`、`arch/ARCH-*`、`prd/**`、`reviews/**`、`OWNERS.json`、
`.codist/agents.json` 未被改动；改动行里没有一行多语句、没有删注释凑行数。

## 输出

首行 `pass` / `fail`；`P0/P1/P2` 清单（`file:line` + 重放路径 + 影响 + 最小修法）；末尾 `H1`–`H5` 打勾表。
判 `pass` 时明确写一句：“上轮 P1-3/4/5/6/7 与 P2-1/2 关闭；五条迁移断言预期拒因（变异可证）；未见新 fail-open；
预算与禁写集无问题”。**P0（注册端旁路）不在本轮判据内**，如仍存在只需在表里标注“已知、归 toolfix-b9”。
