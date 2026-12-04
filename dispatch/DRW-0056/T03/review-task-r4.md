# DRW-0056/T03 · R4 复审（只判上轮 1 条 + 该改动引出的两类风险）

只读评审。**不改文件、不跑整包、不写 Git、不碰账本**。允许 `git diff`、读文件、纯内存输入调函数。

## 对象

当前工作树（12 文件 / +1090 −187）。你上轮 `carbon-r3.md`：P0=0 / P1=1 / P2=0，三条旧 P1 已关闭。
本轮只改那一处：`review_inputs.py:121` `applies = ledger_required`（时点不可判定时 `trusted_exec/author` 置空）。
施工报告 `dispatch/DRW-0056/T03/report-r5.md`；证据 `run/t03-r5/`（`c4.out` 四条变异、`f1..f4` 逐条日志、
`counterexamples.out`、`regression-positive.out`）。

**督导自查**：`test_doc_review_run` **82 OK**、`test_m6_review + test_m8_review_formal_guard` **69 OK**、
五套回归 **93 OK**、`arch check` 0、`drawing check --stage full` pass、`git diff --check` 0；
行数 `review_checks` 1804/1817、`review.py` 2089/2105、`review_inputs` 377/400、`doc_review` 386/400；禁写集 `git status` 为空。

## 判据闭集（K1–K4）

**K1 上轮那条是否真关**：`gates()["registration"]` 给完整原生收据 + 与收据匹配的显式摘要与作者，
内存事件只有 10:00 生效事件、缺 `doc_review_host@1` 绑定。`now` 分别为 ① 省略（`None`）② `"bad"`
③ 无时区 `"2026-11-14T12:00:00"` ④ `12:00+08:00` → **四种都必须 stale**（且在 `/input/doc_receipt/exec` 或同族路径）。
再核 `run/t03-r5/c4.out` 与 `f1..f4` 四个日志：变异确实是改**生产代码**（不是改测试），且目标用例 FAILED。

**K2 这次改动引出两类新风险（重点，别只看复现）**

1. **反误杀**：`applies = ledger_required` 之后，**生效前**的对象（对象时点早于生效点）是否仍走调用方绑定、
   历史收据（允许缺 `receipt_hash`）是否仍 `pass`；**没有生效事件**时 `applies` 是否恒为 False（不得把无策略场景变成 stale）。
2. **`applies` 为真但时点可解析、账本无绑定**时是否 stale（不得静默放行）；`applies` 为真但 `kind` 与生效 scope
   不匹配时语义是否仍正确（`doc_review_effective@1` 是否按 kind 区分、还是全局生效——若为全局，请确认这是既有设计而非本轮引入）。

**K3 回归**：E1（显式/自动前版同码同 loader 次数）、E2（12:00 历史收据 + 13:00 生效仍 pass）、
E4（13:00 生效、14:00 对象、绑定齐备仍 pass）、code 段统一入口复用与单次执行断言仍成立（可抽查 2 条重放）。

**K4 无新漏 + 预算 + 禁写集**：本轮 diff 里有没有新增 `try/except` 吞 stale、放宽既有断言
（3b/3c、唯一 `SealedBytes` 构造点、唯一 `.raw` 读点、`attempt_count`、pins 顺序、字节冻结）；
行数满足上限；禁写集未动。注册端 P0 仍归 `toolfix-b9`，只标注即可。

## 输出

首行 `pass` / `fail`；`P0/P1/P2` 清单（`file:line` + 重放路径 + 影响 + 最小修法）；末尾 `K1`–`K4` 打勾表。
判 `pass` 时明确写：“上轮 P1 关闭（四种时点均 stale）；`applies` 改动未引入误杀或新放行；E1/E2/E4 与 code 段回归成立；
预算与禁写集无问题”。
