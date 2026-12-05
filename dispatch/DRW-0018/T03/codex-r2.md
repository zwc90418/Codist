**r2：P0/P1 未发现；P2 三项，P3 两项。不可收。** 本轮只读代码、diff 和证据文件，未运行测试套件。

1. **P2：c3 已修复结构短路，但“六项检查器不替换”不成立。**  
   [tests/test_m5c_rules.py:711](F:/codist/tests/test_m5c_rules.py:711) 使用 `all_checkers()`；其[实现](F:/codist/tests/test_check_registry.py:69)将 checklist、decision、drawing_relations、prd_revision、ownership 五项替换成空函数。  
   当前用例确实经过 `drawing.py:972` 的 `register_check`，也断言事件数不增加，原来的结构短路问题已消除；但不能据此宣称真实六项检查全链兼容。  
   **修法：**去掉该替换，补齐真实检查器所需夹具，保留 `check_file == []` 和事件数不变断言，由 worker 重跑证据。

2. **P2：规则侧复验不足以关闭 REQ-126 的 RUN6 要求。**  
   [receipt.md:48](F:/codist/dispatch/DRW-0018/T03/receipt.md:48) 如实披露未重新生成，边界说明诚实。但[需求来源第 52 行](F:/codist/reqdiscuss/codist/2026-11-11-m5c-drawing-contract.md:52)要求“同前缀、同提示词、只换规则与 skill”。重查旧输出只能证明该图在新规则下消除了阻断，不能验证新 skill 的生成过程；此外 `--stage list` 不经过首次注册门。  
   **修法：**督导另派独立会话完成 RUN6，保留输入前缀、提示词、规则/skill 版本、生成产物和检查结果。可登记承接任务，但当前不能将 REQ-126 标为完整验收。

3. **P2：两处文案同步技术上必要，越界处置仍未闭环。**  
   [receipt.md:136](F:/codist/dispatch/DRW-0018/T03/receipt.md:136)仍只有追认申请。[投影测试](F:/codist/tests/test_drawing_codes_have_fix.py:85)确实逐字比较 fix 文案，两处补丁本身合理；但[任务书第 15 行](F:/codist/dispatch/DRW-0018/T03/prompt.md:15)明确要求越界先申请。  
   **修法：**督导对这两处精确补丁记录 repair 裁决后验收。可以建议追认，不能把“先同步、后申请”本身视为已经授权；无需制造文档与常量漂移。

4. **P3：收据未完全更新到 r2。**  
   [receipt.md:14](F:/codist/dispatch/DRW-0018/T03/receipt.md:14)仍指向 r1 日志，第 20 行仍写 `validate_machine`；第 106、112、125 行的保留样本数也已过时。当前是 **8 个 Python 文件、23 处**，其中 `test_m5c_rules.py` 为 7 处。  
   **修法：**更新为 r2 日志、`check_file` 实际验证范围及当前计数。

5. **P3：警告解释范围过大。**  
   [receipt.md:45](F:/codist/dispatch/DRW-0018/T03/receipt.md:45)称“该图确实没写 consumes”，但图中入口和 T08 交付物存在 `consumes`。14 条警告对应的是 **T02–T06 的具体依赖边缺少匹配消费关系**，与规则一致；这证明声明证据不足，不自动证明执行顺序错误。  
   **修法：**限定到这 14 条边，并按边补消费关系或说明仅声明排序的理由。

r1 的迁移分类问题已修正：137 个文件，其中 25 个图纸/候选稿、20 个干跑记录。保留 @6 样本的用途合理；本次静态核对未发现 `upgrade_to_v7` 改写已有负例关键值或放宽原断言。现有日志记录 2494 tests、仅任务书注明的一项失败。

**最终结论：不可收。**