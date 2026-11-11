# 只读复审：PRE-M6 T03 三件修补（r2）

你是只读评审者。**不许运行测试套件**，不许修改任何文件，不许 commit。
仓库：`F:\codist`，HEAD `bd9ebf8`，本轮改动未提交。
先读 `dispatch/PRE-M6/2026-11-12/T03-fixes/prompt.md`（任务书）与
`dispatch/PRE-M6/2026-11-12/T03-fixes/codex-r1.md`（你上一轮的结论），
再用 `git diff` 核对当前状态。

## r1 两条 finding 的处置

### P2（已修，请复核）

`tests/test_contract_checklist.py::test_malformed_refs_are_still_rejected` 原来把
`AC-1234` 只改到 checklist.ref，没有加入 scope；这样即便正则退化成 `AC-\d+`，
它也会因为“不在 scope”而同样报 `E_CHECKLIST_DANGLING`，用例挡不住位宽退化。
现在先把非法 token 追加进 `scope.ac_refs`，再断言仍报悬空。已用一次性
monkeypatch（把 `REF_TOKEN` 换成 `(?:REQ|AC|DEC)-\d+`）验证：加强后的用例会红
（AC-1、AC-1234 两个 subTest 失败），正常实现下绿。请从代码判断这个加强是否成立。

### P1（不采纳，请复核理由）

`src/codist/decision.py:45` 的 `DEC_ID_PATTERN` 仍是 `DEC-\d{2}`。不把它改成 2～3 位，
理由如下：

1. **任务边界**：A2 明确只要求两处——`REF_TOKEN` 与 `checklist.py:1177` 的
   `AC_ID_PATTERN`（manual 的 ac_id）。任务书写“不要顺手改别的东西”。`decision.py`
   不在其中。
2. **DEC 的既有契约就是两位**：`decision.py` 文档写明“``id`` 形如 ``DEC-01``”，且
   `tests/test_decision_record.py:116` 把 `DEC-001` 列为必须拒绝的非法 id。改成
   `\d{2,3}` 会直接把这条既有契约测试判红，等于在本任务里改另一件事的语义。
   PRD 里也没有三位 DEC；A2 的现实触发是 `AC-101…AC-164`。
3. **没有放宽解析**：`_dangling_refs` 在 `REF_TOKEN.fullmatch` 之后仍要求 token 出现在
   `decision_ids`（checklist）或真实 scope。三位 DEC 只有在真的存在一条 `DEC-101` 决策
   记录时才能解析；而当前 `decision.py` 会拒绝该记录。所以 `full` 门禁不会因为
   `REF_TOKEN` 接受三位 DEC 而放过悬空引用。`REF_TOKEN` 在这里只是形状预筛，不是
   解析权威。
4. 这是既有的前向不对称，不是 A2 引入的回归。若未来真引入三位 DEC，正确做法是先在
   `decision.py` 改权威常量，再让 checklist 复用；不应在本任务里顺手扩。

**请明确回答**：这个“不采纳”是成立的范围判断，还是仍应视为 P1 阻塞？如果仍阻塞，
给出不违反上述任务边界的最小改法（不是“去改 decision.py”四个字）。

## 重新回答 r1 的四个问题

① A1 的过滤判据会不会把该测的图漏掉；
② A2 是否只改了位宽、有没有放宽解析；
③ A3 是否与实际行为一致；
④ 新增/加强后的 case 是否真能失败（把修复回退或把正则放宽后应红）。

## 输出格式

先给结论：`PASS` 或 `FAIL`。然后按严重度列 findings（P0/P1/P2/P3），每条写
`文件:行 | 问题 | 为什么 | 建议`。没有的级别写“无”。最后写“未能证明的事项”。
