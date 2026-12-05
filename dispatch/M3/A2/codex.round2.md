**P0=0 / P1=2 / P2=2。仍有 2 项未处置 P1，建议暂不接纳 proposed。**

评审期间工作区发生外部更新；以下结论基于最后复核版本：721 条 prd、408 条 out_of_scope、37 条测试。段落前文摘要遗漏、REQ-72 原始来源节漏认领已修复，不计入阻断项。

1. **[P1] [anchor_claims.py:98](<仓库根>/src/codist/anchor_claims.py:98) 摘要仍未完整绑定条款正文。**  
   内存复现：`## A\n- 必须记录\n\n  用户姓名\n` 中把“用户姓名”改成“用户密码”，切分结果、摘要完全相同，旧判定通过 strict。标题 fallback 的代码块内容改动也不会改变 `body_digest`，因为 `_sections` 已提前丢弃围栏内容。此外，列表续行含规范词时会再次切成独立条款，按物理行产生重复切分。  
   → 按完整 Markdown 条目/段落确定边界；“不单独抽取代码条款”不能等同于“整节摘要忽略代码”。

2. **[P1] [claims.proposed.json:10158](<仓库根>/dispatch/M3/A2/claims.proposed.json:10158) 条款级语义回填仍有错误，不能凭 `basis:"clause"` 判定完成。**  
   `REQUIREMENTS.draft#19#c02–c05` 的 p0–p3 分级全部指向 REQ-19，但 REQ-19 规定通道回退、预算及争议流程；分级和债务应核对 REQ-15/18。另有 `REQUIREMENTS.draft#17#c09` 的“待确认”问题、`closure#16#c04` 的历史事故记录被判为 prd。生成器仍以旧章节 verdict 选择默认分支，再标记 clause。  
   → 逐条修正 target、历史与未决分类，并复查相同默认分支生成的记录；统计变化不能替代语义复核。

3. **[P2] [claims_check.py:241](<仓库根>/src/codist/claims_check.py:241) `kind` 只检查枚举，不核对真实形态。**  
   将真实 bullet 改标为 `heading`，strict 仍返回 `[]`；`basis` 在 clause/section 间改写也不影响结果。摘要检查没有被此绕过，但审计元数据可以失真。  
   → 由切分器提供真实 kind 并比较；明确 basis 是判定声明，不能作为逐条复核的证明。

4. **[P2] [claims_check.py:185](<仓库根>/src/codist/claims_check.py:185) 非真实 REQ 字符串被清洗后接受。**  
   把合法 target 改成 `"REQ-33,"`，strict 仍通过；非 strict 则会按未知 target 拒绝。  
   → 多目标识别后，对原始单目标字符串执行精确 REQ 成员检查，拒绝残留分隔符。

其余重点核验结果：

- **strict 反例有效**：缺失、undecided、空/未知 target、各类多目标、空 reason、merged、waived、锚点豁免均拒绝；digest/full_digest/body_digest 不匹配时不会认领 REQ；to_prd 不计覆盖。
- **id** 不含行号；插空行、前一节增删条款不改变后节 id。节内插入导致后续序号移动，判据已有说明。
- **五个标题例外**最新版本均为 prd，语义有正文支撑，可接受显式例外方向，但完整摘要仍受 finding 1 限制。90 条 REQ 均有机械校验未漂移的 prd 认领，不能据此宣称语义全对。
- **统计复算吻合最新版本**：237 条 verdict 变化、122 条 prd→out、52 条非 prd→prd，其中 merged→prd 49 条、out→prd 3 条；改 target 10 条。
- **指定抽查**：decisions#04 实际为六条 prd→33/81/28/33/08/08，c02 为 out，并非七条全部 prd。repair#02、scope-drift#02 确属问题分析。REQUIREMENTS#11#c15 已被 REQ-49 取代；c10 仍归 REQ-05，其启动器部分冲突仅有 note，尚未消歧。
- **结构项**：74 条表头全部 out；抽查统计表、变更历史表数据行均为 out。

验证与边界：

- proposed strict、proposed 非 strict、正式 `claims check`、`sources check --prd` **均 exit 0**。
- 完整目标测试：**`Ran 37 tests / FAILED (errors=2)`**；两项 CLI 测试因只读沙箱无法创建临时目录而失败。其余三组单独运行：**`Ran 35 tests / OK`**。测试有真实反例及错误码断言，但未覆盖上述遗漏。全量测试因同一临时目录限制未运行。
- 相对 HEAD，`drawings/**`、`prd/**`、`reqdiscuss/**`、账本及旧测试均无差异；正式 claims 仍为旧 schema v1、1129 条。本评审未修改文件、账本或 Git。