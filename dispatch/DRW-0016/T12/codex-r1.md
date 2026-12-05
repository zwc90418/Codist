P0: 无

P1:

1. **缺报告可绕过注册门。** [prd_registration.py:327](/F:/codist/src/codist/prd_registration.py:327)：只有 `review_value is not None` 才判门，报告缺失、损坏均可直接写 confirmation；即使债表有未清 P1，也跳过检查。另外，`gates(conclusion="pass")` 不提供报告也能通过。最小修法：首次签署无条件判门，必须提供可核报告或合法占位，缺项拒绝。

2. **真实 argue CLI 必然触发未定义函数。** [review.py:1587](/F:/codist/src/codist/review.py:1587)：`main()` 在 `_find_finding`、`_reason_evidence` 定义之前执行；`python -m codist.review argue ...` 到第 1283/1284 行会抛 `NameError`。现有测试先 import 再调用 `main()`，覆盖不到。最小修法：将 `__main__` 执行块移至文件末尾。

3. **注册门没有核对报告实际绑定的内容。** [review_checks.py:1294](/F:/codist/src/codist/review_checks.py:1294)：这里只调用形状检查 `check_release_basis`，`_artifact_mismatch` 也只比较 kind/id/rev；同版本内容改变、虚构 sha256/materials、coverage 不覆盖实际范围，仍能放行。最小修法：接入实际内容、上游和独立 scope 的绑定核验，待签 PRD 使用本次待签内容作为事实输入。

4. **argued 可在裁决前直接核销。** [review_debt.py:799](/F:/codist/src/codist/review_debt.py:799)：`set_status(..., "closed")` 对 argued 无限制，既有 `close_p2` 也能直接关闭；随后 `counts_as_cleared` 为真、门禁解除，无需裁决事件。最小修法：统一状态迁移校验，普通核销不得清除未裁决争议；新增测试不能以直接核销证明 AC-162/c2。

5. **重复登记可以降低债务等级。** [review_debt.py:767](/F:/codist/src/codist/review_debt.py:767)：同 ID 的未清条目被新行整体替换；原 P2 可被覆盖为 `p3/debt`，随即解除收口阻塞。最小修法：合并使用既有 `escalate` 保留较高等级，降级必须走明确授权流程。

6. **无摘要的计划绑定没有验证 pin 和计数。** [review_store.py:1122](/F:/codist/src/codist/review_store.py:1122)：历史事件只要存在，就生成降级债并返回 `ok=True`；删除计划 prd pin、修改 pin 或计数也能通过。`binding()` 后续的 `read_registered` 仅检查注册存在并读取字节，补不上此校验。最小修法：复用 `_milestone_content_hash` 的事实核验，再附加摘要缺失的降级信息。

7. **最新评审会直接抹去尚未裁决的旧拆分建议。** [review_store.py:1235](/F:/codist/src/codist/review_store.py:1235)：最新版本替换整个候选集，没有要求旧建议存在裁决或明确承接关系。实际 rev29 的 `REQ-18`、rev30 的 `REQ-130` 已不在 rev31 的 split 集合中。最小修法：累计未裁决建议并去重，只有明确裁决或可核替代关系才能移除。

P2:

1. **摘要降级只在辅助函数里可见，未进入真实门禁结果。** [review_checks.py:1268](/F:/codist/src/codist/review_checks.py:1268)：`bindings` 初始化后原样返回，`binding_report()` 无生产调用；测试自行拼接结果不能证明接线。最小修法：在门判定中调用并传播绑定结果，使实际回执显示 degraded 和带 owner/due 的 P2 债。

2. **豁免到期没有执行语义。** [review_debt.py:606](/F:/codist/src/codist/review_debt.py:606)：`expires_at` 只检查格式，已过期的 waived 条目仍永久放行收口。最小修法：注入时钟，只有未到期豁免才视为解除阻塞。

3. **waived 在三道门中的解释不一致。** [review_checks.py:1110](/F:/codist/src/codist/review_checks.py:1110)：本地 `_CLEARED` 不含 waived，而债务模块包含；有效豁免的 P1 仍挡派工，豁免 P2 又会被转成缺少 waiver 的债行，导致注册落债失败。最小修法：共享有效豁免判据，并在转换时保留 waiver。

4. **不同 PRD 的拆分裁决会串用。** [review_store.py:1199](/F:/codist/src/codist/review_store.py:1199)：所有裁决文件合并为 `decisions[req_id]`，PRD-A 对 `REQ-01` 的裁决能解除 PRD-B 同编号建议。最小修法：至少以 `(prd_id, req_id)` 隔离，并绑定建议来源。

七问核对：

1. dispatch、closure 确实接入 `gates`；confirmation 是条件接入，存在上述绕过。`gates → closure_gate` 是委托关系；`prd.py::_review_gate → require_record` 是范围外既有注册路径，尚未统一，不能宣称全仓注册已归一。
2. `closure.check`、公开 `run_cases` 均先判门；其内层 `_run_cases` 不构成这两条路径上的绕过。既有接缝未修改，落盘证据记录 11 项通过。
3. argue 本身不改 severity/owner/due，超期处理保留这些字段；未发现新增裁决事件或实际唤醒调用。但 CLI 和裁决前核销有上述问题。
4. 正常合同调用顺序满足机械筛、不同通道、仍反驳才问人；每次发回自查计一次重派，未收口时 `apply_outcome` 拒绝推进。
5. 显式传入的两种历史 schema 被门拒绝，仍可读取。当前算法取 rev31 的 **44 条**，不是 rev29 的 41 条；用最新版本展示合理，用它无条件遗忘旧债不合理。
6. 有摘要时可发现同计数修改；账本不可读、确认事件缺失会拒绝。无摘要的 pin 核验和真实降级传播不完整；目前没有因摘要债自动阻挡 M6，而拆分未裁决仍挡收口。
7. 既有测试类及 main 红探针未修改；P2-DEBT 保持空仓。未发现新增 skipTest、空断言或伪造证据迹象；16 份输出均与日志哈希一致。main 探针仍无条件失败。

`ledger_core.py` 的兼容修改必要且可接受；额外并入已有键集合虽冗余，目前不构成功能问题。

结论: **不可收口**。本轮只读审查，未运行测试套件、未修改文件。