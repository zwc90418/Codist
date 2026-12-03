STATUS: done

# DRW-0056/T02 修复收据（R23：按第二次调查落实「受信可见窗口」）

## 1. 结论

已按 `dispatch/M10/investigation-0056-visible-window-result.md`（`verdict: sound-with-changes`）与 `dispatch/DRW-0056/T02/astra-r22.md` 完整落实 6 项「受信可见窗口」改造，关闭 R22 全部 **4 条 P1 + 3 条 P2** 及中间版缺窗口缺口，并补齐端到端（含真实 `run_document_review` 派题名单与 `verify_document_receipt` 重放）正反双向回归与线性缩放断言：

- **写集与约束**：仅修改 `src/codist/doc_review.py`（**556** / ≤600）、`src/codist/review_checks.py`（**2157** / ≤2200）、`tests/test_doc_review_run.py`（4928 行）、`dispatch/DRW-0056/T02/report-r23.md`；未 commit，未改图纸/账本/PRD/ARCH/reviews，未自发评审，未删断言或放宽判据。
- **回归结果**：`tests.test_doc_review_run` **16/16** 全绿，6 个关联回归套件 **159/159** 全绿，`git diff --check` 退出码 **0**。

## 2. 六项实现与 R22 缺陷关闭对照

| 需求 / R22 项 | 实现要点与位置 | 端到端回归（`tests/test_doc_review_run.py`） | 结果 |
|---|---|---|---|
| **1. 受信窗口与冻结计划** | `doc_review.py`: `SHARD_METHOD`（`L14`）、`plan_content_shards`（`L343`）、`_execute_shards`（`L376`）、`_assemble_bundle` 在 `exec` 绑定 `content_shards` + `shard_method`（`L439-L465`）、`run_document_review` 校验冻结计划预算/快照一致性（`L478-L515`）、`shard_char_windows`（`L113`）对无 `content_shards` 旧包检出 CRLF 切口歧义；`review_checks.py`: `_verify_shard_executions`（`L1267`）、`verify_document_receipt` 输出 `window_ctx`（`L1340`）、`document_receipt_inputs` 先算 `facts` 与 `upstream_excerpts` 再冻结 `shard_plan`（`L2111`）。 | `_assert_r23_visible_window_regressions`: 25/26 字节同 prompt 双切口实证；`r23_crlf_shard_boundary`（`L3844-L3929`）含新包篡改 `content_shards` 拒 `E_REVIEW_RECORD_STALE`、新包同切口继承与移位进 `delta_current`、旧包歧义切口落 `prior_evidence_unverifiable`、无关命中仍可继承；`r23_p1_2_intratok` 预算不一致拒 `E_REVIEW_RECORD_STALE`。 | 正 + 反 + 篡改 + 实派，PASS |
| **2. 结构位置守恒，偏移可移**（含 R22 P1-1） | `review_checks.py`: `_tag_json_node`（`L1543`）、`_ms_obj_tags`（`L1563`）、`_slice_spans`（`L1584`）为 PRD / ARCH / 图纸 / 里程碑统一建立对象身份、字段/数组元素与键标签；`_check_binding_target`（`L1839`）与 `_span_visible`（`L1809`）按结构坐标 + 解码值摘要 + 单位偏移核对引用原始字节，并在该跳目标窗口（分片 / 160 字符上游前缀）内核对可见性与半 CRLF 对齐。 | `r23_p1_1_upstream160`（`L3537-L3590`）：161 空格移出 160 字符进 `delta_current` 且实派 `T01`、挤出前 10 选行进 `delta_current` 且实派 `T01`、仍在选行与前缀内合法 `inherited` 且不派发并重放通过；保留 R18 `enabled→no longer enabled`、U+2028 位移、宽引文、`prefix` 与 `😀↔\ud83d\ude00` 双向正例。 | 正 + 反 + 实派 + 重放，PASS |
| **3. 逐处命中**（含 R22 P1-2） | `review_checks.py`: `_norm_evidence`（`L1903`）删除 `dict.fromkeys`，经 `_kmp_find_all`（`L1709`）线性枚举全部命中（含重叠）；`_evidence_preserved`（`L1917`）逐处核对并以 `used_spans` 禁止单个目标命中抵偿两处来源命中；PRD/图纸/ARCH 各自带唯一对象身份，杜绝关联 AC、相邻任务、他片替代。 | `r23_p1_2_intratok`（`L3593-L3672`）：词元内分片改片内首处进 `delta_current` 且实派、仅改片外二处合法 `inherited`、同片两处只改二处进 `delta_current` 且实派；`r23_p1_2_req_ac_swap`（`L3673-L3697`）：PRD `REQ-01` 与关联 `AC-01` 互换拼写进 `delta_current` 且实派。 | 正 + 反 + 实派 + 重放，PASS |
| **4. 围栏/换行/截断断口**（含 R22 P1-4, P2-1, P2-2） | `doc_review.py`: `build_window_span`（`L159`）逐字符建立展示到原文映射及 O(1) 断口前缀计数 `gpre`/`zpre`，将逻辑换行映回实际 LF/CRLF/裸 CR/分隔符残段，仅连接缺口两侧判跨断口；`review_checks.py`: `_hit_zone`（`L1771`）与 `_hit_binding`（`L1786`）按每次实际命中 `[rs, re_)` 分别认定 `outside`/`fence`/`block`/`cross` 并记录命中自身行与原始字节，申报行碰到围栏不改变栏外命中归属。 | `r23_p1_4_cross_fence_crlf`（`L3741-L3772`）：跨开围栏申报行 `first\nsecond` 改 CRLF 进 `delta_current` 且实派、保 LF 继承；`r23_p2_1_fence_boundary_outside`（`L3774-L3796`）：申报行碰闭围栏但命中仍在栏外合法继承；`r23_p2_2_leading_nl`（`L3798-L3834`）：超 160 字符行后 `\n"title":` 保 LF 继承、改 CRLF 进 `delta_current`；`r23_crlf_shard_boundary` 分片恰起自 CRLF 残段 `\nQ` 正常识别。 | 正 + 反 + 实派，PASS |
| **5. 重复 `id` 局部核验对称**（含 R22 P1-3） | `review_checks.py`: `_extract_bindings_for_vis` 对 `milestones` 源端 `ok=True/False` 使用同一 `_local_ms_info` + `_binding_within_local_ms` 局部证明条件（要求整段引文落在唯一干净对象 `ospans[mid]` 内），`_evidence_preserved` 在索引失败分支仅使用 `local_bnds`。 | `r23_p1_3_dupid_wide_comma`（`L3699-L3739`）：`alpha"},` 宽引文伸出 M1 边界，干净源→重复目标、重复源→重复目标均落 `delta_missing[prior_evidence_unverifiable]` 且不派发；干净源→干净目标合法继承；保留 `5b)` 干净 M1 内部互换进 `delta_current` 且实派。 | 四组组合 + 实派，PASS |
| **6. 中间版缺窗口与线性性能**（含 R22 P2-3） | `review_checks.py`: 删除 `obj_slice` 与 `tinfo is None` 的 `continue` 放行；`_load_mid_node`（`L1969`）与 `_build_replay_window`（`L1959`）传递 `prior_chain` 已核节点窗口，无窗口中间跳一律置 `saw_unver=True`（仅保留全文本反证 `mid_changed`，绝不放行 `ok`）；`_kmp_find_all` + 单调游标 `_rel_ovs_sorted` + 零整词元复制 `_tok_slice_eq`（`L1727`）。 | 更新 `in3_rev`、`test_delta_reverted_item_cannot_skip_registered_predecessor`、`nl_pos`（`L3368-L3390`）、`mh_root` 补齐 `prior_chain[2]` 受信窗口正例，同时保留无窗口中间跳落 `prior_evidence_unverifiable` 对照；线性性能（`L3931-L3951`）验证 256/512/1024 长重叠命中 `_str_units` 调用 1+1 次、`_kmp_find_all` 调用 1+1 次（零整词元复制）。 | 正 + 反 + 性能计数，PASS |

## 3. 验证收据

| 检查项 | 命令 | 退出码 | 结果 |
|---|---|---:|---|
| 文档评审端到端套件（16 项） | `PYTHONPATH=src E:\python\python.exe -X utf8 -m unittest tests.test_doc_review_run -v` | `0` | `Ran 16 tests in 16.042s — OK` |
| 6 个关联回归套件（159 项） | `PYTHONPATH=src E:\python\python.exe -X utf8 -m unittest tests.test_review_channel tests.test_review_run_path tests.test_milestones tests.test_review_model tests.test_milestones_confirm tests.test_m6_review` | `0` | `Ran 159 tests in 4.330s — OK` |
| 写集空白/格式检查 | `git diff --check` | `0` | 无输出（0 问题） |

## 4. 文件行数核对

| 文件 | 当前行数 | 上限 | 判定 |
|---|---:|---:|---|
| `src/codist/review_checks.py` | 2157 | ≤ 2200 | 通过 |
| `src/codist/doc_review.py` | 556 | ≤ 600 | 通过 |
| `tests/test_doc_review_run.py` | 4928 | 测试文件 | 通过 |
