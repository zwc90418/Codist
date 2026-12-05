# DRW-0056 / T02 复审（R26：S4 保守判据实现后）

只读评审（`gpt-6.2-astra`，high，不跑测试、不写文件）。复核 R25 是否按 `dispatch/M10/approval-s4.md` 与 `investigation-0056-conservative-rule-result.md` 正确实现 S4，判据是否封闭。

## 写集与行数

`review_checks.py` 1897/1920、`doc_review.py` 479/500、`tests/test_doc_review_run.py`（19 项）、`dispatch/DRW-0056/T02/**`。督导复跑：19/19、159 回归、`git diff --check` 均 exit 0。

## 应实现的 S4

1. 来源版把完整引文归入**唯一业务对象**；多候选不能全归同一对象、切口歧义、引文伸出对象、散文区 → `unverifiable`；禁止猜最近对象/跨任务找同词。
2. 每跳比较同一业务对象身份、成员关系、原始 UTF-8 区间；`traces.prd` 仅在 pins 等价、切片可证、证据未引用该 pin 成员时可排除。
3. 三态：全链相同 `inherited`；当前版相对直接前驱可证变化 `delta_current` 且实派；中间已证变化 `prior_chain_changed_intermediate`；缺原文/歧义/投影 `delta_missing`；身份矛盾 `stale`；不得用 rev1–rev3 差异覆盖不可核 rev2。
4. 已删除跨版目标窗口匹配（`_str_units`/KMP/重叠/used_spans/`_span_visible`/局部反证等）。

## 重点追问

1. 归属是否真唯一：同一对象内多处命中、相邻任务同名空数组、重复 id、跨对象逗号，分别得到什么？有没有“全部候选都归同一对象但其实换了对象”的路径？
2. 原文比较是否覆盖“该项消费的相关输入”：REQ 的关联 AC、跨项引用的上游对象、`traces.prd` 排除条件；有没有遗漏导致误继承？
3. 三态分流：`delta_current` 是否只在能证明“直接前驱→当前”变化时给出；中间缺窗口是否稳定走 `delta_missing`；`stale` 是否只在身份/摘要矛盾时出现？
4. 改判表与测试注释是否与 `approval-s4.md` 逐条一致；被改判的正例是否确实按“原文变化即重审/不可核”断言，而不是删断言或放宽。
5. 保留项：U+2028 外部位移、对象内连续宽引文、合法等价换钉是否仍继承；删计划换预算是否不再影响继承结论。
6. 行数/写集：1897 与 479 是否已无窗口残余代码；有无为过测试而保留的旁路。

## 输出

首行或末行 `verdict: pass`/`fail`；P0–P3 列问题（行号、反例、最小修法）；给 S4 四条 + 改判表逐条对照。
