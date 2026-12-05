- **P0：无。**

- **P1 — 已放宽收口断言，拒绝 AC-152/c5 放行。** [test_t12fix2_write_isolation.py:487](/F:/codist/tests/test_t12fix2_write_isolation.py:487) 将原来的 `exit=0、gaps=[]` 改为接受已知失败；保留写隔离断言不能抵消这一弱化。**修法：**恢复两条成功断言，让产品缺口继续红，在回执“应另派”中登记，不能据此宣告全绿。

- **P1 — 兼容入口把“四类型”旧判据用于“五类型”新验收。** [test_worker_contract.py:17](/F:/codist/tests/test_worker_contract.py:17) 继承的 [test_m6_review.py:78](/F:/codist/tests/test_m6_review.py:78) 明确要求拒绝 `code`，第 91–92 行只验证四类；但 PRD rev33 的 AC-152/c2 已要求五类。因此缺口不止 c5。**拒绝作为当前 AC-152 验收入口接受**；继承本身不构成伪造 M7，但不能证明新契约。**修法：**保留历史测试，另派补齐当前五类型与 `code @2` 验收；本轮如实登记 c2/c5 缺口，不用旧测试证明新需求完成。

- **P2 — 15 条 portability 豁免不满足本轮范围与 R1 登记要求。** [PORTABILITY-EXEMPTIONS.json:55](/F:/codist/docs/PORTABILITY-EXEMPTIONS.json:55) 起的记录确实对应历史评审命令，冻结理由合理；但文件不在允许清单内，新增项也都没有 owner，只有 reason/due。**拒绝当前版本。修法：**撤回本轮新增项，另派由有权方登记带 owner、到期日及证据引用的冻结；保留历史评审原文。

- **P2 — 当前入口输出证据未落盘。** [test_contract_e2e.py:235](/F:/codist/tests/test_contract_e2e.py:235)、[test_next_stage.py:244](/F:/codist/tests/test_next_stage.py:244) 的注释不能代替 prompt 要求的 stdout/exit 收据。现有旧日志指向 rev32，本轮全量日志仅证明修改后的测试通过；未找到当前 EP-02/EP-04、`next` 的独立输出。**修法：**保存对应命令的完整输出和退出码；评审落盘后在报告记录 `test_real_root_starts_the_m6_drawing_after_m5c_closed` → `test_real_root_starts_the_m7_worker_drawing_after_m6_closed`。报告目前未生成符合时序要求，本身不是问题。

- **其余核对：P0/P1/P2 无。** 未新增 skip、expectedFailure 或空断言；next、owner_handover 的更新有当前事实依据。`test_audit_fixes.py` 从注册文件读取字节计算 sha256/长度，pins/materials/rubric/coverage 齐全、P2 带 owner/due，仍走真实注册门。`review_evidence()` 保留了 `@2` 优先、legacy 兜底以及 placeholder/debt 两条路径。以上为只读复核，未运行测试。