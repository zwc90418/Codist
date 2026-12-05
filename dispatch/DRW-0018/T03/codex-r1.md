**发现 P2 三项、P3 一项；P0/P1 未发现。** 本轮只读文件、diff 和 worker 证据，未运行测试。

1. **P2：c3 的入口验证是假阳性。**  
   [tests/test_m5c_rules.py:688](F:/codist/tests/test_m5c_rules.py:688)：夹具缺少 `architecture.arch`，会在 `drawing.py:694–696` 的结构门短路；而且 `validate_machine()` 本身不调用 `register_check()`，过滤后没有 `E_CHECK_MISSING` 不能证明真实注册链兼容。前半段直接调用注册判据的断言有效。  
   **修法：**使用合法、已注册的 @6 夹具经过包含注册判据的完整入口，断言无阻断，并核对幂等重放不新增注册事件；同步修正收据描述。

2. **P2：REQ-126 要求的 RUN6 证据未交付。**  
   [dispatch/DRW-0018/T03/receipt.md:26](F:/codist/dispatch/DRW-0018/T03/receipt.md:26)：现有证据是单测、全量测试及旧图检查，不能替代 [PRD-0001.md:1588](F:/codist/prd/PRD-0001.md:1588) 明确要求的 RUN6 实验收据。  
   **修法：**补齐同输入、同提示词的 RUN6 收据及逐项 blocking finding 解释；若另行派工，由督导明确登记承接任务，不能将 REQ-126 标为完整验收。

3. **P2：越界修改仍待督导裁决。**  
   [dispatch/DRW-0018/T03/receipt.md:124](F:/codist/dispatch/DRW-0018/T03/receipt.md:124)：`drawing_codes.py` 两处文案同步技术上必要，投影测试确实逐字核对；但任务 prompt 第 15 行明确要求越界先申请，事后 `propose(repair)` 尚不构成授权。  
   **修法：**由督导对这两处精确补丁作出 repair 裁决并记录后验收；无需为消除越界记录而制造文档与常量漂移。

4. **P3：迁移数量表述不准确。**  
   [dispatch/DRW-0018/T03/receipt.md:90](F:/codist/dispatch/DRW-0018/T03/receipt.md:90)：45 个 `.md` 包含 20 个 `dry-run.md`；实际图纸及候选稿为 25 个。  
   **修法：**改为“137 个文件，其中图纸及候选稿 25 个、干跑记录 20 个”。

其余核对：版本下限及已注册分支实现符合要求；c1/c2/c5 有效覆盖注册判据，c4 覆盖三键缺失。保留 @6 样本的用途合理，未发现迁移放宽无关断言或 upgrader 吞掉既有负例。日志记录 2494 tests、仅一条已注明失败，未见新增跳过或吞错。docs 与 skill 的本次版本口径一致。

**结论：不可收。**