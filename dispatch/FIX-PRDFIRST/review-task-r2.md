# 评审题目 r2：PRD 首图评审门认 `codist/review@2`（复审）

你是本仓的独立评审者，只读。**不要修改任何文件，不要跑测试套件，不要 Git 写操作。**
请对照 r1 的 P0/P1/P2 逐条复核，并只报仍然存在的 P0/P1/P2。每条带 `file:line`、
问题、可执行修法。

## r1 结论

`STATUS: fail`，P0=0，P1=1，P2=5。r1 原文在 `dispatch/FIX-PRDFIRST/codex-r1.md`。

## 本轮已修的对应关系

1. **P1（快照自洽不等同注册事实）**
   `_registered_prd_machine` 现在在核完同文件 `prd_hash == prd_hash(machine)` 后，还调
   `review_store.registered_content_hash(root, "prd", prd_id, revision)`，要求它等于 machine
   重算值；快照被改小并重算同文件哈希时，注册表/账本哈希对不上 → 拒绝。
   新增 `test_t2i_snapshot_damage_is_not_mistaken_for_an_unregistered_prd`。

2. **P2（coverage 坏类型触发 TypeError）**
   `_coverage_gap_findings` 先判 `coverage.<field>` 是否为 list；不是则直接
   `E_DECISION_INCOMPLETE /review/coverage/<field>`，不迭代非容器。
   新增 `test_t2e_bad_coverage_item_type_is_refused`。

3. **P2（gates 返回坏形状崩溃）**
   `_review2_gate_findings` 现在先要求 `registration` 是对象、`verdict` 是非空字符串、
   `findings` 是数组；任一不满足 → 非空 `E_DECISION_INCOMPLETE`。
   新增 `test_t2f_gate_exception_is_a_block_not_a_crash` /
   `test_t2g_gate_bad_return_shape_is_a_block_not_a_crash`。

4. **P2（`/coverage*` 过滤过宽）**
   改为只去重 gate 的“scope 的 X 没有被 coverage 覆盖”这一类 `E_FIELD_MISSING`
   （`/coverage/req_refs`、`/coverage/ac_refs`）；类型/格式错误原样透出。
   新增 `test_t2e` 与 `test_t2h_all_gate_findings_filtered_still_blocks`。

5. **P2（注册读取异常/快照损坏被伪装成未注册）**
   `_review2_gate_findings` 直接调 `review_store.registered_revisions`：
   读失败（StoreError）→ `E_DECISION_INCOMPLETE`；
   该 revision 不在已注册集合 → `E_DECISION_MISSING`；
   快照损坏 → `E_DECISION_INCOMPLETE` 并点名坏文件。
   新增 `test_t2i` / `test_t2j_unregistered_prd_is_still_decision_missing` /
   `test_t2k_malformed_registry_is_a_read_failure_not_an_unregistered_prd`。

6. **P2（测试只覆盖 happy path）**
   新增：`test_t1b`（工作稿被改小，coverage 仍按注册快照的 3 条 REQ 核，缺 REQ-03 即拒）、
   `test_t2b`（少 AC）、`test_t2c`（artifact id/rev 不符）、`test_t2d`（bytes_len 不符）、
   `test_t2e` / `t2f` / `t2g` / `t2h` / `t2i` / `t2j` / `t2k`。
   现在 `tests/test_prd_first_picture_gate.py` 共 18 个用例。

## 复核要求

- 逐条判断 r1 的 P1/P2 是否真的消失，不要放过换一种写法的同一问题。
- 特别检查：`_is_gate_coverage_duplicate` 的 message 子串匹配是否会把真正的缺失吞掉；
  `review_store.registered_content_hash` 与 `registered_revisions` 的两次读取是否有 TOCTOU
  或把读取失败当未注册的残余。
- 仍按 P0/P1/P2 输出；P2 未归零则继续复审。
- 输出格式同 r1：

```
STATUS: pass | fail
P0: <n>
P1: <n>
P2: <n>
<逐条：P? file:line — 问题 — 修法>
```
