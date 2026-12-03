# DRW-0056 / T02 复审（R28：R27 关闭 R26 六条 P1 后）

只读评审（`gpt-6.2-astra`，high）。复核 `dispatch/DRW-0056/T02/astra-r26.md` 的 6 P1 + 2 P2 + 1 P3 是否关闭，S4 判据是否可收口。

## 写集

`review_checks.py` 1917/1920、`doc_review.py` 477/500、`tests/test_doc_review_run.py`；督导复跑 19/19、159/159、diff check 0。

## R27 声称

1. 上游 REQ 展开关联 AC/术语，逐跳比成员与原始区间（换钉夹具断言 T01 实派）。
2. 任务 pin 先按类型规则校验，再登记排除区间（`2.0` 不再通过）。
3. 机器块与原文索引取自同一份已验证字节；上游展示与归属复用同一快照；缺原文 `missing`、矛盾 `stale`。
4. 注册投影（含无 `schema` 旧件）按投影处理，不提供原文区间。
5. `baseline_block=None` 分三态：前版已证无此项/摘要已证不同 → `current`；不可核 → `missing` 且不派题。
6. 新增 `DELTA_POLICY="s4-object-v1"` 写入受信 `exec`；历史收据按 `exec.delta_policy` 验旧策略真实 `current`，本轮按 S4。
7. 缺 `.raw` → 逐项 `unverifiable`；篡改 `.raw` → `stale` 零派发；删计划换预算保留 S4 分流、冲突单独报 `/input/shard_plan` 零派发；负例回放收据断言。

## 重点追问

1. 六条是否都有真实入口反例与正例断言；有没有只改注释/测试而实现未变的。
2. 同一份已验证字节：读盘与归属是否还有第二次 `read_text`/路径重读；`stale` 与 `missing` 的边界是否只由「读到但不符」触发。
3. 历史策略版本：`exec.delta_policy` 由谁写、可伪造吗？旧收据真实 `current` 的固定正例是否真走重放。
4. 删计划换预算：S4 继承结论是否保持不变，仅派题计划报错；`inherited` 不被改写。
5. 上游 AC/术语展开是否会漏掉「REQ 引用的 glossary」或「AC 之间的交叉引用」。
6. 行数 1917 贴近 1920，是否有为过测试保留的旁路或未删除的窗口残余。

## 输出

`verdict: pass`/`fail`；P0–P3 列问题（行号、反例、最小修法）；给 R26 九项逐条对照。
