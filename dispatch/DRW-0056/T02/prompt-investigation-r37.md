# 独立调查：DRW-0056/T02 剩余 8 项文档测试红灯（只读，不改代码）

你是独立调查 worker。**不改任何生产代码、不改测试、不 commit**。
唯一的写权限是最后把报告写到 `dispatch/DRW-0056/T02/investigation-r37-result.md`。
本班职责：给出一份可执行的裁定书，不要写代码补丁。

## 0. 环境

```powershell
cd F:\codist
$env:TEMP='F:\codist\.tmp'; $env:TMP='F:\codist\.tmp'    # 沙箱只许写工作区，系统 TEMP 会被拒，不设就会看到几十个假错误
$env:PYTHONPATH='src'
E:\python\python.exe -X utf8 -m unittest tests.test_doc_review_run.DocReviewRun.test_delta_middle_hop_changed_slice_only
```

基线：`tests.test_doc_review_run` 38 项里 8 项红；`tests.test_m6_review` 66 项 OK；另 5 组回归 93 项 OK。
这 8 项是 T02（文档评审执行 + 逐项证据）最后一批验收项，已经修过一轮没收敛，按规则必须独立调查。

## 1. 8 项红的原文

| # | 测试 | 断言原文 |
|---|---|---|
| 1 | `test_conflicting_same_rev_prior_bindings_rejected` | `True is not false : []`（期望被拒，实际放行） |
| 2 | `test_delta_confirmed_milestone_round_trip` | `True is not false` |
| 3 | `test_delta_coverage_needs_prior_evidence` | `False is not true : [{'code': 'E_REVIEW_RECORD_STALE', ... 'message': '继承项 AC-01 来源元数据残缺、版本非法或与权威来源不匹配'}]` |
| 4 | `test_delta_equivalent_repin_with_valid_task_traces` | 同上 |
| 5 | `test_delta_middle_hop_changed_slice_only` | `'prior_evidence_unverifiable' != 'prior_pins_unverifiable'` |
| 6 | `test_delta_prior_replay_requires_historical_facts` | `False is not true : [... 'message': '未改可继承项 AC-01 不得声明为本轮 current 覆盖']` |
| 7 | `test_document_fact_boundaries` | `'up_snaps' unexpectedly found in 'verify_document_receipt'`：`{'snap': replay_up_snaps[emat]} if emat in replay_up_snaps else {}` |
| 8 | `test_missing_raw_does_not_mask_exec_conflict_or_io_error` | `'E_RUBRIC_FACTS_UNREADABLE' != 'E_REVIEW_RECORD_STALE'` |

## 2. 已知线索（当作假设，不当结论）

1. **祖先节点是"薄节点"**（来自 R33 的记录）：`review_checks._ensure_anc(srev)`（约 1622 行）只查
   `node_cache`，而祖先节点多由 `_load_mid_node`/`mid_cache` 产生，只有 `pin_map`、没有
   `report`/`ref`/`verified`/`origin_by_pair`。`_verify_edge`（约 1644 行）随后拿
   `canonical_bytes(anode["report"])`、`anode["ref"]["sha256"]`、`anode["verified"]` 去比，
   于是返回 False，上层统一报"来源元数据残缺"。
   R32 曾经是通过"调用方把直接前报祖先构造成富节点"才过的，R33 这层被拆掉了。
2. **失败码顺序**：`_check_prior_inputs` 里 `delta_missing[pair]` 先判"证据不可核"
   （约 1690 行）再判 `base_pin_st != "eq"`（约 1692 行）→ 第 5 项拿到
   `prior_evidence_unverifiable` 而不是 `prior_pins_unverifiable`。要判断哪条优先级才是对的。
3. **`.raw` 凭据**：只有 `doc_snapshot.seal_prior_bytes` 可构造 `SealedBytes`（测试断言唯一构造点）；
   第 7 项要求"要不要比对"不能取决于"有没有上游快照"，缺快照必须阻断或另行取证，不许静默跳过。
4. 上一轮（R36）已经发现**有一条测试断言本身是错的**（它要求"新操作沿用旧操作的计划"，
   等于要求跨操作缓存），已由督导改判为"同一操作内首读 + 新操作不得继承"。所以：
   **本批很可能也混着"断言错"与"实现错"，不要默认全是实现的锅。**

## 3. 要你回答的问题（逐项，不要泛泛而谈）

对 8 项每一行给：

1. **判定**：实现缺陷 / 测试夹具错 / 测试断言错 / 两者都有。
2. **根因**：具体到函数与行号，说明数据是怎么变成现在这样的（谁写的薄节点、谁先判了错码）。
3. **可根治的判据**：修完之后"什么必须成立"，用一句话写成可检验的不变量。
4. **最小实现要点**：改哪个函数、加什么判断，**不要贴大段补丁**，3–6 条要点即可。
5. **副作用**：会不会动到 m6 那 66 项与 93 项回归？会不会让"缺材料/篡改"被放行？
6. 若判定"断言错"：给出应该改成的断言，并说清为什么这不是削弱门禁。

最后再给一节 **"统一处置建议"**：这些项该按什么顺序修、有没有一个共同的结构收口
（例如"所有前驱节点只允许一种形状：富节点，薄节点在入口处一律升级"），
以及**有没有更便宜的根治方案**（避免为了 8 个测试写一套新的证明机制）。

## 4. 输出

写到 `dispatch/DRW-0056/T02/investigation-r37-result.md`（用你的写文件能力；这是唯一允许写的文件）。
结构：结论先行（一句话）→ 逐项表 → 统一处置建议 → 风险与不做的事。
不要改 `src/`、`tests/`、账本、图纸、ARCH、`reviews/`。
