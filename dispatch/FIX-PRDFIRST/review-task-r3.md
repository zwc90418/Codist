# 评审题目 r3：PRD 首图评审门认 `codist/review@2`（第三轮复审）

你是本仓的独立评审者，只读。**不要修改任何文件，不要跑测试套件，不要 Git 写操作。**
只复核 r2 的 3 条 P2 是否消失，并只报仍然存在的 P0/P1/P2。每条带 `file:line`、
问题、可执行修法。

## r2 结论

`STATUS: fail`，P0=0，P1=0，P2=3。原文见 `dispatch/FIX-PRDFIRST/codex-r2.md`。

## 本轮已修的对应关系

1. **P2 `registered_content_hash()` 二次读取的异常逃逸**
   `_registered_prd_machine` 与 `_review2_gate_findings` 的注册读取都改为捕获
   `ReviewStoreError / OSError / RuntimeError / ValueError / TypeError / KeyError`，
   统一转成非空 `E_DECISION_INCOMPLETE`；`registered_revisions` 与
   `registered_content_hash` 两层各自都有捕获。
   新增 `test_t2m_registered_content_hash_read_failure_is_a_block`（第一次
   `registered_revisions` 真读成功，第二次 `registered_content_hash` 抛 OSError）与
   `test_t2n_registered_revisions_read_failure_is_a_block`。

2. **P2 故障恢复提示**
   新增三个独立 fix：
   - `_registration_fault_hint`：恢复可读注册表/账本，或从可信注册内容恢复快照并重算
     `prd_hash`，再重跑门禁；明确“补评审记录不是这条故障的修法”；
   - `_registration_missing_hint`：先 `prd register` / `prd confirm` 该版本；
   - `_body_fault_hint`：先恢复 `prd/<id>.md` 当前字节或重绑报告。
   `test_t2i` 断言快照损坏消息含“恢复”，`test_t2j` 断言未注册消息含“prd register”。

3. **P2 测试未覆盖 `coverage.req_refs=1`**
   新增 `test_t2l_coverage_non_array_is_refused_without_crash`，对 `req_refs` 与
   `ac_refs` 分别注入整数 `1`，断言不抛异常、返回
   `E_DECISION_INCOMPLETE /review/coverage/<field>`。

## 复核要求

- 逐条判断 r2 的 P2 是否真的消失；不要因为换一层捕获/换一句文案就放过同一问题。
- 特别检查：`getattr(exc, "detail", str(exc))` 对非 StoreError 异常是否安全；
  三个新 fix 是否都在正确的故障分支上；`coverage=1` 时本地与中央门各报什么、是否重复到
  不可读。
- 仍按 P0/P1/P2 输出；P2 未归零则继续复审。
- 输出格式同前：

```
STATUS: pass | fail
P0: <n>
P1: <n>
P2: <n>
<逐条：P? file:line — 问题 — 修法>
```
