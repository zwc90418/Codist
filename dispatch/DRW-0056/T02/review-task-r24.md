# DRW-0056 / T02 复审（R24：R23 受信窗口修复后）

只读评审（`gpt-6.2-astra`，high，不跑测试、不写文件）。复核 `dispatch/DRW-0056/T02/astra-r22.md` 的 4 P1 + 3 P2 是否关闭，以及 R23 是否引入误杀。

## 写集与行数

`src/codist/review_checks.py` 2157/2200、`src/codist/doc_review.py` 556/600、`tests/test_doc_review_run.py`、`dispatch/DRW-0056/T02/**`。督导复跑：16/16、159 回归、`git diff --check` 均 exit 0。

## R23 声称的改动

1. `doc_review` 新增 `plan_content_shards`/`shard_char_windows`/`replay_shard_plan`/`build_window_span`，把 `content_shards`+`shard_method` 纳入受信 `exec`；旧包无清单时枚举全部相容 CRLF 切口，全一致才放行。
2. `review_checks` 统一对象身份/字段/元素标签（`_tag_json_node`/`_ms_obj_tags`/`_slice_spans`），逐处命中用 KMP + 单调游标 + `_tok_slice_eq` + `_span_visible` + `used_spans` 去抵偿；每跳目标可见窗口与半 CRLF 对齐；按实际命中区间认 `outside/fence/block/cross`。
3. 删除 `obj_slice`/`tinfo is None` 的 `continue`；`prior_chain` 传递受信窗口；`document_receipt_inputs` 先冻结 `shard_plan` 再分流。

## 重点追问

1. 受信窗口：`content_shards`/`shard_method` 是否真的覆盖“两种切法 prompt 相同”的歧义？旧包无清单枚举切口是否完备（CRLF/LF/裸 CR 组合）？
2. 结构位置守恒：前文插入 U+2028、`😀 ↔ \ud83d\ude00`、`prefix` 等价转义等合法位移是否仍继承；`enabled → no longer enabled` 是否证变？
3. 逐处命中：重叠命中、同片两处同词、一个目标命中去抵偿两处来源、跨分片/关联 AC 替代，是否都封住？
4. 无标签/散文/围栏：申报行范围跨围栏、`alpha` 栏外、半 CRLF 对齐，是否有新误判？
5. 重复 `id` 局部证明：`alpha"},` 尾逗号越界应为 `unverifiable`；干净互换应 `delta_current`；两侧条件是否同一？
6. 误杀：`PLAN_SCHEMA` 中间版、`prior_chain` 有/无窗口、旧包无 `content_shards` 的历史注册文档，是否仍能合法继承？
7. 性能：256/512/1024 的线性断言是否真走生产路径；`_kmp_find_all` 缓存键是否跨版本串味？

## 输出

首行或末行 `verdict: pass`/`fail`；P0–P3 列问题（行号、反例、最小修法）；给 R22 七项逐条对照表。
