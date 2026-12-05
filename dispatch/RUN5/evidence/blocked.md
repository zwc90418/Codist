# run5 阶段 4 阻塞：@7 方法存在性门与仅出图边界冲突

当前制品：drawings/DRW-0001.md，8 任务、13 AC（26 case）、10 REQ，schema codist/drawing@7。尚未注册。

直接阻塞码：E_CREATED_COVERAGE。最终同时存在 E_TECH_SUBSET。

依据：docs/DRAWING-CODES.md §8.21；tool/src/codist/drawing_checks.py 的 check_created_coverage 对具体测试方法执行 target.is_file() 与 _ast_has_method。缺文件即使被本任务 declarations.created 覆盖也拒绝。full 在写事件/注册前返回 findings。用户本轮明确禁止写实现代码且指出测试尚不存在，要求遇“先有实现才能注册”停止。

已做的三种表达（并非声称同码三次重试）：

1. 全部未来源码/测试/夹具列 deliverables 与 declarations.created，生产者不晚于引用任务；原始 case 仍因方法不存在被拒。
2. 每个 red 步骤明确 do、intent=red、业务 AssertionError、真实 wiring 符号和非零退出；green 保留原始 case/0。两种意图均受 AST 门检查，red 不能豁免。
3. do 明确真实施工先创建并可导入，produces 绑定创建步骤，消费与任务顺序明确。静态未来声明仍不能提供当前 AST，因此没有继续补空测试或伪造证据。

附加合同问题：E_TECH_SUBSET 将保留的 PRD 验收原文 confirmed_at、payload、seq、last_hash、system.recovered 及夹具目录末段等判为未选技术，甚至将反例“pid 抢锁”判成选型并存。没有删除词语、断言、步骤或改变技术选型以绕门。

停止条件来自用户本轮边界，不等待第三次同码调用；共两次门禁均 exit 2。首次 list 的普通格式/消费错误已在 full 前修正，full 只剩上述两码。没有写 src/、tests/、账本或注册表；上游制品 hash 已复核不变。评审仅占位债务，不代表独立终审或开工条件。

下一步：督导处理契约与仅出图现实的冲突后再安排后续轮次。当前不开始实现，不运行未来测试，不改 tool 冻结合同。

## 原始门禁输出（完整）

### codist drawing check drawings/DRW-0001.md --stage list

退出码：2

```text
E_CREATED_COVERAGE /tasks/0/steps/0/run/cmd: 被引用的测试方法 content_hash 无法证明：tests/red/t01/canonical.py 不存在
  fix: 被引用的 src/ tests/ 路径必须由不晚于该任务的 declarations.created 覆盖，或属于本图声明且工作树里已存在的文件；测试方法必须在文件里按 AST 真实存在
E_CREATED_COVERAGE /tasks/0/steps/1/run/cmd: 被引用的测试方法 content_hash 无法证明：tests/red/t01/canonical.py 不存在
  fix: 被引用的 src/ tests/ 路径必须由不晚于该任务的 declarations.created 覆盖，或属于本图声明且工作树里已存在的文件；测试方法必须在文件里按 AST 真实存在
E_CREATED_COVERAGE /tasks/0/steps/2/run/cmd: 被引用的测试方法 content_hash 无法证明：tests/red/t01/canonical.py 不存在
  fix: 被引用的 src/ tests/ 路径必须由不晚于该任务的 declarations.created 覆盖，或属于本图声明且工作树里已存在的文件；测试方法必须在文件里按 AST 真实存在
E_CREATED_COVERAGE /tasks/0/steps/3/run/cmd: 被引用的测试方法 content_hash 无法证明：tests/red/t01/canonical.py 不存在
  fix: 被引用的 src/ tests/ 路径必须由不晚于该任务的 declarations.created 覆盖，或属于本图声明且工作树里已存在的文件；测试方法必须在文件里按 AST 真实存在
E_CREATED_COVERAGE /tasks/0/steps/4/run/cmd: 被引用的测试方法 test_valid 无法证明：tests/test_contract_portable_hashes.py 不存在
  fix: 被引用的 src/ tests/ 路径必须由不晚于该任务的 declarations.created 覆盖，或属于本图声明且工作树里已存在的文件；测试方法必须在文件里按 AST 真实存在
E_CREATED_COVERAGE /tasks/0/steps/5/run/cmd: 被引用的测试方法 test_invalid_rejected 无法证明：tests/test_contract_portable_hashes.py 不存在
  fix: 被引用的 src/ tests/ 路径必须由不晚于该任务的 declarations.created 覆盖，或属于本图声明且工作树里已存在的文件；测试方法必须在文件里按 AST 真实存在
E_CREATED_COVERAGE /tasks/0/steps/6/run/cmd: 被引用的测试方法 test_valid 无法证明：tests/test_contract_signature_time_exception.py 不存在
  fix: 被引用的 src/ tests/ 路径必须由不晚于该任务的 declarations.created 覆盖，或属于本图声明且工作树里已存在的文件；测试方法必须在文件里按 AST 真实存在
E_CREATED_COVERAGE /tasks/0/steps/7/run/cmd: 被引用的测试方法 test_invalid_rejected 无法证明：tests/test_contract_signature_time_exception.py 不存在
  fix: 被引用的 src/ tests/ 路径必须由不晚于该任务的 declarations.created 覆盖，或属于本图声明且工作树里已存在的文件；测试方法必须在文件里按 AST 真实存在
E_CREATED_COVERAGE /tasks/1/steps/0/run/cmd: 被引用的测试方法 verify_chain 无法证明：tests/red/t02/ledger_core.py 不存在
  fix: 被引用的 src/ tests/ 路径必须由不晚于该任务的 declarations.created 覆盖，或属于本图声明且工作树里已存在的文件；测试方法必须在文件里按 AST 真实存在
E_CREATED_COVERAGE /tasks/1/steps/1/run/cmd: 被引用的测试方法 verify_chain 无法证明：tests/red/t02/ledger_core.py 不存在
  fix: 被引用的 src/ tests/ 路径必须由不晚于该任务的 declarations.created 覆盖，或属于本图声明且工作树里已存在的文件；测试方法必须在文件里按 AST 真实存在
E_CREATED_COVERAGE /tasks/1/steps/2/run/cmd: 被引用的测试方法 verify_chain 无法证明：tests/red/t02/ledger_core.py 不存在
  fix: 被引用的 src/ tests/ 路径必须由不晚于该任务的 declarations.created 覆盖，或属于本图声明且工作树里已存在的文件；测试方法必须在文件里按 AST 真实存在
E_CREATED_COVERAGE /tasks/1/steps/3/run/cmd: 被引用的测试方法 verify_chain 无法证明：tests/red/t02/ledger_core.py 不存在
  fix: 被引用的 src/ tests/ 路径必须由不晚于该任务的 declarations.created 覆盖，或属于本图声明且工作树里已存在的文件；测试方法必须在文件里按 AST 真实存在
E_CREATED_COVERAGE /tasks/1/steps/4/run/cmd: 被引用的测试方法 test_valid 无法证明：tests/test_contract_event_envelope.py 不存在
  fix: 被引用的 src/ tests/ 路径必须由不晚于该任务的 declarations.created 覆盖，或属于本图声明且工作树里已存在的文件；测试方法必须在文件里按 AST 真实存在
E_CREATED_COVERAGE /tasks/1/steps/5/run/cmd: 被引用的测试方法 test_invalid_rejected 无法证明：tests/test_contract_event_envelope.py 不存在
  fix: 被引用的 src/ tests/ 路径必须由不晚于该任务的 declarations.created 覆盖，或属于本图声明且工作树里已存在的文件；测试方法必须在文件里按 AST 真实存在
E_CREATED_COVERAGE /tasks/1/steps/6/run/cmd: 被引用的测试方法 test_valid 无法证明：tests/test_contract_event_authority.py 不存在
  fix: 被引用的 src/ tests/ 路径必须由不晚于该任务的 declarations.created 覆盖，或属于本图声明且工作树里已存在的文件；测试方法必须在文件里按 AST 真实存在
E_CREATED_COVERAGE /tasks/1/steps/7/run/cmd: 被引用的测试方法 test_invalid_rejected 无法证明：tests/test_contract_event_authority.py 不存在
  fix: 被引用的 src/ tests/ 路径必须由不晚于该任务的 declarations.created 覆盖，或属于本图声明且工作树里已存在的文件；测试方法必须在文件里按 AST 真实存在
E_CREATED_COVERAGE /tasks/2/steps/0/run/cmd: 被引用的测试方法 verify_reference 无法证明：tests/red/t03/artifact_io.py 不存在
  fix: 被引用的 src/ tests/ 路径必须由不晚于该任务的 declarations.created 覆盖，或属于本图声明且工作树里已存在的文件；测试方法必须在文件里按 AST 真实存在
E_CREATED_COVERAGE /tasks/2/steps/1/run/cmd: 被引用的测试方法 verify_reference 无法证明：tests/red/t03/artifact_io.py 不存在
  fix: 被引用的 src/ tests/ 路径必须由不晚于该任务的 declarations.created 覆盖，或属于本图声明且工作树里已存在的文件；测试方法必须在文件里按 AST 真实存在
E_CREATED_COVERAGE /tasks/2/steps/2/run/cmd: 被引用的测试方法 test_valid 无法证明：tests/test_contract_external_evidence.py 不存在
  fix: 被引用的 src/ tests/ 路径必须由不晚于该任务的 declarations.created 覆盖，或属于本图声明且工作树里已存在的文件；测试方法必须在文件里按 AST 真实存在
E_CREATED_COVERAGE /tasks/2/steps/3/run/cmd: 被引用的测试方法 test_invalid_rejected 无法证明：tests/test_contract_external_evidence.py 不存在
  fix: 被引用的 src/ tests/ 路径必须由不晚于该任务的 declarations.created 覆盖，或属于本图声明且工作树里已存在的文件；测试方法必须在文件里按 AST 真实存在
E_CREATED_COVERAGE /tasks/3/steps/0/run/cmd: 被引用的测试方法 fold 无法证明：tests/red/t04/flow_model.py 不存在
  fix: 被引用的 src/ tests/ 路径必须由不晚于该任务的 declarations.created 覆盖，或属于本图声明且工作树里已存在的文件；测试方法必须在文件里按 AST 真实存在
E_CREATED_COVERAGE /tasks/3/steps/1/run/cmd: 被引用的测试方法 fold 无法证明：tests/red/t04/flow_model.py 不存在
  fix: 被引用的 src/ tests/ 路径必须由不晚于该任务的 declarations.created 覆盖，或属于本图声明且工作树里已存在的文件；测试方法必须在文件里按 AST 真实存在
E_CREATED_COVERAGE /tasks/3/steps/2/run/cmd: 被引用的测试方法 test_valid 无法证明：tests/test_contract_event_truth.py 不存在
  fix: 被引用的 src/ tests/ 路径必须由不晚于该任务的 declarations.created 覆盖，或属于本图声明且工作树里已存在的文件；测试方法必须在文件里按 AST 真实存在
E_CREATED_COVERAGE /tasks/3/steps/3/run/cmd: 被引用的测试方法 test_invalid_rejected 无法证明：tests/test_contract_event_truth.py 不存在
  fix: 被引用的 src/ tests/ 路径必须由不晚于该任务的 declarations.created 覆盖，或属于本图声明且工作树里已存在的文件；测试方法必须在文件里按 AST 真实存在
E_CREATED_COVERAGE /tasks/4/steps/0/run/cmd: 被引用的测试方法 rotate 无法证明：tests/red/t05/ledger_store.py 不存在
  fix: 被引用的 src/ tests/ 路径必须由不晚于该任务的 declarations.created 覆盖，或属于本图声明且工作树里已存在的文件；测试方法必须在文件里按 AST 真实存在
E_CREATED_COVERAGE /tasks/4/steps/1/run/cmd: 被引用的测试方法 rotate 无法证明：tests/red/t05/ledger_store.py 不存在
  fix: 被引用的 src/ tests/ 路径必须由不晚于该任务的 declarations.created 覆盖，或属于本图声明且工作树里已存在的文件；测试方法必须在文件里按 AST 真实存在
E_CREATED_COVERAGE /tasks/4/steps/2/run/cmd: 被引用的测试方法 rotate 无法证明：tests/red/t05/ledger_store.py 不存在
  fix: 被引用的 src/ tests/ 路径必须由不晚于该任务的 declarations.created 覆盖，或属于本图声明且工作树里已存在的文件；测试方法必须在文件里按 AST 真实存在
E_CREATED_COVERAGE /tasks/4/steps/3/run/cmd: 被引用的测试方法 rotate 无法证明：tests/red/t05/ledger_store.py 不存在
  fix: 被引用的 src/ tests/ 路径必须由不晚于该任务的 declarations.created 覆盖，或属于本图声明且工作树里已存在的文件；测试方法必须在文件里按 AST 真实存在
E_CREATED_COVERAGE /tasks/4/steps/4/run/cmd: 被引用的测试方法 rotate 无法证明：tests/red/t05/ledger_store.py 不存在
  fix: 被引用的 src/ tests/ 路径必须由不晚于该任务的 declarations.created 覆盖，或属于本图声明且工作树里已存在的文件；测试方法必须在文件里按 AST 真实存在
E_CREATED_COVERAGE /tasks/4/steps/5/run/cmd: 被引用的测试方法 rotate 无法证明：tests/red/t05/ledger_store.py 不存在
  fix: 被引用的 src/ tests/ 路径必须由不晚于该任务的 declarations.created 覆盖，或属于本图声明且工作树里已存在的文件；测试方法必须在文件里按 AST 真实存在
E_CREATED_COVERAGE /tasks/4/steps/6/run/cmd: 被引用的测试方法 test_valid 无法证明：tests/test_contract_ledger_rotation.py 不存在
  fix: 被引用的 src/ tests/ 路径必须由不晚于该任务的 declarations.created 覆盖，或属于本图声明且工作树里已存在的文件；测试方法必须在文件里按 AST 真实存在
E_CREATED_COVERAGE /tasks/4/steps/7/run/cmd: 被引用的测试方法 test_invalid_rejected 无法证明：tests/test_contract_ledger_rotation.py 不存在
  fix: 被引用的 src/ tests/ 路径必须由不晚于该任务的 declarations.created 覆盖，或属于本图声明且工作树里已存在的文件；测试方法必须在文件里按 AST 真实存在
E_CREATED_COVERAGE /tasks/4/steps/8/run/cmd: 被引用的测试方法 test_valid 无法证明：tests/test_contract_rotation_after_crossing.py 不存在
  fix: 被引用的 src/ tests/ 路径必须由不晚于该任务的 declarations.created 覆盖，或属于本图声明且工作树里已存在的文件；测试方法必须在文件里按 AST 真实存在
E_CREATED_COVERAGE /tasks/4/steps/9/run/cmd: 被引用的测试方法 test_invalid_rejected 无法证明：tests/test_contract_rotation_after_crossing.py 不存在
  fix: 被引用的 src/ tests/ 路径必须由不晚于该任务的 declarations.created 覆盖，或属于本图声明且工作树里已存在的文件；测试方法必须在文件里按 AST 真实存在
E_CREATED_COVERAGE /tasks/4/steps/10/run/cmd: 被引用的测试方法 test_valid 无法证明：tests/test_contract_os_write_lock.py 不存在
  fix: 被引用的 src/ tests/ 路径必须由不晚于该任务的 declarations.created 覆盖，或属于本图声明且工作树里已存在的文件；测试方法必须在文件里按 AST 真实存在
E_CREATED_COVERAGE /tasks/4/steps/11/run/cmd: 被引用的测试方法 test_invalid_rejected 无法证明：tests/test_contract_os_write_lock.py 不存在
  fix: 被引用的 src/ tests/ 路径必须由不晚于该任务的 declarations.created 覆盖，或属于本图声明且工作树里已存在的文件；测试方法必须在文件里按 AST 真实存在
E_CREATED_COVERAGE /tasks/5/steps/0/run/cmd: 被引用的测试方法 recover 无法证明：tests/red/t06/_ledger_recover.py 不存在
  fix: 被引用的 src/ tests/ 路径必须由不晚于该任务的 declarations.created 覆盖，或属于本图声明且工作树里已存在的文件；测试方法必须在文件里按 AST 真实存在
E_CREATED_COVERAGE /tasks/5/steps/1/run/cmd: 被引用的测试方法 recover 无法证明：tests/red/t06/_ledger_recover.py 不存在
  fix: 被引用的 src/ tests/ 路径必须由不晚于该任务的 declarations.created 覆盖，或属于本图声明且工作树里已存在的文件；测试方法必须在文件里按 AST 真实存在
E_CREATED_COVERAGE /tasks/5/steps/2/run/cmd: 被引用的测试方法 recover 无法证明：tests/red/t06/_ledger_recover.py 不存在
  fix: 被引用的 src/ tests/ 路径必须由不晚于该任务的 declarations.created 覆盖，或属于本图声明且工作树里已存在的文件；测试方法必须在文件里按 AST 真实存在
E_CREATED_COVERAGE /tasks/5/steps/3/run/cmd: 被引用的测试方法 recover 无法证明：tests/red/t06/_ledger_recover.py 不存在
  fix: 被引用的 src/ tests/ 路径必须由不晚于该任务的 declarations.created 覆盖，或属于本图声明且工作树里已存在的文件；测试方法必须在文件里按 AST 真实存在
E_CREATED_COVERAGE /tasks/5/steps/4/run/cmd: 被引用的测试方法 test_valid 无法证明：tests/test_contract_cache_recovery.py 不存在
  fix: 被引用的 src/ tests/ 路径必须由不晚于该任务的 declarations.created 覆盖，或属于本图声明且工作树里已存在的文件；测试方法必须在文件里按 AST 真实存在
E_CREATED_COVERAGE /tasks/5/steps/5/run/cmd: 被引用的测试方法 test_invalid_rejected 无法证明：tests/test_contract_cache_recovery.py 不存在
  fix: 被引用的 src/ tests/ 路径必须由不晚于该任务的 declarations.created 覆盖，或属于本图声明且工作树里已存在的文件；测试方法必须在文件里按 AST 真实存在
E_CREATED_COVERAGE /tasks/5/steps/6/run/cmd: 被引用的测试方法 test_valid 无法证明：tests/test_contract_recovery_idempotency.py 不存在
  fix: 被引用的 src/ tests/ 路径必须由不晚于该任务的 declarations.created 覆盖，或属于本图声明且工作树里已存在的文件；测试方法必须在文件里按 AST 真实存在
E_CREATED_COVERAGE /tasks/5/steps/7/run/cmd: 被引用的测试方法 test_invalid_rejected 无法证明：tests/test_contract_recovery_idempotency.py 不存在
  fix: 被引用的 src/ tests/ 路径必须由不晚于该任务的 declarations.created 覆盖，或属于本图声明且工作树里已存在的文件；测试方法必须在文件里按 AST 真实存在
E_CREATED_COVERAGE /tasks/6/steps/0/run/cmd: 被引用的测试方法 events 无法证明：tests/red/t07/ledger_store.py 不存在
  fix: 被引用的 src/ tests/ 路径必须由不晚于该任务的 declarations.created 覆盖，或属于本图声明且工作树里已存在的文件；测试方法必须在文件里按 AST 真实存在
E_CREATED_COVERAGE /tasks/6/steps/1/run/cmd: 被引用的测试方法 events 无法证明：tests/red/t07/ledger_store.py 不存在
  fix: 被引用的 src/ tests/ 路径必须由不晚于该任务的 declarations.created 覆盖，或属于本图声明且工作树里已存在的文件；测试方法必须在文件里按 AST 真实存在
E_CREATED_COVERAGE /tasks/6/steps/2/run/cmd: 被引用的测试方法 test_valid 无法证明：tests/test_contract_ledger_read_surface.py 不存在
  fix: 被引用的 src/ tests/ 路径必须由不晚于该任务的 declarations.created 覆盖，或属于本图声明且工作树里已存在的文件；测试方法必须在文件里按 AST 真实存在
E_CREATED_COVERAGE /tasks/6/steps/3/run/cmd: 被引用的测试方法 test_invalid_rejected 无法证明：tests/test_contract_ledger_read_surface.py 不存在
  fix: 被引用的 src/ tests/ 路径必须由不晚于该任务的 declarations.created 覆盖，或属于本图声明且工作树里已存在的文件；测试方法必须在文件里按 AST 真实存在
E_CREATED_COVERAGE /tasks/7/steps/0/run/cmd: 被引用的测试方法 main 无法证明：tests/red/t08/ledger.py 不存在
  fix: 被引用的 src/ tests/ 路径必须由不晚于该任务的 declarations.created 覆盖，或属于本图声明且工作树里已存在的文件；测试方法必须在文件里按 AST 真实存在
E_CREATED_COVERAGE /tasks/7/steps/1/run/cmd: 被引用的测试方法 main 无法证明：tests/red/t08/ledger.py 不存在
  fix: 被引用的 src/ tests/ 路径必须由不晚于该任务的 declarations.created 覆盖，或属于本图声明且工作树里已存在的文件；测试方法必须在文件里按 AST 真实存在
E_CREATED_COVERAGE /tasks/7/steps/2/run/cmd: 被引用的测试方法 test_valid 无法证明：tests/test_contract_readonly_queries.py 不存在
  fix: 被引用的 src/ tests/ 路径必须由不晚于该任务的 declarations.created 覆盖，或属于本图声明且工作树里已存在的文件；测试方法必须在文件里按 AST 真实存在
E_CREATED_COVERAGE /tasks/7/steps/3/run/cmd: 被引用的测试方法 test_invalid_rejected 无法证明：tests/test_contract_readonly_queries.py 不存在
  fix: 被引用的 src/ tests/ 路径必须由不晚于该任务的 declarations.created 覆盖，或属于本图声明且工作树里已存在的文件；测试方法必须在文件里按 AST 真实存在
E_CREATED_COVERAGE /tasks/7/steps/4/run/cmd: 被引用的测试方法 test_valid 无法证明：tests/test_contract_event_truth.py 不存在
  fix: 被引用的 src/ tests/ 路径必须由不晚于该任务的 declarations.created 覆盖，或属于本图声明且工作树里已存在的文件；测试方法必须在文件里按 AST 真实存在
E_CREATED_COVERAGE /tasks/7/steps/5/run/cmd: 被引用的测试方法 test_invalid_rejected 无法证明：tests/test_contract_event_truth.py 不存在
  fix: 被引用的 src/ tests/ 路径必须由不晚于该任务的 declarations.created 覆盖，或属于本图声明且工作树里已存在的文件；测试方法必须在文件里按 AST 真实存在
E_CREATED_COVERAGE /tasks/7/steps/6/run/cmd: 被引用的测试方法 test_valid 无法证明：tests/test_contract_event_envelope.py 不存在
  fix: 被引用的 src/ tests/ 路径必须由不晚于该任务的 declarations.created 覆盖，或属于本图声明且工作树里已存在的文件；测试方法必须在文件里按 AST 真实存在
E_CREATED_COVERAGE /tasks/7/steps/7/run/cmd: 被引用的测试方法 test_invalid_rejected 无法证明：tests/test_contract_event_envelope.py 不存在
  fix: 被引用的 src/ tests/ 路径必须由不晚于该任务的 declarations.created 覆盖，或属于本图声明且工作树里已存在的文件；测试方法必须在文件里按 AST 真实存在
E_CREATED_COVERAGE /tasks/7/steps/8/run/cmd: 被引用的测试方法 test_valid 无法证明：tests/test_contract_event_authority.py 不存在
  fix: 被引用的 src/ tests/ 路径必须由不晚于该任务的 declarations.created 覆盖，或属于本图声明且工作树里已存在的文件；测试方法必须在文件里按 AST 真实存在
E_CREATED_COVERAGE /tasks/7/steps/9/run/cmd: 被引用的测试方法 test_invalid_rejected 无法证明：tests/test_contract_event_authority.py 不存在
  fix: 被引用的 src/ tests/ 路径必须由不晚于该任务的 declarations.created 覆盖，或属于本图声明且工作树里已存在的文件；测试方法必须在文件里按 AST 真实存在
E_CREATED_COVERAGE /tasks/7/steps/10/run/cmd: 被引用的测试方法 test_valid 无法证明：tests/test_contract_external_evidence.py 不存在
  fix: 被引用的 src/ tests/ 路径必须由不晚于该任务的 declarations.created 覆盖，或属于本图声明且工作树里已存在的文件；测试方法必须在文件里按 AST 真实存在
E_CREATED_COVERAGE /tasks/7/steps/11/run/cmd: 被引用的测试方法 test_invalid_rejected 无法证明：tests/test_contract_external_evidence.py 不存在
  fix: 被引用的 src/ tests/ 路径必须由不晚于该任务的 declarations.created 覆盖，或属于本图声明且工作树里已存在的文件；测试方法必须在文件里按 AST 真实存在
E_CREATED_COVERAGE /tasks/7/steps/12/run/cmd: 被引用的测试方法 test_valid 无法证明：tests/test_contract_ledger_rotation.py 不存在
  fix: 被引用的 src/ tests/ 路径必须由不晚于该任务的 declarations.created 覆盖，或属于本图声明且工作树里已存在的文件；测试方法必须在文件里按 AST 真实存在
E_CREATED_COVERAGE /tasks/7/steps/13/run/cmd: 被引用的测试方法 test_invalid_rejected 无法证明：tests/test_contract_ledger_rotation.py 不存在
  fix: 被引用的 src/ tests/ 路径必须由不晚于该任务的 declarations.created 覆盖，或属于本图声明且工作树里已存在的文件；测试方法必须在文件里按 AST 真实存在
E_CREATED_COVERAGE /tasks/7/steps/14/run/cmd: 被引用的测试方法 test_valid 无法证明：tests/test_contract_cache_recovery.py 不存在
  fix: 被引用的 src/ tests/ 路径必须由不晚于该任务的 declarations.created 覆盖，或属于本图声明且工作树里已存在的文件；测试方法必须在文件里按 AST 真实存在
E_CREATED_COVERAGE /tasks/7/steps/15/run/cmd: 被引用的测试方法 test_invalid_rejected 无法证明：tests/test_contract_cache_recovery.py 不存在
  fix: 被引用的 src/ tests/ 路径必须由不晚于该任务的 declarations.created 覆盖，或属于本图声明且工作树里已存在的文件；测试方法必须在文件里按 AST 真实存在
E_CREATED_COVERAGE /tasks/7/steps/16/run/cmd: 被引用的测试方法 test_valid 无法证明：tests/test_contract_ledger_read_surface.py 不存在
  fix: 被引用的 src/ tests/ 路径必须由不晚于该任务的 declarations.created 覆盖，或属于本图声明且工作树里已存在的文件；测试方法必须在文件里按 AST 真实存在
E_CREATED_COVERAGE /tasks/7/steps/17/run/cmd: 被引用的测试方法 test_invalid_rejected 无法证明：tests/test_contract_ledger_read_surface.py 不存在
  fix: 被引用的 src/ tests/ 路径必须由不晚于该任务的 declarations.created 覆盖，或属于本图声明且工作树里已存在的文件；测试方法必须在文件里按 AST 真实存在
E_CREATED_COVERAGE /tasks/7/steps/18/run/cmd: 被引用的测试方法 test_valid 无法证明：tests/test_contract_portable_hashes.py 不存在
  fix: 被引用的 src/ tests/ 路径必须由不晚于该任务的 declarations.created 覆盖，或属于本图声明且工作树里已存在的文件；测试方法必须在文件里按 AST 真实存在
E_CREATED_COVERAGE /tasks/7/steps/19/run/cmd: 被引用的测试方法 test_invalid_rejected 无法证明：tests/test_contract_portable_hashes.py 不存在
  fix: 被引用的 src/ tests/ 路径必须由不晚于该任务的 declarations.created 覆盖，或属于本图声明且工作树里已存在的文件；测试方法必须在文件里按 AST 真实存在
E_CREATED_COVERAGE /tasks/7/steps/20/run/cmd: 被引用的测试方法 test_valid 无法证明：tests/test_contract_os_write_lock.py 不存在
  fix: 被引用的 src/ tests/ 路径必须由不晚于该任务的 declarations.created 覆盖，或属于本图声明且工作树里已存在的文件；测试方法必须在文件里按 AST 真实存在
E_CREATED_COVERAGE /tasks/7/steps/21/run/cmd: 被引用的测试方法 test_invalid_rejected 无法证明：tests/test_contract_os_write_lock.py 不存在
  fix: 被引用的 src/ tests/ 路径必须由不晚于该任务的 declarations.created 覆盖，或属于本图声明且工作树里已存在的文件；测试方法必须在文件里按 AST 真实存在
E_CREATED_COVERAGE /tasks/7/steps/22/run/cmd: 被引用的测试方法 test_valid 无法证明：tests/test_contract_signature_time_exception.py 不存在
  fix: 被引用的 src/ tests/ 路径必须由不晚于该任务的 declarations.created 覆盖，或属于本图声明且工作树里已存在的文件；测试方法必须在文件里按 AST 真实存在
E_CREATED_COVERAGE /tasks/7/steps/23/run/cmd: 被引用的测试方法 test_invalid_rejected 无法证明：tests/test_contract_signature_time_exception.py 不存在
  fix: 被引用的 src/ tests/ 路径必须由不晚于该任务的 declarations.created 覆盖，或属于本图声明且工作树里已存在的文件；测试方法必须在文件里按 AST 真实存在
E_CREATED_COVERAGE /tasks/7/steps/24/run/cmd: 被引用的测试方法 test_valid 无法证明：tests/test_contract_rotation_after_crossing.py 不存在
  fix: 被引用的 src/ tests/ 路径必须由不晚于该任务的 declarations.created 覆盖，或属于本图声明且工作树里已存在的文件；测试方法必须在文件里按 AST 真实存在
E_CREATED_COVERAGE /tasks/7/steps/25/run/cmd: 被引用的测试方法 test_invalid_rejected 无法证明：tests/test_contract_rotation_after_crossing.py 不存在
  fix: 被引用的 src/ tests/ 路径必须由不晚于该任务的 declarations.created 覆盖，或属于本图声明且工作树里已存在的文件；测试方法必须在文件里按 AST 真实存在
E_CREATED_COVERAGE /tasks/7/steps/26/run/cmd: 被引用的测试方法 test_valid 无法证明：tests/test_contract_recovery_idempotency.py 不存在
  fix: 被引用的 src/ tests/ 路径必须由不晚于该任务的 declarations.created 覆盖，或属于本图声明且工作树里已存在的文件；测试方法必须在文件里按 AST 真实存在
E_CREATED_COVERAGE /tasks/7/steps/27/run/cmd: 被引用的测试方法 test_invalid_rejected 无法证明：tests/test_contract_recovery_idempotency.py 不存在
  fix: 被引用的 src/ tests/ 路径必须由不晚于该任务的 declarations.created 覆盖，或属于本图声明且工作树里已存在的文件；测试方法必须在文件里按 AST 真实存在
E_CREATED_COVERAGE /tasks/7/steps/28/run/cmd: 被引用的测试方法 test_prepare_fixtures 无法证明：tests/test_m1_wiring.py 不存在
  fix: 被引用的 src/ tests/ 路径必须由不晚于该任务的 declarations.created 覆盖，或属于本图声明且工作树里已存在的文件；测试方法必须在文件里按 AST 真实存在
E_CREATED_COVERAGE /tasks/7/steps/39/run/cmd: 被引用的测试方法 test_all_edges_valid 无法证明：tests/test_m1_wiring.py 不存在
  fix: 被引用的 src/ tests/ 路径必须由不晚于该任务的 declarations.created 覆盖，或属于本图声明且工作树里已存在的文件；测试方法必须在文件里按 AST 真实存在
E_CREATED_COVERAGE /tasks/7/steps/40/run/cmd: 被引用的测试方法 test_each_edge_rejects_bypass 无法证明：tests/test_m1_wiring.py 不存在
  fix: 被引用的 src/ tests/ 路径必须由不晚于该任务的 declarations.created 覆盖，或属于本图声明且工作树里已存在的文件；测试方法必须在文件里按 AST 真实存在
E_TECH_SUBSET /tasks/0/steps/0/do: confirmation 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/0/steps/0/do: confirmed_at 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/0/steps/1/do: confirmation 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/0/steps/1/do: confirmed_at 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/0/steps/2/do: confirmation 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/0/steps/2/do: confirmed_at 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/0/steps/3/do: confirmation 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/0/steps/3/do: confirmed_at 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/0/steps/4/do: confirmation 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/0/steps/4/do: confirmed_at 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/0/steps/5/do: confirmation 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/0/steps/5/do: confirmed_at 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/0/steps/6/do: confirmation 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/0/steps/6/do: confirmed_at 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/0/steps/6/expect: confirmed_at 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/0/steps/6/expect: payload 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/0/steps/7/do: confirmation 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/0/steps/7/do: confirmed_at 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/0/steps/7/expect: confirmed_at 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/0/steps/7/expect: payload 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/0/deliverables/1/shape: payload 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/1/steps/0/do: seq 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/1/steps/1/do: seq 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/1/steps/2/do: seq 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/1/steps/3/do: seq 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/1/steps/4/do: seq 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/1/steps/5/do: seq 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/1/steps/6/do: seq 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/1/steps/7/do: seq 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/2/steps/0/do: diff：同一能力出现两种实现（已选方案与未选方案并存）
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/2/steps/0/do: payload 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/2/steps/0/do: sha256 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/2/steps/0/do: show 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/2/steps/1/do: diff：同一能力出现两种实现（已选方案与未选方案并存）
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/2/steps/1/do: payload 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/2/steps/1/do: sha256 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/2/steps/1/do: show 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/2/steps/2/do: diff：同一能力出现两种实现（已选方案与未选方案并存）
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/2/steps/2/do: payload 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/2/steps/2/do: sha256 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/2/steps/2/do: show 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/2/steps/3/do: diff：同一能力出现两种实现（已选方案与未选方案并存）
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/2/steps/3/do: payload 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/2/steps/3/do: sha256 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/2/steps/3/do: show 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/3/steps/0/do: current 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/3/steps/1/do: current 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/3/steps/2/do: current 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/3/steps/2/expect: current 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/3/steps/3/do: current 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/3/steps/3/expect: current 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/4/steps/0/do: current 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/4/steps/0/do: index 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/4/steps/1/do: current 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/4/steps/1/do: index 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/4/steps/2/do: current 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/4/steps/2/do: index 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/4/steps/3/do: current 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/4/steps/3/do: index 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/4/steps/4/do: current 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/4/steps/4/do: index 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/4/steps/5/do: current 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/4/steps/5/do: index 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/4/steps/6/do: current 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/4/steps/6/do: index 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/4/steps/7/do: current 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/4/steps/7/do: index 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/4/steps/8/do: current 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/4/steps/8/do: index 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/4/steps/9/do: current 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/4/steps/9/do: index 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/4/steps/10/do: current 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/4/steps/10/do: index 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/4/steps/10/expect: pid：同一能力出现两种实现（已选方案与未选方案并存）
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/4/steps/11/do: current 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/4/steps/11/do: index 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/4/steps/11/expect: pid：同一能力出现两种实现（已选方案与未选方案并存）
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/5/steps/0/do: last_hash 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/5/steps/0/do: snapshot 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/5/steps/0/do: system.recovered 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/5/steps/1/do: last_hash 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/5/steps/1/do: snapshot 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/5/steps/1/do: system.recovered 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/5/steps/2/do: last_hash 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/5/steps/2/do: snapshot 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/5/steps/2/do: system.recovered 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/5/steps/3/do: last_hash 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/5/steps/3/do: snapshot 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/5/steps/3/do: system.recovered 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/5/steps/4/do: last_hash 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/5/steps/4/do: snapshot 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/5/steps/4/do: system.recovered 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/5/steps/5/do: last_hash 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/5/steps/5/do: snapshot 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/5/steps/5/do: system.recovered 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/5/steps/6/do: last_hash 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/5/steps/6/do: snapshot 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/5/steps/6/do: system.recovered 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/5/steps/6/expect: last_hash 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/5/steps/6/expect: system.recovered 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/5/steps/7/do: last_hash 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/5/steps/7/do: snapshot 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/5/steps/7/do: system.recovered 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/5/steps/7/expect: last_hash 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/5/steps/7/expect: system.recovered 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/6/steps/0/do: join 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/6/steps/0/do: memory：同一能力出现两种实现（已选方案与未选方案并存）
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/6/steps/0/do: table 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/6/steps/1/do: join 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/6/steps/1/do: memory：同一能力出现两种实现（已选方案与未选方案并存）
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/6/steps/1/do: table 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/6/steps/2/do: join 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/6/steps/2/do: memory：同一能力出现两种实现（已选方案与未选方案并存）
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/6/steps/2/do: table 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/6/steps/2/expect: seq 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/6/steps/3/do: join 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/6/steps/3/do: memory：同一能力出现两种实现（已选方案与未选方案并存）
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/6/steps/3/do: table 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/6/steps/3/expect: seq 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/7/steps/0/do: closed 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/7/steps/0/do: e2e 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/7/steps/1/do: closed 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/7/steps/1/do: e2e 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/7/steps/2/do: closed 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/7/steps/2/do: e2e 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/7/steps/3/do: closed 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/7/steps/3/do: e2e 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/7/steps/29/run/cmd: valid 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/7/steps/30/run/cmd: rotation 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/7/steps/31/run/cmd: recovery 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/7/steps/32/run/cmd: valid 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/7/steps/33/run/cmd: valid 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/7/steps/34/run/cmd: corrupt 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/7/steps/35/run/cmd: missing 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/7/steps/36/run/cmd: corrupt 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/7/steps/37/run/cmd: corrupt 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/7/steps/38/run/cmd: status 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/7/steps/38/run/cmd: valid 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/7/deliverables/4/shape: corrupt 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/7/deliverables/4/shape: missing 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/7/deliverables/4/shape: recovery 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/7/deliverables/4/shape: rotation 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/7/deliverables/4/shape: valid 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_PLACEHOLDER_SHAPE /schema: schema 必须是 codist/placeholder@1
  fix: 按 placeholder@1 重写占位：artifact{kind,id,rev,hash}、reason、target_milestone、固定模板 prompt、created_by、at
E_RESOLUTION_ORDER /architecture/entrypoints/0: 入口 EP-01 的 resolution_by 顺序与链上首次触达顺序不一致：声明 T05 → T04 → T06 → T02 → T03 → T01，期望 T05 → T06 → T04 → T02 → T01 → T03
  fix: resolution_by 的顺序必须与入口可达链的首次触达顺序逐项相等：按期望顺序重写数组，漏的补上、多的删掉、换序的改回来
E_RESOLUTION_ORDER /architecture/entrypoints/1: 入口 EP-02 的 resolution_by 顺序与链上首次触达顺序不一致：声明 T05 → T04 → T06 → T02 → T03 → T01，期望 T05 → T06 → T04 → T02 → T01 → T03
  fix: resolution_by 的顺序必须与入口可达链的首次触达顺序逐项相等：按期望顺序重写数组，漏的补上、多的删掉、换序的改回来
E_RESOLUTION_ORDER /architecture/entrypoints/2: 入口 EP-03 的 resolution_by 顺序与链上首次触达顺序不一致：声明 T05 → T04 → T06 → T02 → T03 → T01，期望 T05 → T06 → T04 → T02 → T01 → T03
  fix: resolution_by 的顺序必须与入口可达链的首次触达顺序逐项相等：按期望顺序重写数组，漏的补上、多的删掉、换序的改回来
E_RESOLUTION_ORDER /architecture/entrypoints/3: 入口 EP-04 的 resolution_by 顺序与链上首次触达顺序不一致：声明 T05 → T04 → T06 → T02 → T03 → T01，期望 T05 → T06 → T04 → T02 → T01 → T03
  fix: resolution_by 的顺序必须与入口可达链的首次触达顺序逐项相等：按期望顺序重写数组，漏的补上、多的删掉、换序的改回来
E_RESOLUTION_ORDER /architecture/entrypoints/4: 入口 EP-05 的 resolution_by 顺序与链上首次触达顺序不一致：声明 T05 → T04 → T06 → T02 → T03 → T01，期望 T05 → T06 → T04 → T02 → T01 → T03
  fix: resolution_by 的顺序必须与入口可达链的首次触达顺序逐项相等：按期望顺序重写数组，漏的补上、多的删掉、换序的改回来
E_ARTIFACT_UNUSED /tasks/0/deliverables/0/produces/0: 交付物 D-01 生产的产物 module:canonical 没有任何消费者（显式 consumes / 步骤派生 / 入口 consumes）
  fix: 让某个显式 consumes / 步骤派生 / 入口 consumes 真正消费该产物；确实没有消费者时写 not_consumed{owner,reason} 显式豁免
E_ARTIFACT_UNUSED /tasks/0/deliverables/1/produces/0: 交付物 D-02 生产的产物 module:ledger_shapes 没有任何消费者（显式 consumes / 步骤派生 / 入口 consumes）
  fix: 让某个显式 consumes / 步骤派生 / 入口 consumes 真正消费该产物；确实没有消费者时写 not_consumed{owner,reason} 显式豁免
E_ARTIFACT_UNUSED /tasks/0/deliverables/3/produces/0: 交付物 D-04 生产的产物 test:tests/__init__.py 没有任何消费者（显式 consumes / 步骤派生 / 入口 consumes）
  fix: 让某个显式 consumes / 步骤派生 / 入口 consumes 真正消费该产物；确实没有消费者时写 not_consumed{owner,reason} 显式豁免
E_ARTIFACT_UNUSED /tasks/0/deliverables/4/produces/0: 交付物 D-05 生产的产物 test:tests/red/__init__.py 没有任何消费者（显式 consumes / 步骤派生 / 入口 consumes）
  fix: 让某个显式 consumes / 步骤派生 / 入口 consumes 真正消费该产物；确实没有消费者时写 not_consumed{owner,reason} 显式豁免
E_ARTIFACT_UNUSED /tasks/0/deliverables/5/produces/0: 交付物 D-06 生产的产物 test:tests/red/t01/__init__.py 没有任何消费者（显式 consumes / 步骤派生 / 入口 consumes）
  fix: 让某个显式 consumes / 步骤派生 / 入口 consumes 真正消费该产物；确实没有消费者时写 not_consumed{owner,reason} 显式豁免
E_ARTIFACT_UNUSED /tasks/0/deliverables/6/produces/0: 交付物 D-07 生产的产物 test:tests/red/t01/canonical.py 没有任何消费者（显式 consumes / 步骤派生 / 入口 consumes）
  fix: 让某个显式 consumes / 步骤派生 / 入口 consumes 真正消费该产物；确实没有消费者时写 not_consumed{owner,reason} 显式豁免
E_ARTIFACT_UNUSED /tasks/0/deliverables/7/produces/0: 交付物 D-08 生产的产物 test:tests/test_contract_portable_hashes.py 没有任何消费者（显式 consumes / 步骤派生 / 入口 consumes）
  fix: 让某个显式 consumes / 步骤派生 / 入口 consumes 真正消费该产物；确实没有消费者时写 not_consumed{owner,reason} 显式豁免
E_ARTIFACT_UNUSED /tasks/0/deliverables/8/produces/0: 交付物 D-09 生产的产物 test:tests/test_contract_signature_time_exception.py 没有任何消费者（显式 consumes / 步骤派生 / 入口 consumes）
  fix: 让某个显式 consumes / 步骤派生 / 入口 consumes 真正消费该产物；确实没有消费者时写 not_consumed{owner,reason} 显式豁免
E_ARTIFACT_UNUSED /tasks/1/deliverables/0/produces/0: 交付物 D-01 生产的产物 module:ledger_core 没有任何消费者（显式 consumes / 步骤派生 / 入口 consumes）
  fix: 让某个显式 consumes / 步骤派生 / 入口 consumes 真正消费该产物；确实没有消费者时写 not_consumed{owner,reason} 显式豁免
E_ARTIFACT_UNUSED /tasks/1/deliverables/1/produces/0: 交付物 D-02 生产的产物 module:ledger_codes 没有任何消费者（显式 consumes / 步骤派生 / 入口 consumes）
  fix: 让某个显式 consumes / 步骤派生 / 入口 consumes 真正消费该产物；确实没有消费者时写 not_consumed{owner,reason} 显式豁免
E_ARTIFACT_UNUSED /tasks/1/deliverables/2/produces/0: 交付物 D-03 生产的产物 test:tests/red/t02/__init__.py 没有任何消费者（显式 consumes / 步骤派生 / 入口 consumes）
  fix: 让某个显式 consumes / 步骤派生 / 入口 consumes 真正消费该产物；确实没有消费者时写 not_consumed{owner,reason} 显式豁免
E_ARTIFACT_UNUSED /tasks/1/deliverables/3/produces/0: 交付物 D-04 生产的产物 test:tests/red/t02/ledger_core.py 没有任何消费者（显式 consumes / 步骤派生 / 入口 consumes）
  fix: 让某个显式 consumes / 步骤派生 / 入口 consumes 真正消费该产物；确实没有消费者时写 not_consumed{owner,reason} 显式豁免
E_ARTIFACT_UNUSED /tasks/1/deliverables/4/produces/0: 交付物 D-05 生产的产物 test:tests/test_contract_event_envelope.py 没有任何消费者（显式 consumes / 步骤派生 / 入口 consumes）
  fix: 让某个显式 consumes / 步骤派生 / 入口 consumes 真正消费该产物；确实没有消费者时写 not_consumed{owner,reason} 显式豁免
E_ARTIFACT_UNUSED /tasks/1/deliverables/5/produces/0: 交付物 D-06 生产的产物 test:tests/test_contract_event_authority.py 没有任何消费者（显式 consumes / 步骤派生 / 入口 consumes）
  fix: 让某个显式 consumes / 步骤派生 / 入口 consumes 真正消费该产物；确实没有消费者时写 not_consumed{owner,reason} 显式豁免
E_ARTIFACT_UNUSED /tasks/2/deliverables/0/produces/0: 交付物 D-01 生产的产物 module:artifact_io 没有任何消费者（显式 consumes / 步骤派生 / 入口 consumes）
  fix: 让某个显式 consumes / 步骤派生 / 入口 consumes 真正消费该产物；确实没有消费者时写 not_consumed{owner,reason} 显式豁免
E_ARTIFACT_UNUSED /tasks/2/deliverables/1/produces/0: 交付物 D-02 生产的产物 test:tests/red/t03/__init__.py 没有任何消费者（显式 consumes / 步骤派生 / 入口 consumes）
  fix: 让某个显式 consumes / 步骤派生 / 入口 consumes 真正消费该产物；确实没有消费者时写 not_consumed{owner,reason} 显式豁免
E_ARTIFACT_UNUSED /tasks/2/deliverables/2/produces/0: 交付物 D-03 生产的产物 test:tests/red/t03/artifact_io.py 没有任何消费者（显式 consumes / 步骤派生 / 入口 consumes）
  fix: 让某个显式 consumes / 步骤派生 / 入口 consumes 真正消费该产物；确实没有消费者时写 not_consumed{owner,reason} 显式豁免
E_ARTIFACT_UNUSED /tasks/2/deliverables/3/produces/0: 交付物 D-04 生产的产物 test:tests/test_contract_external_evidence.py 没有任何消费者（显式 consumes / 步骤派生 / 入口 consumes）
  fix: 让某个显式 consumes / 步骤派生 / 入口 consumes 真正消费该产物；确实没有消费者时写 not_consumed{owner,reason} 显式豁免
E_ARTIFACT_UNUSED /tasks/3/deliverables/0/produces/0: 交付物 D-01 生产的产物 module:flow_model 没有任何消费者（显式 consumes / 步骤派生 / 入口 consumes）
  fix: 让某个显式 consumes / 步骤派生 / 入口 consumes 真正消费该产物；确实没有消费者时写 not_consumed{owner,reason} 显式豁免
E_ARTIFACT_UNUSED /tasks/3/deliverables/1/produces/0: 交付物 D-02 生产的产物 test:tests/red/t04/__init__.py 没有任何消费者（显式 consumes / 步骤派生 / 入口 consumes）
  fix: 让某个显式 consumes / 步骤派生 / 入口 consumes 真正消费该产物；确实没有消费者时写 not_consumed{owner,reason} 显式豁免
E_ARTIFACT_UNUSED /tasks/3/deliverables/2/produces/0: 交付物 D-03 生产的产物 test:tests/red/t04/flow_model.py 没有任何消费者（显式 consumes / 步骤派生 / 入口 consumes）
  fix: 让某个显式 consumes / 步骤派生 / 入口 consumes 真正消费该产物；确实没有消费者时写 not_consumed{owner,reason} 显式豁免
E_ARTIFACT_UNUSED /tasks/3/deliverables/3/produces/0: 交付物 D-04 生产的产物 test:tests/test_contract_event_truth.py 没有任何消费者（显式 consumes / 步骤派生 / 入口 consumes）
  fix: 让某个显式 consumes / 步骤派生 / 入口 consumes 真正消费该产物；确实没有消费者时写 not_consumed{owner,reason} 显式豁免
E_ARTIFACT_UNUSED /tasks/4/deliverables/0/produces/0: 交付物 D-01 生产的产物 module:ledger_store 没有任何消费者（显式 consumes / 步骤派生 / 入口 consumes）
  fix: 让某个显式 consumes / 步骤派生 / 入口 consumes 真正消费该产物；确实没有消费者时写 not_consumed{owner,reason} 显式豁免
E_ARTIFACT_UNUSED /tasks/4/deliverables/1/produces/0: 交付物 D-02 生产的产物 test:tests/red/t05/__init__.py 没有任何消费者（显式 consumes / 步骤派生 / 入口 consumes）
  fix: 让某个显式 consumes / 步骤派生 / 入口 consumes 真正消费该产物；确实没有消费者时写 not_consumed{owner,reason} 显式豁免
E_ARTIFACT_UNUSED /tasks/4/deliverables/2/produces/0: 交付物 D-03 生产的产物 test:tests/red/t05/ledger_store.py 没有任何消费者（显式 consumes / 步骤派生 / 入口 consumes）
  fix: 让某个显式 consumes / 步骤派生 / 入口 consumes 真正消费该产物；确实没有消费者时写 not_consumed{owner,reason} 显式豁免
E_ARTIFACT_UNUSED /tasks/4/deliverables/3/produces/0: 交付物 D-04 生产的产物 test:tests/test_contract_ledger_rotation.py 没有任何消费者（显式 consumes / 步骤派生 / 入口 consumes）
  fix: 让某个显式 consumes / 步骤派生 / 入口 consumes 真正消费该产物；确实没有消费者时写 not_consumed{owner,reason} 显式豁免
E_ARTIFACT_UNUSED /tasks/4/deliverables/4/produces/0: 交付物 D-05 生产的产物 test:tests/test_contract_rotation_after_crossing.py 没有任何消费者（显式 consumes / 步骤派生 / 入口 consumes）
  fix: 让某个显式 consumes / 步骤派生 / 入口 consumes 真正消费该产物；确实没有消费者时写 not_consumed{owner,reason} 显式豁免
E_ARTIFACT_UNUSED /tasks/4/deliverables/5/produces/0: 交付物 D-06 生产的产物 test:tests/test_contract_os_write_lock.py 没有任何消费者（显式 consumes / 步骤派生 / 入口 consumes）
  fix: 让某个显式 consumes / 步骤派生 / 入口 consumes 真正消费该产物；确实没有消费者时写 not_consumed{owner,reason} 显式豁免
E_ARTIFACT_UNUSED /tasks/5/deliverables/0/produces/0: 交付物 D-01 生产的产物 module:_ledger_recover 没有任何消费者（显式 consumes / 步骤派生 / 入口 consumes）
  fix: 让某个显式 consumes / 步骤派生 / 入口 consumes 真正消费该产物；确实没有消费者时写 not_consumed{owner,reason} 显式豁免
E_ARTIFACT_UNUSED /tasks/5/deliverables/1/produces/0: 交付物 D-02 生产的产物 test:tests/red/t06/__init__.py 没有任何消费者（显式 consumes / 步骤派生 / 入口 consumes）
  fix: 让某个显式 consumes / 步骤派生 / 入口 consumes 真正消费该产物；确实没有消费者时写 not_consumed{owner,reason} 显式豁免
E_ARTIFACT_UNUSED /tasks/5/deliverables/2/produces/0: 交付物 D-03 生产的产物 test:tests/red/t06/_ledger_recover.py 没有任何消费者（显式 consumes / 步骤派生 / 入口 consumes）
  fix: 让某个显式 consumes / 步骤派生 / 入口 consumes 真正消费该产物；确实没有消费者时写 not_consumed{owner,reason} 显式豁免
E_ARTIFACT_UNUSED /tasks/5/deliverables/3/produces/0: 交付物 D-04 生产的产物 test:tests/test_contract_cache_recovery.py 没有任何消费者（显式 consumes / 步骤派生 / 入口 consumes）
  fix: 让某个显式 consumes / 步骤派生 / 入口 consumes 真正消费该产物；确实没有消费者时写 not_consumed{owner,reason} 显式豁免
E_ARTIFACT_UNUSED /tasks/5/deliverables/4/produces/0: 交付物 D-05 生产的产物 test:tests/test_contract_recovery_idempotency.py 没有任何消费者（显式 consumes / 步骤派生 / 入口 consumes）
  fix: 让某个显式 consumes / 步骤派生 / 入口 consumes 真正消费该产物；确实没有消费者时写 not_consumed{owner,reason} 显式豁免
E_ARTIFACT_UNUSED /tasks/6/deliverables/0/produces/0: 交付物 D-01 生产的产物 module:ledger 没有任何消费者（显式 consumes / 步骤派生 / 入口 consumes）
  fix: 让某个显式 consumes / 步骤派生 / 入口 consumes 真正消费该产物；确实没有消费者时写 not_consumed{owner,reason} 显式豁免
E_ARTIFACT_UNUSED /tasks/6/deliverables/1/produces/0: 交付物 D-02 生产的产物 test:tests/red/t07/__init__.py 没有任何消费者（显式 consumes / 步骤派生 / 入口 consumes）
  fix: 让某个显式 consumes / 步骤派生 / 入口 consumes 真正消费该产物；确实没有消费者时写 not_consumed{owner,reason} 显式豁免
E_ARTIFACT_UNUSED /tasks/6/deliverables/2/produces/0: 交付物 D-03 生产的产物 test:tests/red/t07/ledger_store.py 没有任何消费者（显式 consumes / 步骤派生 / 入口 consumes）
  fix: 让某个显式 consumes / 步骤派生 / 入口 consumes 真正消费该产物；确实没有消费者时写 not_consumed{owner,reason} 显式豁免
E_ARTIFACT_UNUSED /tasks/6/deliverables/3/produces/0: 交付物 D-04 生产的产物 test:tests/test_contract_ledger_read_surface.py 没有任何消费者（显式 consumes / 步骤派生 / 入口 consumes）
  fix: 让某个显式 consumes / 步骤派生 / 入口 consumes 真正消费该产物；确实没有消费者时写 not_consumed{owner,reason} 显式豁免
E_ARTIFACT_UNUSED /tasks/7/deliverables/0/produces/0: 交付物 D-01 生产的产物 test:tests/red/t08/__init__.py 没有任何消费者（显式 consumes / 步骤派生 / 入口 consumes）
  fix: 让某个显式 consumes / 步骤派生 / 入口 consumes 真正消费该产物；确实没有消费者时写 not_consumed{owner,reason} 显式豁免
E_ARTIFACT_UNUSED /tasks/7/deliverables/1/produces/0: 交付物 D-02 生产的产物 test:tests/red/t08/ledger.py 没有任何消费者（显式 consumes / 步骤派生 / 入口 consumes）
  fix: 让某个显式 consumes / 步骤派生 / 入口 consumes 真正消费该产物；确实没有消费者时写 not_consumed{owner,reason} 显式豁免
E_ARTIFACT_UNUSED /tasks/7/deliverables/2/produces/0: 交付物 D-03 生产的产物 test:tests/test_contract_readonly_queries.py 没有任何消费者（显式 consumes / 步骤派生 / 入口 consumes）
  fix: 让某个显式 consumes / 步骤派生 / 入口 consumes 真正消费该产物；确实没有消费者时写 not_consumed{owner,reason} 显式豁免
E_ARTIFACT_UNUSED /tasks/7/deliverables/3/produces/0: 交付物 D-04 生产的产物 test:tests/test_m1_wiring.py 没有任何消费者（显式 consumes / 步骤派生 / 入口 consumes）
  fix: 让某个显式 consumes / 步骤派生 / 入口 consumes 真正消费该产物；确实没有消费者时写 not_consumed{owner,reason} 显式豁免
W_ORDER_DECLARED_ONLY /tasks/1/depends_on/0: 任务 T02 依赖 T01 只写在 depends_on 里，没有对应的产物消费关系；声明顺序不能自证，补一条 consumes 或在评审里说明
  fix: 给 depends_on 的这条边补一条 consumes（消费被依赖任务的产物），或在评审里说明为什么只能按声明排序
W_ORDER_DECLARED_ONLY /tasks/2/depends_on/0: 任务 T03 依赖 T01 只写在 depends_on 里，没有对应的产物消费关系；声明顺序不能自证，补一条 consumes 或在评审里说明
  fix: 给 depends_on 的这条边补一条 consumes（消费被依赖任务的产物），或在评审里说明为什么只能按声明排序
W_ORDER_DECLARED_ONLY /tasks/2/depends_on/1: 任务 T03 依赖 T02 只写在 depends_on 里，没有对应的产物消费关系；声明顺序不能自证，补一条 consumes 或在评审里说明
  fix: 给 depends_on 的这条边补一条 consumes（消费被依赖任务的产物），或在评审里说明为什么只能按声明排序
W_ORDER_DECLARED_ONLY /tasks/3/depends_on/0: 任务 T04 依赖 T01 只写在 depends_on 里，没有对应的产物消费关系；声明顺序不能自证，补一条 consumes 或在评审里说明
  fix: 给 depends_on 的这条边补一条 consumes（消费被依赖任务的产物），或在评审里说明为什么只能按声明排序
W_ORDER_DECLARED_ONLY /tasks/3/depends_on/1: 任务 T04 依赖 T02 只写在 depends_on 里，没有对应的产物消费关系；声明顺序不能自证，补一条 consumes 或在评审里说明
  fix: 给 depends_on 的这条边补一条 consumes（消费被依赖任务的产物），或在评审里说明为什么只能按声明排序
W_ORDER_DECLARED_ONLY /tasks/4/depends_on/0: 任务 T05 依赖 T01 只写在 depends_on 里，没有对应的产物消费关系；声明顺序不能自证，补一条 consumes 或在评审里说明
  fix: 给 depends_on 的这条边补一条 consumes（消费被依赖任务的产物），或在评审里说明为什么只能按声明排序
W_ORDER_DECLARED_ONLY /tasks/4/depends_on/1: 任务 T05 依赖 T02 只写在 depends_on 里，没有对应的产物消费关系；声明顺序不能自证，补一条 consumes 或在评审里说明
  fix: 给 depends_on 的这条边补一条 consumes（消费被依赖任务的产物），或在评审里说明为什么只能按声明排序
W_ORDER_DECLARED_ONLY /tasks/4/depends_on/2: 任务 T05 依赖 T03 只写在 depends_on 里，没有对应的产物消费关系；声明顺序不能自证，补一条 consumes 或在评审里说明
  fix: 给 depends_on 的这条边补一条 consumes（消费被依赖任务的产物），或在评审里说明为什么只能按声明排序
W_ORDER_DECLARED_ONLY /tasks/4/depends_on/3: 任务 T05 依赖 T04 只写在 depends_on 里，没有对应的产物消费关系；声明顺序不能自证，补一条 consumes 或在评审里说明
  fix: 给 depends_on 的这条边补一条 consumes（消费被依赖任务的产物），或在评审里说明为什么只能按声明排序
W_ORDER_DECLARED_ONLY /tasks/5/depends_on/0: 任务 T06 依赖 T01 只写在 depends_on 里，没有对应的产物消费关系；声明顺序不能自证，补一条 consumes 或在评审里说明
  fix: 给 depends_on 的这条边补一条 consumes（消费被依赖任务的产物），或在评审里说明为什么只能按声明排序
W_ORDER_DECLARED_ONLY /tasks/5/depends_on/1: 任务 T06 依赖 T02 只写在 depends_on 里，没有对应的产物消费关系；声明顺序不能自证，补一条 consumes 或在评审里说明
  fix: 给 depends_on 的这条边补一条 consumes（消费被依赖任务的产物），或在评审里说明为什么只能按声明排序
W_ORDER_DECLARED_ONLY /tasks/5/depends_on/2: 任务 T06 依赖 T03 只写在 depends_on 里，没有对应的产物消费关系；声明顺序不能自证，补一条 consumes 或在评审里说明
  fix: 给 depends_on 的这条边补一条 consumes（消费被依赖任务的产物），或在评审里说明为什么只能按声明排序
W_ORDER_DECLARED_ONLY /tasks/5/depends_on/3: 任务 T06 依赖 T04 只写在 depends_on 里，没有对应的产物消费关系；声明顺序不能自证，补一条 consumes 或在评审里说明
  fix: 给 depends_on 的这条边补一条 consumes（消费被依赖任务的产物），或在评审里说明为什么只能按声明排序
W_ORDER_DECLARED_ONLY /tasks/5/depends_on/4: 任务 T06 依赖 T05 只写在 depends_on 里，没有对应的产物消费关系；声明顺序不能自证，补一条 consumes 或在评审里说明
  fix: 给 depends_on 的这条边补一条 consumes（消费被依赖任务的产物），或在评审里说明为什么只能按声明排序
W_ORDER_DECLARED_ONLY /tasks/6/depends_on/0: 任务 T07 依赖 T01 只写在 depends_on 里，没有对应的产物消费关系；声明顺序不能自证，补一条 consumes 或在评审里说明
  fix: 给 depends_on 的这条边补一条 consumes（消费被依赖任务的产物），或在评审里说明为什么只能按声明排序
W_ORDER_DECLARED_ONLY /tasks/6/depends_on/1: 任务 T07 依赖 T02 只写在 depends_on 里，没有对应的产物消费关系；声明顺序不能自证，补一条 consumes 或在评审里说明
  fix: 给 depends_on 的这条边补一条 consumes（消费被依赖任务的产物），或在评审里说明为什么只能按声明排序
W_ORDER_DECLARED_ONLY /tasks/6/depends_on/2: 任务 T07 依赖 T03 只写在 depends_on 里，没有对应的产物消费关系；声明顺序不能自证，补一条 consumes 或在评审里说明
  fix: 给 depends_on 的这条边补一条 consumes（消费被依赖任务的产物），或在评审里说明为什么只能按声明排序
W_ORDER_DECLARED_ONLY /tasks/6/depends_on/3: 任务 T07 依赖 T04 只写在 depends_on 里，没有对应的产物消费关系；声明顺序不能自证，补一条 consumes 或在评审里说明
  fix: 给 depends_on 的这条边补一条 consumes（消费被依赖任务的产物），或在评审里说明为什么只能按声明排序
W_ORDER_DECLARED_ONLY /tasks/6/depends_on/4: 任务 T07 依赖 T05 只写在 depends_on 里，没有对应的产物消费关系；声明顺序不能自证，补一条 consumes 或在评审里说明
  fix: 给 depends_on 的这条边补一条 consumes（消费被依赖任务的产物），或在评审里说明为什么只能按声明排序
W_ORDER_DECLARED_ONLY /tasks/6/depends_on/5: 任务 T07 依赖 T06 只写在 depends_on 里，没有对应的产物消费关系；声明顺序不能自证，补一条 consumes 或在评审里说明
  fix: 给 depends_on 的这条边补一条 consumes（消费被依赖任务的产物），或在评审里说明为什么只能按声明排序
W_ORDER_DECLARED_ONLY /tasks/7/depends_on/0: 任务 T08 依赖 T01 只写在 depends_on 里，没有对应的产物消费关系；声明顺序不能自证，补一条 consumes 或在评审里说明
  fix: 给 depends_on 的这条边补一条 consumes（消费被依赖任务的产物），或在评审里说明为什么只能按声明排序
W_ORDER_DECLARED_ONLY /tasks/7/depends_on/1: 任务 T08 依赖 T02 只写在 depends_on 里，没有对应的产物消费关系；声明顺序不能自证，补一条 consumes 或在评审里说明
  fix: 给 depends_on 的这条边补一条 consumes（消费被依赖任务的产物），或在评审里说明为什么只能按声明排序
W_ORDER_DECLARED_ONLY /tasks/7/depends_on/2: 任务 T08 依赖 T03 只写在 depends_on 里，没有对应的产物消费关系；声明顺序不能自证，补一条 consumes 或在评审里说明
  fix: 给 depends_on 的这条边补一条 consumes（消费被依赖任务的产物），或在评审里说明为什么只能按声明排序
W_ORDER_DECLARED_ONLY /tasks/7/depends_on/3: 任务 T08 依赖 T04 只写在 depends_on 里，没有对应的产物消费关系；声明顺序不能自证，补一条 consumes 或在评审里说明
  fix: 给 depends_on 的这条边补一条 consumes（消费被依赖任务的产物），或在评审里说明为什么只能按声明排序
W_ORDER_DECLARED_ONLY /tasks/7/depends_on/4: 任务 T08 依赖 T05 只写在 depends_on 里，没有对应的产物消费关系；声明顺序不能自证，补一条 consumes 或在评审里说明
  fix: 给 depends_on 的这条边补一条 consumes（消费被依赖任务的产物），或在评审里说明为什么只能按声明排序
W_ORDER_DECLARED_ONLY /tasks/7/depends_on/5: 任务 T08 依赖 T06 只写在 depends_on 里，没有对应的产物消费关系；声明顺序不能自证，补一条 consumes 或在评审里说明
  fix: 给 depends_on 的这条边补一条 consumes（消费被依赖任务的产物），或在评审里说明为什么只能按声明排序
W_ORDER_DECLARED_ONLY /tasks/7/depends_on/6: 任务 T08 依赖 T07 只写在 depends_on 里，没有对应的产物消费关系；声明顺序不能自证，补一条 consumes 或在评审里说明
  fix: 给 depends_on 的这条边补一条 consumes（消费被依赖任务的产物），或在评审里说明为什么只能按声明排序

```

### codist drawing check drawings/DRW-0001.md

退出码：2

```text
E_CREATED_COVERAGE /tasks/0/steps/0/run/cmd: 被引用的测试方法 content_hash 无法证明：tests/red/t01/canonical.py 不存在
  fix: 被引用的 src/ tests/ 路径必须由不晚于该任务的 declarations.created 覆盖，或属于本图声明且工作树里已存在的文件；测试方法必须在文件里按 AST 真实存在
E_CREATED_COVERAGE /tasks/0/steps/1/run/cmd: 被引用的测试方法 content_hash 无法证明：tests/red/t01/canonical.py 不存在
  fix: 被引用的 src/ tests/ 路径必须由不晚于该任务的 declarations.created 覆盖，或属于本图声明且工作树里已存在的文件；测试方法必须在文件里按 AST 真实存在
E_CREATED_COVERAGE /tasks/0/steps/2/run/cmd: 被引用的测试方法 content_hash 无法证明：tests/red/t01/canonical.py 不存在
  fix: 被引用的 src/ tests/ 路径必须由不晚于该任务的 declarations.created 覆盖，或属于本图声明且工作树里已存在的文件；测试方法必须在文件里按 AST 真实存在
E_CREATED_COVERAGE /tasks/0/steps/3/run/cmd: 被引用的测试方法 content_hash 无法证明：tests/red/t01/canonical.py 不存在
  fix: 被引用的 src/ tests/ 路径必须由不晚于该任务的 declarations.created 覆盖，或属于本图声明且工作树里已存在的文件；测试方法必须在文件里按 AST 真实存在
E_CREATED_COVERAGE /tasks/0/steps/4/run/cmd: 被引用的测试方法 test_valid 无法证明：tests/test_contract_portable_hashes.py 不存在
  fix: 被引用的 src/ tests/ 路径必须由不晚于该任务的 declarations.created 覆盖，或属于本图声明且工作树里已存在的文件；测试方法必须在文件里按 AST 真实存在
E_CREATED_COVERAGE /tasks/0/steps/5/run/cmd: 被引用的测试方法 test_invalid_rejected 无法证明：tests/test_contract_portable_hashes.py 不存在
  fix: 被引用的 src/ tests/ 路径必须由不晚于该任务的 declarations.created 覆盖，或属于本图声明且工作树里已存在的文件；测试方法必须在文件里按 AST 真实存在
E_CREATED_COVERAGE /tasks/0/steps/6/run/cmd: 被引用的测试方法 test_valid 无法证明：tests/test_contract_signature_time_exception.py 不存在
  fix: 被引用的 src/ tests/ 路径必须由不晚于该任务的 declarations.created 覆盖，或属于本图声明且工作树里已存在的文件；测试方法必须在文件里按 AST 真实存在
E_CREATED_COVERAGE /tasks/0/steps/7/run/cmd: 被引用的测试方法 test_invalid_rejected 无法证明：tests/test_contract_signature_time_exception.py 不存在
  fix: 被引用的 src/ tests/ 路径必须由不晚于该任务的 declarations.created 覆盖，或属于本图声明且工作树里已存在的文件；测试方法必须在文件里按 AST 真实存在
E_CREATED_COVERAGE /tasks/1/steps/0/run/cmd: 被引用的测试方法 verify_chain 无法证明：tests/red/t02/ledger_core.py 不存在
  fix: 被引用的 src/ tests/ 路径必须由不晚于该任务的 declarations.created 覆盖，或属于本图声明且工作树里已存在的文件；测试方法必须在文件里按 AST 真实存在
E_CREATED_COVERAGE /tasks/1/steps/1/run/cmd: 被引用的测试方法 verify_chain 无法证明：tests/red/t02/ledger_core.py 不存在
  fix: 被引用的 src/ tests/ 路径必须由不晚于该任务的 declarations.created 覆盖，或属于本图声明且工作树里已存在的文件；测试方法必须在文件里按 AST 真实存在
E_CREATED_COVERAGE /tasks/1/steps/2/run/cmd: 被引用的测试方法 verify_chain 无法证明：tests/red/t02/ledger_core.py 不存在
  fix: 被引用的 src/ tests/ 路径必须由不晚于该任务的 declarations.created 覆盖，或属于本图声明且工作树里已存在的文件；测试方法必须在文件里按 AST 真实存在
E_CREATED_COVERAGE /tasks/1/steps/3/run/cmd: 被引用的测试方法 verify_chain 无法证明：tests/red/t02/ledger_core.py 不存在
  fix: 被引用的 src/ tests/ 路径必须由不晚于该任务的 declarations.created 覆盖，或属于本图声明且工作树里已存在的文件；测试方法必须在文件里按 AST 真实存在
E_CREATED_COVERAGE /tasks/1/steps/4/run/cmd: 被引用的测试方法 test_valid 无法证明：tests/test_contract_event_envelope.py 不存在
  fix: 被引用的 src/ tests/ 路径必须由不晚于该任务的 declarations.created 覆盖，或属于本图声明且工作树里已存在的文件；测试方法必须在文件里按 AST 真实存在
E_CREATED_COVERAGE /tasks/1/steps/5/run/cmd: 被引用的测试方法 test_invalid_rejected 无法证明：tests/test_contract_event_envelope.py 不存在
  fix: 被引用的 src/ tests/ 路径必须由不晚于该任务的 declarations.created 覆盖，或属于本图声明且工作树里已存在的文件；测试方法必须在文件里按 AST 真实存在
E_CREATED_COVERAGE /tasks/1/steps/6/run/cmd: 被引用的测试方法 test_valid 无法证明：tests/test_contract_event_authority.py 不存在
  fix: 被引用的 src/ tests/ 路径必须由不晚于该任务的 declarations.created 覆盖，或属于本图声明且工作树里已存在的文件；测试方法必须在文件里按 AST 真实存在
E_CREATED_COVERAGE /tasks/1/steps/7/run/cmd: 被引用的测试方法 test_invalid_rejected 无法证明：tests/test_contract_event_authority.py 不存在
  fix: 被引用的 src/ tests/ 路径必须由不晚于该任务的 declarations.created 覆盖，或属于本图声明且工作树里已存在的文件；测试方法必须在文件里按 AST 真实存在
E_CREATED_COVERAGE /tasks/2/steps/0/run/cmd: 被引用的测试方法 verify_reference 无法证明：tests/red/t03/artifact_io.py 不存在
  fix: 被引用的 src/ tests/ 路径必须由不晚于该任务的 declarations.created 覆盖，或属于本图声明且工作树里已存在的文件；测试方法必须在文件里按 AST 真实存在
E_CREATED_COVERAGE /tasks/2/steps/1/run/cmd: 被引用的测试方法 verify_reference 无法证明：tests/red/t03/artifact_io.py 不存在
  fix: 被引用的 src/ tests/ 路径必须由不晚于该任务的 declarations.created 覆盖，或属于本图声明且工作树里已存在的文件；测试方法必须在文件里按 AST 真实存在
E_CREATED_COVERAGE /tasks/2/steps/2/run/cmd: 被引用的测试方法 test_valid 无法证明：tests/test_contract_external_evidence.py 不存在
  fix: 被引用的 src/ tests/ 路径必须由不晚于该任务的 declarations.created 覆盖，或属于本图声明且工作树里已存在的文件；测试方法必须在文件里按 AST 真实存在
E_CREATED_COVERAGE /tasks/2/steps/3/run/cmd: 被引用的测试方法 test_invalid_rejected 无法证明：tests/test_contract_external_evidence.py 不存在
  fix: 被引用的 src/ tests/ 路径必须由不晚于该任务的 declarations.created 覆盖，或属于本图声明且工作树里已存在的文件；测试方法必须在文件里按 AST 真实存在
E_CREATED_COVERAGE /tasks/3/steps/0/run/cmd: 被引用的测试方法 fold 无法证明：tests/red/t04/flow_model.py 不存在
  fix: 被引用的 src/ tests/ 路径必须由不晚于该任务的 declarations.created 覆盖，或属于本图声明且工作树里已存在的文件；测试方法必须在文件里按 AST 真实存在
E_CREATED_COVERAGE /tasks/3/steps/1/run/cmd: 被引用的测试方法 fold 无法证明：tests/red/t04/flow_model.py 不存在
  fix: 被引用的 src/ tests/ 路径必须由不晚于该任务的 declarations.created 覆盖，或属于本图声明且工作树里已存在的文件；测试方法必须在文件里按 AST 真实存在
E_CREATED_COVERAGE /tasks/3/steps/2/run/cmd: 被引用的测试方法 test_valid 无法证明：tests/test_contract_event_truth.py 不存在
  fix: 被引用的 src/ tests/ 路径必须由不晚于该任务的 declarations.created 覆盖，或属于本图声明且工作树里已存在的文件；测试方法必须在文件里按 AST 真实存在
E_CREATED_COVERAGE /tasks/3/steps/3/run/cmd: 被引用的测试方法 test_invalid_rejected 无法证明：tests/test_contract_event_truth.py 不存在
  fix: 被引用的 src/ tests/ 路径必须由不晚于该任务的 declarations.created 覆盖，或属于本图声明且工作树里已存在的文件；测试方法必须在文件里按 AST 真实存在
E_CREATED_COVERAGE /tasks/4/steps/0/run/cmd: 被引用的测试方法 rotate 无法证明：tests/red/t05/ledger_store.py 不存在
  fix: 被引用的 src/ tests/ 路径必须由不晚于该任务的 declarations.created 覆盖，或属于本图声明且工作树里已存在的文件；测试方法必须在文件里按 AST 真实存在
E_CREATED_COVERAGE /tasks/4/steps/1/run/cmd: 被引用的测试方法 rotate 无法证明：tests/red/t05/ledger_store.py 不存在
  fix: 被引用的 src/ tests/ 路径必须由不晚于该任务的 declarations.created 覆盖，或属于本图声明且工作树里已存在的文件；测试方法必须在文件里按 AST 真实存在
E_CREATED_COVERAGE /tasks/4/steps/2/run/cmd: 被引用的测试方法 rotate 无法证明：tests/red/t05/ledger_store.py 不存在
  fix: 被引用的 src/ tests/ 路径必须由不晚于该任务的 declarations.created 覆盖，或属于本图声明且工作树里已存在的文件；测试方法必须在文件里按 AST 真实存在
E_CREATED_COVERAGE /tasks/4/steps/3/run/cmd: 被引用的测试方法 rotate 无法证明：tests/red/t05/ledger_store.py 不存在
  fix: 被引用的 src/ tests/ 路径必须由不晚于该任务的 declarations.created 覆盖，或属于本图声明且工作树里已存在的文件；测试方法必须在文件里按 AST 真实存在
E_CREATED_COVERAGE /tasks/4/steps/4/run/cmd: 被引用的测试方法 rotate 无法证明：tests/red/t05/ledger_store.py 不存在
  fix: 被引用的 src/ tests/ 路径必须由不晚于该任务的 declarations.created 覆盖，或属于本图声明且工作树里已存在的文件；测试方法必须在文件里按 AST 真实存在
E_CREATED_COVERAGE /tasks/4/steps/5/run/cmd: 被引用的测试方法 rotate 无法证明：tests/red/t05/ledger_store.py 不存在
  fix: 被引用的 src/ tests/ 路径必须由不晚于该任务的 declarations.created 覆盖，或属于本图声明且工作树里已存在的文件；测试方法必须在文件里按 AST 真实存在
E_CREATED_COVERAGE /tasks/4/steps/6/run/cmd: 被引用的测试方法 test_valid 无法证明：tests/test_contract_ledger_rotation.py 不存在
  fix: 被引用的 src/ tests/ 路径必须由不晚于该任务的 declarations.created 覆盖，或属于本图声明且工作树里已存在的文件；测试方法必须在文件里按 AST 真实存在
E_CREATED_COVERAGE /tasks/4/steps/7/run/cmd: 被引用的测试方法 test_invalid_rejected 无法证明：tests/test_contract_ledger_rotation.py 不存在
  fix: 被引用的 src/ tests/ 路径必须由不晚于该任务的 declarations.created 覆盖，或属于本图声明且工作树里已存在的文件；测试方法必须在文件里按 AST 真实存在
E_CREATED_COVERAGE /tasks/4/steps/8/run/cmd: 被引用的测试方法 test_valid 无法证明：tests/test_contract_rotation_after_crossing.py 不存在
  fix: 被引用的 src/ tests/ 路径必须由不晚于该任务的 declarations.created 覆盖，或属于本图声明且工作树里已存在的文件；测试方法必须在文件里按 AST 真实存在
E_CREATED_COVERAGE /tasks/4/steps/9/run/cmd: 被引用的测试方法 test_invalid_rejected 无法证明：tests/test_contract_rotation_after_crossing.py 不存在
  fix: 被引用的 src/ tests/ 路径必须由不晚于该任务的 declarations.created 覆盖，或属于本图声明且工作树里已存在的文件；测试方法必须在文件里按 AST 真实存在
E_CREATED_COVERAGE /tasks/4/steps/10/run/cmd: 被引用的测试方法 test_valid 无法证明：tests/test_contract_os_write_lock.py 不存在
  fix: 被引用的 src/ tests/ 路径必须由不晚于该任务的 declarations.created 覆盖，或属于本图声明且工作树里已存在的文件；测试方法必须在文件里按 AST 真实存在
E_CREATED_COVERAGE /tasks/4/steps/11/run/cmd: 被引用的测试方法 test_invalid_rejected 无法证明：tests/test_contract_os_write_lock.py 不存在
  fix: 被引用的 src/ tests/ 路径必须由不晚于该任务的 declarations.created 覆盖，或属于本图声明且工作树里已存在的文件；测试方法必须在文件里按 AST 真实存在
E_CREATED_COVERAGE /tasks/5/steps/0/run/cmd: 被引用的测试方法 recover 无法证明：tests/red/t06/_ledger_recover.py 不存在
  fix: 被引用的 src/ tests/ 路径必须由不晚于该任务的 declarations.created 覆盖，或属于本图声明且工作树里已存在的文件；测试方法必须在文件里按 AST 真实存在
E_CREATED_COVERAGE /tasks/5/steps/1/run/cmd: 被引用的测试方法 recover 无法证明：tests/red/t06/_ledger_recover.py 不存在
  fix: 被引用的 src/ tests/ 路径必须由不晚于该任务的 declarations.created 覆盖，或属于本图声明且工作树里已存在的文件；测试方法必须在文件里按 AST 真实存在
E_CREATED_COVERAGE /tasks/5/steps/2/run/cmd: 被引用的测试方法 recover 无法证明：tests/red/t06/_ledger_recover.py 不存在
  fix: 被引用的 src/ tests/ 路径必须由不晚于该任务的 declarations.created 覆盖，或属于本图声明且工作树里已存在的文件；测试方法必须在文件里按 AST 真实存在
E_CREATED_COVERAGE /tasks/5/steps/3/run/cmd: 被引用的测试方法 recover 无法证明：tests/red/t06/_ledger_recover.py 不存在
  fix: 被引用的 src/ tests/ 路径必须由不晚于该任务的 declarations.created 覆盖，或属于本图声明且工作树里已存在的文件；测试方法必须在文件里按 AST 真实存在
E_CREATED_COVERAGE /tasks/5/steps/4/run/cmd: 被引用的测试方法 test_valid 无法证明：tests/test_contract_cache_recovery.py 不存在
  fix: 被引用的 src/ tests/ 路径必须由不晚于该任务的 declarations.created 覆盖，或属于本图声明且工作树里已存在的文件；测试方法必须在文件里按 AST 真实存在
E_CREATED_COVERAGE /tasks/5/steps/5/run/cmd: 被引用的测试方法 test_invalid_rejected 无法证明：tests/test_contract_cache_recovery.py 不存在
  fix: 被引用的 src/ tests/ 路径必须由不晚于该任务的 declarations.created 覆盖，或属于本图声明且工作树里已存在的文件；测试方法必须在文件里按 AST 真实存在
E_CREATED_COVERAGE /tasks/5/steps/6/run/cmd: 被引用的测试方法 test_valid 无法证明：tests/test_contract_recovery_idempotency.py 不存在
  fix: 被引用的 src/ tests/ 路径必须由不晚于该任务的 declarations.created 覆盖，或属于本图声明且工作树里已存在的文件；测试方法必须在文件里按 AST 真实存在
E_CREATED_COVERAGE /tasks/5/steps/7/run/cmd: 被引用的测试方法 test_invalid_rejected 无法证明：tests/test_contract_recovery_idempotency.py 不存在
  fix: 被引用的 src/ tests/ 路径必须由不晚于该任务的 declarations.created 覆盖，或属于本图声明且工作树里已存在的文件；测试方法必须在文件里按 AST 真实存在
E_CREATED_COVERAGE /tasks/6/steps/0/run/cmd: 被引用的测试方法 events 无法证明：tests/red/t07/ledger_store.py 不存在
  fix: 被引用的 src/ tests/ 路径必须由不晚于该任务的 declarations.created 覆盖，或属于本图声明且工作树里已存在的文件；测试方法必须在文件里按 AST 真实存在
E_CREATED_COVERAGE /tasks/6/steps/1/run/cmd: 被引用的测试方法 events 无法证明：tests/red/t07/ledger_store.py 不存在
  fix: 被引用的 src/ tests/ 路径必须由不晚于该任务的 declarations.created 覆盖，或属于本图声明且工作树里已存在的文件；测试方法必须在文件里按 AST 真实存在
E_CREATED_COVERAGE /tasks/6/steps/2/run/cmd: 被引用的测试方法 test_valid 无法证明：tests/test_contract_ledger_read_surface.py 不存在
  fix: 被引用的 src/ tests/ 路径必须由不晚于该任务的 declarations.created 覆盖，或属于本图声明且工作树里已存在的文件；测试方法必须在文件里按 AST 真实存在
E_CREATED_COVERAGE /tasks/6/steps/3/run/cmd: 被引用的测试方法 test_invalid_rejected 无法证明：tests/test_contract_ledger_read_surface.py 不存在
  fix: 被引用的 src/ tests/ 路径必须由不晚于该任务的 declarations.created 覆盖，或属于本图声明且工作树里已存在的文件；测试方法必须在文件里按 AST 真实存在
E_CREATED_COVERAGE /tasks/7/steps/0/run/cmd: 被引用的测试方法 main 无法证明：tests/red/t08/ledger.py 不存在
  fix: 被引用的 src/ tests/ 路径必须由不晚于该任务的 declarations.created 覆盖，或属于本图声明且工作树里已存在的文件；测试方法必须在文件里按 AST 真实存在
E_CREATED_COVERAGE /tasks/7/steps/1/run/cmd: 被引用的测试方法 main 无法证明：tests/red/t08/ledger.py 不存在
  fix: 被引用的 src/ tests/ 路径必须由不晚于该任务的 declarations.created 覆盖，或属于本图声明且工作树里已存在的文件；测试方法必须在文件里按 AST 真实存在
E_CREATED_COVERAGE /tasks/7/steps/2/run/cmd: 被引用的测试方法 test_valid 无法证明：tests/test_contract_readonly_queries.py 不存在
  fix: 被引用的 src/ tests/ 路径必须由不晚于该任务的 declarations.created 覆盖，或属于本图声明且工作树里已存在的文件；测试方法必须在文件里按 AST 真实存在
E_CREATED_COVERAGE /tasks/7/steps/3/run/cmd: 被引用的测试方法 test_invalid_rejected 无法证明：tests/test_contract_readonly_queries.py 不存在
  fix: 被引用的 src/ tests/ 路径必须由不晚于该任务的 declarations.created 覆盖，或属于本图声明且工作树里已存在的文件；测试方法必须在文件里按 AST 真实存在
E_CREATED_COVERAGE /tasks/7/steps/4/run/cmd: 被引用的测试方法 test_valid 无法证明：tests/test_contract_event_truth.py 不存在
  fix: 被引用的 src/ tests/ 路径必须由不晚于该任务的 declarations.created 覆盖，或属于本图声明且工作树里已存在的文件；测试方法必须在文件里按 AST 真实存在
E_CREATED_COVERAGE /tasks/7/steps/5/run/cmd: 被引用的测试方法 test_invalid_rejected 无法证明：tests/test_contract_event_truth.py 不存在
  fix: 被引用的 src/ tests/ 路径必须由不晚于该任务的 declarations.created 覆盖，或属于本图声明且工作树里已存在的文件；测试方法必须在文件里按 AST 真实存在
E_CREATED_COVERAGE /tasks/7/steps/6/run/cmd: 被引用的测试方法 test_valid 无法证明：tests/test_contract_event_envelope.py 不存在
  fix: 被引用的 src/ tests/ 路径必须由不晚于该任务的 declarations.created 覆盖，或属于本图声明且工作树里已存在的文件；测试方法必须在文件里按 AST 真实存在
E_CREATED_COVERAGE /tasks/7/steps/7/run/cmd: 被引用的测试方法 test_invalid_rejected 无法证明：tests/test_contract_event_envelope.py 不存在
  fix: 被引用的 src/ tests/ 路径必须由不晚于该任务的 declarations.created 覆盖，或属于本图声明且工作树里已存在的文件；测试方法必须在文件里按 AST 真实存在
E_CREATED_COVERAGE /tasks/7/steps/8/run/cmd: 被引用的测试方法 test_valid 无法证明：tests/test_contract_event_authority.py 不存在
  fix: 被引用的 src/ tests/ 路径必须由不晚于该任务的 declarations.created 覆盖，或属于本图声明且工作树里已存在的文件；测试方法必须在文件里按 AST 真实存在
E_CREATED_COVERAGE /tasks/7/steps/9/run/cmd: 被引用的测试方法 test_invalid_rejected 无法证明：tests/test_contract_event_authority.py 不存在
  fix: 被引用的 src/ tests/ 路径必须由不晚于该任务的 declarations.created 覆盖，或属于本图声明且工作树里已存在的文件；测试方法必须在文件里按 AST 真实存在
E_CREATED_COVERAGE /tasks/7/steps/10/run/cmd: 被引用的测试方法 test_valid 无法证明：tests/test_contract_external_evidence.py 不存在
  fix: 被引用的 src/ tests/ 路径必须由不晚于该任务的 declarations.created 覆盖，或属于本图声明且工作树里已存在的文件；测试方法必须在文件里按 AST 真实存在
E_CREATED_COVERAGE /tasks/7/steps/11/run/cmd: 被引用的测试方法 test_invalid_rejected 无法证明：tests/test_contract_external_evidence.py 不存在
  fix: 被引用的 src/ tests/ 路径必须由不晚于该任务的 declarations.created 覆盖，或属于本图声明且工作树里已存在的文件；测试方法必须在文件里按 AST 真实存在
E_CREATED_COVERAGE /tasks/7/steps/12/run/cmd: 被引用的测试方法 test_valid 无法证明：tests/test_contract_ledger_rotation.py 不存在
  fix: 被引用的 src/ tests/ 路径必须由不晚于该任务的 declarations.created 覆盖，或属于本图声明且工作树里已存在的文件；测试方法必须在文件里按 AST 真实存在
E_CREATED_COVERAGE /tasks/7/steps/13/run/cmd: 被引用的测试方法 test_invalid_rejected 无法证明：tests/test_contract_ledger_rotation.py 不存在
  fix: 被引用的 src/ tests/ 路径必须由不晚于该任务的 declarations.created 覆盖，或属于本图声明且工作树里已存在的文件；测试方法必须在文件里按 AST 真实存在
E_CREATED_COVERAGE /tasks/7/steps/14/run/cmd: 被引用的测试方法 test_valid 无法证明：tests/test_contract_cache_recovery.py 不存在
  fix: 被引用的 src/ tests/ 路径必须由不晚于该任务的 declarations.created 覆盖，或属于本图声明且工作树里已存在的文件；测试方法必须在文件里按 AST 真实存在
E_CREATED_COVERAGE /tasks/7/steps/15/run/cmd: 被引用的测试方法 test_invalid_rejected 无法证明：tests/test_contract_cache_recovery.py 不存在
  fix: 被引用的 src/ tests/ 路径必须由不晚于该任务的 declarations.created 覆盖，或属于本图声明且工作树里已存在的文件；测试方法必须在文件里按 AST 真实存在
E_CREATED_COVERAGE /tasks/7/steps/16/run/cmd: 被引用的测试方法 test_valid 无法证明：tests/test_contract_ledger_read_surface.py 不存在
  fix: 被引用的 src/ tests/ 路径必须由不晚于该任务的 declarations.created 覆盖，或属于本图声明且工作树里已存在的文件；测试方法必须在文件里按 AST 真实存在
E_CREATED_COVERAGE /tasks/7/steps/17/run/cmd: 被引用的测试方法 test_invalid_rejected 无法证明：tests/test_contract_ledger_read_surface.py 不存在
  fix: 被引用的 src/ tests/ 路径必须由不晚于该任务的 declarations.created 覆盖，或属于本图声明且工作树里已存在的文件；测试方法必须在文件里按 AST 真实存在
E_CREATED_COVERAGE /tasks/7/steps/18/run/cmd: 被引用的测试方法 test_valid 无法证明：tests/test_contract_portable_hashes.py 不存在
  fix: 被引用的 src/ tests/ 路径必须由不晚于该任务的 declarations.created 覆盖，或属于本图声明且工作树里已存在的文件；测试方法必须在文件里按 AST 真实存在
E_CREATED_COVERAGE /tasks/7/steps/19/run/cmd: 被引用的测试方法 test_invalid_rejected 无法证明：tests/test_contract_portable_hashes.py 不存在
  fix: 被引用的 src/ tests/ 路径必须由不晚于该任务的 declarations.created 覆盖，或属于本图声明且工作树里已存在的文件；测试方法必须在文件里按 AST 真实存在
E_CREATED_COVERAGE /tasks/7/steps/20/run/cmd: 被引用的测试方法 test_valid 无法证明：tests/test_contract_os_write_lock.py 不存在
  fix: 被引用的 src/ tests/ 路径必须由不晚于该任务的 declarations.created 覆盖，或属于本图声明且工作树里已存在的文件；测试方法必须在文件里按 AST 真实存在
E_CREATED_COVERAGE /tasks/7/steps/21/run/cmd: 被引用的测试方法 test_invalid_rejected 无法证明：tests/test_contract_os_write_lock.py 不存在
  fix: 被引用的 src/ tests/ 路径必须由不晚于该任务的 declarations.created 覆盖，或属于本图声明且工作树里已存在的文件；测试方法必须在文件里按 AST 真实存在
E_CREATED_COVERAGE /tasks/7/steps/22/run/cmd: 被引用的测试方法 test_valid 无法证明：tests/test_contract_signature_time_exception.py 不存在
  fix: 被引用的 src/ tests/ 路径必须由不晚于该任务的 declarations.created 覆盖，或属于本图声明且工作树里已存在的文件；测试方法必须在文件里按 AST 真实存在
E_CREATED_COVERAGE /tasks/7/steps/23/run/cmd: 被引用的测试方法 test_invalid_rejected 无法证明：tests/test_contract_signature_time_exception.py 不存在
  fix: 被引用的 src/ tests/ 路径必须由不晚于该任务的 declarations.created 覆盖，或属于本图声明且工作树里已存在的文件；测试方法必须在文件里按 AST 真实存在
E_CREATED_COVERAGE /tasks/7/steps/24/run/cmd: 被引用的测试方法 test_valid 无法证明：tests/test_contract_rotation_after_crossing.py 不存在
  fix: 被引用的 src/ tests/ 路径必须由不晚于该任务的 declarations.created 覆盖，或属于本图声明且工作树里已存在的文件；测试方法必须在文件里按 AST 真实存在
E_CREATED_COVERAGE /tasks/7/steps/25/run/cmd: 被引用的测试方法 test_invalid_rejected 无法证明：tests/test_contract_rotation_after_crossing.py 不存在
  fix: 被引用的 src/ tests/ 路径必须由不晚于该任务的 declarations.created 覆盖，或属于本图声明且工作树里已存在的文件；测试方法必须在文件里按 AST 真实存在
E_CREATED_COVERAGE /tasks/7/steps/26/run/cmd: 被引用的测试方法 test_valid 无法证明：tests/test_contract_recovery_idempotency.py 不存在
  fix: 被引用的 src/ tests/ 路径必须由不晚于该任务的 declarations.created 覆盖，或属于本图声明且工作树里已存在的文件；测试方法必须在文件里按 AST 真实存在
E_CREATED_COVERAGE /tasks/7/steps/27/run/cmd: 被引用的测试方法 test_invalid_rejected 无法证明：tests/test_contract_recovery_idempotency.py 不存在
  fix: 被引用的 src/ tests/ 路径必须由不晚于该任务的 declarations.created 覆盖，或属于本图声明且工作树里已存在的文件；测试方法必须在文件里按 AST 真实存在
E_CREATED_COVERAGE /tasks/7/steps/28/run/cmd: 被引用的测试方法 test_prepare_fixtures 无法证明：tests/test_m1_wiring.py 不存在
  fix: 被引用的 src/ tests/ 路径必须由不晚于该任务的 declarations.created 覆盖，或属于本图声明且工作树里已存在的文件；测试方法必须在文件里按 AST 真实存在
E_CREATED_COVERAGE /tasks/7/steps/39/run/cmd: 被引用的测试方法 test_all_edges_valid 无法证明：tests/test_m1_wiring.py 不存在
  fix: 被引用的 src/ tests/ 路径必须由不晚于该任务的 declarations.created 覆盖，或属于本图声明且工作树里已存在的文件；测试方法必须在文件里按 AST 真实存在
E_CREATED_COVERAGE /tasks/7/steps/40/run/cmd: 被引用的测试方法 test_each_edge_rejects_bypass 无法证明：tests/test_m1_wiring.py 不存在
  fix: 被引用的 src/ tests/ 路径必须由不晚于该任务的 declarations.created 覆盖，或属于本图声明且工作树里已存在的文件；测试方法必须在文件里按 AST 真实存在
E_TECH_SUBSET /tasks/0/steps/0/do: confirmation 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/0/steps/0/do: confirmed_at 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/0/steps/1/do: confirmation 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/0/steps/1/do: confirmed_at 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/0/steps/2/do: confirmation 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/0/steps/2/do: confirmed_at 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/0/steps/3/do: confirmation 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/0/steps/3/do: confirmed_at 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/0/steps/4/do: confirmation 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/0/steps/4/do: confirmed_at 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/0/steps/5/do: confirmation 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/0/steps/5/do: confirmed_at 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/0/steps/6/do: confirmation 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/0/steps/6/do: confirmed_at 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/0/steps/6/expect: confirmed_at 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/0/steps/6/expect: payload 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/0/steps/7/do: confirmation 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/0/steps/7/do: confirmed_at 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/0/steps/7/expect: confirmed_at 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/0/steps/7/expect: payload 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/0/deliverables/1/shape: payload 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/1/steps/0/do: seq 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/1/steps/1/do: seq 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/1/steps/2/do: seq 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/1/steps/3/do: seq 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/1/steps/4/do: seq 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/1/steps/5/do: seq 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/1/steps/6/do: seq 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/1/steps/7/do: seq 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/2/steps/0/do: diff：同一能力出现两种实现（已选方案与未选方案并存）
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/2/steps/0/do: payload 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/2/steps/0/do: sha256 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/2/steps/0/do: show 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/2/steps/1/do: diff：同一能力出现两种实现（已选方案与未选方案并存）
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/2/steps/1/do: payload 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/2/steps/1/do: sha256 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/2/steps/1/do: show 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/2/steps/2/do: diff：同一能力出现两种实现（已选方案与未选方案并存）
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/2/steps/2/do: payload 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/2/steps/2/do: sha256 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/2/steps/2/do: show 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/2/steps/3/do: diff：同一能力出现两种实现（已选方案与未选方案并存）
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/2/steps/3/do: payload 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/2/steps/3/do: sha256 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/2/steps/3/do: show 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/3/steps/0/do: current 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/3/steps/1/do: current 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/3/steps/2/do: current 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/3/steps/2/expect: current 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/3/steps/3/do: current 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/3/steps/3/expect: current 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/4/steps/0/do: current 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/4/steps/0/do: index 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/4/steps/1/do: current 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/4/steps/1/do: index 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/4/steps/2/do: current 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/4/steps/2/do: index 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/4/steps/3/do: current 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/4/steps/3/do: index 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/4/steps/4/do: current 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/4/steps/4/do: index 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/4/steps/5/do: current 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/4/steps/5/do: index 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/4/steps/6/do: current 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/4/steps/6/do: index 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/4/steps/7/do: current 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/4/steps/7/do: index 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/4/steps/8/do: current 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/4/steps/8/do: index 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/4/steps/9/do: current 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/4/steps/9/do: index 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/4/steps/10/do: current 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/4/steps/10/do: index 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/4/steps/10/expect: pid：同一能力出现两种实现（已选方案与未选方案并存）
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/4/steps/11/do: current 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/4/steps/11/do: index 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/4/steps/11/expect: pid：同一能力出现两种实现（已选方案与未选方案并存）
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/5/steps/0/do: last_hash 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/5/steps/0/do: snapshot 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/5/steps/0/do: system.recovered 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/5/steps/1/do: last_hash 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/5/steps/1/do: snapshot 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/5/steps/1/do: system.recovered 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/5/steps/2/do: last_hash 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/5/steps/2/do: snapshot 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/5/steps/2/do: system.recovered 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/5/steps/3/do: last_hash 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/5/steps/3/do: snapshot 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/5/steps/3/do: system.recovered 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/5/steps/4/do: last_hash 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/5/steps/4/do: snapshot 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/5/steps/4/do: system.recovered 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/5/steps/5/do: last_hash 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/5/steps/5/do: snapshot 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/5/steps/5/do: system.recovered 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/5/steps/6/do: last_hash 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/5/steps/6/do: snapshot 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/5/steps/6/do: system.recovered 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/5/steps/6/expect: last_hash 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/5/steps/6/expect: system.recovered 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/5/steps/7/do: last_hash 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/5/steps/7/do: snapshot 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/5/steps/7/do: system.recovered 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/5/steps/7/expect: last_hash 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/5/steps/7/expect: system.recovered 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/6/steps/0/do: join 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/6/steps/0/do: memory：同一能力出现两种实现（已选方案与未选方案并存）
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/6/steps/0/do: table 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/6/steps/1/do: join 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/6/steps/1/do: memory：同一能力出现两种实现（已选方案与未选方案并存）
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/6/steps/1/do: table 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/6/steps/2/do: join 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/6/steps/2/do: memory：同一能力出现两种实现（已选方案与未选方案并存）
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/6/steps/2/do: table 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/6/steps/2/expect: seq 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/6/steps/3/do: join 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/6/steps/3/do: memory：同一能力出现两种实现（已选方案与未选方案并存）
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/6/steps/3/do: table 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/6/steps/3/expect: seq 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/7/steps/0/do: closed 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/7/steps/0/do: e2e 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/7/steps/1/do: closed 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/7/steps/1/do: e2e 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/7/steps/2/do: closed 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/7/steps/2/do: e2e 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/7/steps/3/do: closed 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/7/steps/3/do: e2e 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/7/steps/29/run/cmd: valid 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/7/steps/30/run/cmd: rotation 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/7/steps/31/run/cmd: recovery 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/7/steps/32/run/cmd: valid 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/7/steps/33/run/cmd: valid 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/7/steps/34/run/cmd: corrupt 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/7/steps/35/run/cmd: missing 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/7/steps/36/run/cmd: corrupt 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/7/steps/37/run/cmd: corrupt 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/7/steps/38/run/cmd: status 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/7/steps/38/run/cmd: valid 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/7/deliverables/4/shape: corrupt 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/7/deliverables/4/shape: missing 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/7/deliverables/4/shape: recovery 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/7/deliverables/4/shape: rotation 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
E_TECH_SUBSET /tasks/7/deliverables/4/shape: valid 没有命中 ARCH technology[].decision 或 build_buy[].chosen
  fix: 图纸的技术选型只能命中已注册 ARCH 的 technology[].decision 或 build_buy[].chosen（字符串取自身，对象取 chosen.id）；未登记先改 ARCH 并留决定记录
W_ORDER_DECLARED_ONLY /tasks/1/depends_on/0: 任务 T02 依赖 T01 只写在 depends_on 里，没有对应的产物消费关系；声明顺序不能自证，补一条 consumes 或在评审里说明
  fix: 给 depends_on 的这条边补一条 consumes（消费被依赖任务的产物），或在评审里说明为什么只能按声明排序
W_ORDER_DECLARED_ONLY /tasks/2/depends_on/0: 任务 T03 依赖 T01 只写在 depends_on 里，没有对应的产物消费关系；声明顺序不能自证，补一条 consumes 或在评审里说明
  fix: 给 depends_on 的这条边补一条 consumes（消费被依赖任务的产物），或在评审里说明为什么只能按声明排序
W_ORDER_DECLARED_ONLY /tasks/2/depends_on/1: 任务 T03 依赖 T02 只写在 depends_on 里，没有对应的产物消费关系；声明顺序不能自证，补一条 consumes 或在评审里说明
  fix: 给 depends_on 的这条边补一条 consumes（消费被依赖任务的产物），或在评审里说明为什么只能按声明排序
W_ORDER_DECLARED_ONLY /tasks/3/depends_on/0: 任务 T04 依赖 T01 只写在 depends_on 里，没有对应的产物消费关系；声明顺序不能自证，补一条 consumes 或在评审里说明
  fix: 给 depends_on 的这条边补一条 consumes（消费被依赖任务的产物），或在评审里说明为什么只能按声明排序
W_ORDER_DECLARED_ONLY /tasks/3/depends_on/1: 任务 T04 依赖 T02 只写在 depends_on 里，没有对应的产物消费关系；声明顺序不能自证，补一条 consumes 或在评审里说明
  fix: 给 depends_on 的这条边补一条 consumes（消费被依赖任务的产物），或在评审里说明为什么只能按声明排序
W_ORDER_DECLARED_ONLY /tasks/4/depends_on/0: 任务 T05 依赖 T01 只写在 depends_on 里，没有对应的产物消费关系；声明顺序不能自证，补一条 consumes 或在评审里说明
  fix: 给 depends_on 的这条边补一条 consumes（消费被依赖任务的产物），或在评审里说明为什么只能按声明排序
W_ORDER_DECLARED_ONLY /tasks/4/depends_on/1: 任务 T05 依赖 T02 只写在 depends_on 里，没有对应的产物消费关系；声明顺序不能自证，补一条 consumes 或在评审里说明
  fix: 给 depends_on 的这条边补一条 consumes（消费被依赖任务的产物），或在评审里说明为什么只能按声明排序
W_ORDER_DECLARED_ONLY /tasks/4/depends_on/2: 任务 T05 依赖 T03 只写在 depends_on 里，没有对应的产物消费关系；声明顺序不能自证，补一条 consumes 或在评审里说明
  fix: 给 depends_on 的这条边补一条 consumes（消费被依赖任务的产物），或在评审里说明为什么只能按声明排序
W_ORDER_DECLARED_ONLY /tasks/4/depends_on/3: 任务 T05 依赖 T04 只写在 depends_on 里，没有对应的产物消费关系；声明顺序不能自证，补一条 consumes 或在评审里说明
  fix: 给 depends_on 的这条边补一条 consumes（消费被依赖任务的产物），或在评审里说明为什么只能按声明排序
W_ORDER_DECLARED_ONLY /tasks/5/depends_on/0: 任务 T06 依赖 T01 只写在 depends_on 里，没有对应的产物消费关系；声明顺序不能自证，补一条 consumes 或在评审里说明
  fix: 给 depends_on 的这条边补一条 consumes（消费被依赖任务的产物），或在评审里说明为什么只能按声明排序
W_ORDER_DECLARED_ONLY /tasks/5/depends_on/1: 任务 T06 依赖 T02 只写在 depends_on 里，没有对应的产物消费关系；声明顺序不能自证，补一条 consumes 或在评审里说明
  fix: 给 depends_on 的这条边补一条 consumes（消费被依赖任务的产物），或在评审里说明为什么只能按声明排序
W_ORDER_DECLARED_ONLY /tasks/5/depends_on/2: 任务 T06 依赖 T03 只写在 depends_on 里，没有对应的产物消费关系；声明顺序不能自证，补一条 consumes 或在评审里说明
  fix: 给 depends_on 的这条边补一条 consumes（消费被依赖任务的产物），或在评审里说明为什么只能按声明排序
W_ORDER_DECLARED_ONLY /tasks/5/depends_on/3: 任务 T06 依赖 T04 只写在 depends_on 里，没有对应的产物消费关系；声明顺序不能自证，补一条 consumes 或在评审里说明
  fix: 给 depends_on 的这条边补一条 consumes（消费被依赖任务的产物），或在评审里说明为什么只能按声明排序
W_ORDER_DECLARED_ONLY /tasks/5/depends_on/4: 任务 T06 依赖 T05 只写在 depends_on 里，没有对应的产物消费关系；声明顺序不能自证，补一条 consumes 或在评审里说明
  fix: 给 depends_on 的这条边补一条 consumes（消费被依赖任务的产物），或在评审里说明为什么只能按声明排序

```

