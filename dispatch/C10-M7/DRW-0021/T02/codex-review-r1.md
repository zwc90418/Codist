**结论：阻塞。** 正常路径会核对 P2 债表和督导的 `note.closed`，但提交者提供的 finding 状态可以让 P2 根本不进入接收检查。阶段前序和只读评审报告也缺少独立证据。

**P0**

未发现 P0。

**P1**

- **P2 可以在督导未接收时放行。** `_findings` 拒绝提交者自填 `waived`，却保留外部 findings 自填的 `closed`、`fixed` 或 `resolved`。共享门会将这些状态视为已清，提交门随后得到空的必交 P2 集合，空申请直接返回。这样既不需要债表行，也不需要 `note.closed`。AC-168/c11 只覆盖仍为 open 且已提出申请的情形。应以可信处置事实确认关闭状态。`src/codist/submit.py:202`、`src/codist/review_checks.py:1305`、`src/codist/submit.py:231`、`src/codist/submit.py:287`
- **P2 接收没有逐条绑定被评审的 finding。** 必交项按 ID 收成集合，申请与报告也只按 ID 匹配。两条内容不同、显式 ID 相同的 P2 可以共用一份申请和一次接收。移交键包含制品哈希和申请行，却不含报告摘要或 finding 内容，相同制品重新评审后也可能沿用旧接收。AC-168/c10、c11 要求每条 P2 都有对应申请和接收。`src/codist/submit.py:231`、`src/codist/submit.py:249`、`src/codist/submit.py:275`、`src/codist/review_schema.py:773`
- **债表的 owner 和 due 实际由 worker 申请锁定。** `accept_p2` 要求督导给出的行与申请逐字段相等，写表时又从 worker 的 `requests` 取值。测试甚至要求督导改派 owner 时拒绝。REQ-143 要求 worker 提交完整申请，同时保留督导决定最终 owner 和到期日的权力。`src/codist/submit.py:334`、`src/codist/submit.py:351`、`tests/test_worker_contract.py:2213`
- **督导接收的身份边界缺少证明。** 以真实 `worker` 角色调用，能力表会拒绝 `note.closed`，单独写债表也过不了门。但 `accept_p2` 和账本追加都只看调用方传入的 `actor.role`，债表写入口 `add_rows` 本身也没有角色参数。现有证据能证明角色规则和事件关联，不能证明能调用这些入口的 worker 无法冒充督导。REQ-149 的验收需要覆盖实际 worker 调用边界。`src/codist/submit.py:328`、`src/codist/ledger_core.py:133`、`src/codist/ledger_store.py:317`、`src/codist/review_debt.py:1724`
- **阶段前序由提交对象自报。** PRD 门直接读取 `submission.completed`，代码验收直接读取 `submission.status`。前者没有核对对应讨论已提交，后者没有核对对应派发已由督导进入 reviewing。PRD 成功夹具默认填入 `discussion`，实际只创建本次 PRD 派发事件，因此绿灯本身就未证明 AC-167/c3 的前序成立。`src/codist/submit.py:64`、`src/codist/submit.py:72`、`src/codist/submit.py:430`、`tests/test_worker_contract.py:1989`、`tests/test_worker_contract.py:2017`
- **报告与制品字节绑定，但报告本身可随提交替换。** 制品路径确实重读文件并验哈希，报告摘要却只与同一提交携带的收据比较。代码最终验收还传入 `first_submission=True`，原来的 `pending` 收据因此继续有效，并跳过报告摘要比较。AC-167/c7 的成功用例正是给这份 pending 收据临时附加报告。REQ-151 要求最终报告可从可信评审记录独立复核。`src/codist/submit.py:102`、`src/codist/submit.py:162`、`src/codist/submit.py:436`、`src/codist/worker_receipt.py:234`、`tests/test_worker_contract.py:2132`
- **签署没有绑定获授权的提交。** `sign` 只校验 `by`、时间和非空 `capability_ref`。注册时再用同一份 `confirmation` 重建签署，核对 `by` 后重跑当前提交门。已有确认可移到同一督导名下另一份通过提交门的草稿上。应将确认绑定到已提交制品及报告摘要，并核验授权来源，同时保持签署只改 `confirmation`。`src/codist/submit.py:383`、`src/codist/submit.py:401`

**P2**

- **收据拒绝只有部分复用。** 普通配置摘要不一致确实进入 `worker_receipt`。缺收据则由提交门自己的 `_object` 提前拒绝，带 `group_id` 的计划摘要冲突也在提交门另判。现有测试只断言最终错误码相同，不能证明缺收据使用了既有判据。`src/codist/submit.py:139`、`src/codist/submit.py:148`、`src/codist/worker_receipt.py:225`、`tests/test_worker_contract.py:2249`
- **阶段与类型矩阵覆盖不全。** management 的两条并列路径都测到了 `stage_chain`，但没有通过提交门。夹具只构造 discussion、prd、build，没有 arch 单阶段成功用例。类型错配也只测了 PRD 提交附 arch 报告。`tests/test_worker_contract.py:1994`、`tests/test_worker_contract.py:2072`、`tests/test_worker_contract.py:2246`

其余重点静态核对成立：制品门排除 code，两个入口共用报告类型和制品字节检查。P0/P1 阻塞及 P2 候选取自 `review_checks.gates`，argue 另查既有账本裁决。签署函数只改 `confirmation`，两个 stale 夹具的实际 SHA-256 与收据一致。`worker_config` 已移除对 `worker_runtime` 的反向导入，doctor 调用时读取 `worker_runtime.worker_events`，保留了 monkeypatch 和漂移路径。`src/codist/submit.py:73`、`src/codist/submit.py:113`、`src/codist/submit.py:215`、`src/codist/submit.py:391`、`src/codist/worker_config.py:139`、`src/codist/doctor.py:778`

REVIEW: block