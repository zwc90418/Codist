P0=0 / P1=4 / P2=3

- [P1] [src/codist/prd_revision.py:670](F:/codist/src/codist/prd_revision.py:670) **第 2 项仍有账本回退漏洞。** 注册时间实际位于事件顶层 `event["at"]`，这里却读 `payload["at"]`；[evaluate.py:154](F:/codist/src/codist/evaluate.py:154) 重复了同一错误。内存中隐藏 registry 缓存、保留真实账本后，两函数均返回 `None`，2999 年的复核记录从 `E_DECISION_MISSING` 变为零 finding。现有晚时间测试只覆盖 registry 路径，删掉账本回退仍不会红。应读取事件顶层时间，并区分“未注册”和“已注册但时间不可读”。

- [P1] [src/codist/checklist.py:702](F:/codist/src/codist/checklist.py:702) **第 4 项仍可同步追加洗白。** `claimed_by` 只证明 REQ/AC 存在及链接完整，没有证明它认领当前能力。内存新增公开码、补齐码表元数据、同步追加基线并写 `claimed_by: REQ-01` 后，`test_code_capability_trace` **15/15 仍通过**，该码却没有真实认领。另外，[checklist.py:639](F:/codist/src/codist/checklist.py:639) 使用 `any(token...)`：新增 `cli:codist.drawing#opt:--unapproved-b1c-probe`，仅模块名命中旧需求就获得认领并放行。应校验具体能力的关联，并补“无关但真实的 REQ”和“同步扩基线”反例。

- [P1] [dispatch/M3/B1c/DRW-0013.candidate.md:488](F:/codist/dispatch/M3/B1c/DRW-0013.candidate.md:488) **第 5 项的接线证据仍不能检出断线。** W-12 negative 在 [test_req_architecture_fit.py:41](F:/codist/tests/test_req_architecture_fit.py:41) 直接调用 `fit_findings`，绕过声明的包装函数；内存删掉生产路径的该调用后，相关 **35 条测试仍通过**。W-16 包装层的 `extraction_diff` 结果没有被报告消费，真正拒绝来自 `prd_consistency` 的另一处复算；删掉包装层调用后，所选 **85 条只读测试全部通过**，negative 仍报原码。W-10 将候选生成替换为空列表，negative 也仍被坏结论拒绝。应针对每条具体调用边断线验证，不能用删除整个包装函数代替。

- [P1] [reviews/PRD-0001.rev17.review.json:1289](F:/codist/reviews/PRD-0001.rev17.review.json:1289) **第 7 项补齐了数量，但没有补齐可复核判断。** 86 条原子性结论中，84 条采用“截取需求开头＋同一段 keep 理由”；例如 REQ-69 明说“六条各自独立判定”，记录仍笼统称“单一判定链”，没有解释为何不可独立验收。[test_review_record.py:99](F:/codist/tests/test_review_record.py:99) 只查理由非空，无法区分这种模板。盲抽取也有直接矛盾：[记录第 1479 行](F:/codist/reviews/PRD-0001.rev17.review.json:1479) 称首次漏抽、复核补入，但 `first` 包含该锚点、`second` 反而没有；[extraction_diff:120](F:/codist/src/codist/prd_duplicates.py:120) 明确定义这是“第二次漏抽”。应补真实逐条判断，并使抽取原始结果、差异方向和处置说明一致。

- [P2] [tests/fixtures/prd-review/bad/record.json:59](F:/codist/tests/fixtures/prd-review/bad/record.json:59) **第 6 项尚非单缺陷夹具。** 此记录同时缺结论和理由，产生两个 `E_DECISION_INCOMPLETE`；minimal 坏记录同时缺 concurrency、deployments，产生两个 `E_DECISION_MISSING`。[test_review_gate_roots.py:115](F:/codist/tests/test_review_gate_roots.py:115) 删除整个包装函数，掩盖了这种同码互相兜底。应拆成单缺陷记录，并在目标检查粒度做对照。

- [P2] [dispatch/M3/B1c/DRW-0013.candidate.md:1760](F:/codist/dispatch/M3/B1c/DRW-0013.candidate.md:1760) **`--no-strict` 仍用于正式集成验收。** T07 C-01、EP-01 及 W-01/W-02 的 e2e 都携带该参数，并以退出 0 作为完成证据，不只是诊断。当前 strict 实跑已通过，应同步更新正式命令。

- [P2] [dispatch/DRW-0013/dry-run.md:107](F:/codist/dispatch/DRW-0013/dry-run.md:107) **干跑记录没有绑定当前候选内容。** 文件多处声称当前 hash 前缀为 `2f629e79`，实际 `drawing_hash` 重算为 `6df52435`。19 条 wiring 数量已同步，但内容标识未同步，不能据此确认干跑覆盖当前稿。

已核的修复：

- **第 1 项**：首图缺记录拒绝、补记录放行；另图精确注册 pin 才豁免，错误 hash 不豁免。临时根测试确实写入 PRD registry；本次另用内存文件覆盖复核。证据：[test_review_record.py:169](F:/codist/tests/test_review_record.py:169)、[prd_revision.py:731](F:/codist/src/codist/prd_revision.py:731)。
- **第 2 项的 registry 主路径**：测试确实只改 `at`，有早时间正例；使用带时区 `datetime` 比较。证据：[test_blind_extraction.py:191](F:/codist/tests/test_blind_extraction.py:191)、[prd_consistency.py:205](F:/codist/src/codist/prd_consistency.py:205)。
- **第 3、8、9 项**：闭集处置、坏图拒绝、空 tasks、minimal 必填及类型检查已修。内存撤掉对应检查后，相关反例测试会红。证据：[test_blind_extraction.py:104](F:/codist/tests/test_blind_extraction.py:104)、[test_evaluate.py:141](F:/codist/tests/test_evaluate.py:141)、[test_arch_novice.py:154](F:/codist/tests/test_arch_novice.py:154)。
- **其余已成立部分**：三个包装函数确有生产调用，W-20 删除理由成立；三个 bad 根不再缺基线；能力夹具不能冒充仓库认领，AC-82 其余三组反例保留；正式记录确有 90 条 verdict、86 条候选，三个能力确实来自已注册图纸。

全程未写文件。实跑 85 条只读测试通过，strict 图纸检查和 PRD scan 均退 0；真实根评估为 machine 8/8、pending 和 architecture warnings 均为空。未重跑会创建临时文件的 1614 条全量测试。Git 差异未见受保护目录或两个码表文件改动；上述全绿结果不足以关闭仍存 findings。