P0=0 P1=0 P2=0

本轮未发现待修问题。实跑 30 项只读测试全部通过；未改文件、未写 Git、未运行 closure/discover。内存探针替换存储读取和快照来源，保留实际校验与 hold 判据。

[通过] 判据1：原 P1-1 已修复。
依据：`arch_impact.py:1061`；`python -B -` 内存探针确认：回滚核验成功，但摘要错误或 `decided_by` 为空时，均为 `major`、②不可用、四点全部 `E_IMPACT_HOLD`。缺记录同样拒绝。

[通过] 判据2：原 P1-2 已修复。
依据：`arch_impact.py:1000`；内存探针验证 `(22,8)→(22,9)`：有前对记录时③可用、close 放行；无记录时参照 `(19,4)`、③不可用、close 被挡。两种情况下 `status`、`channel_states`、`check_hold` 一致。

[通过] 判据3：原 P2-3 已修复。
依据：`test_milestone_hold.py:110` 确实调用 `closure.main()`，断言退出 2、stderr 首行 `E_IMPACT_HOLD`；`commands.log:15` 有对应回放结果。本轮仅核对源码与历史收据。

[通过] 判据4：原 P2-4 及 W4 验收通过。
依据：`claims.py:22`、反例测试 `test_claims_init_reset_gate.py:88`。调用 `claims.main()` 的内存探针中，无确认、坏格式、前导空白、冒号后空格、尾随换行均退 2，首行正确且未触及写入；合法值退 0、原样回显。合法重建的写入端由 mock 截住。

[通过] 判据5：原 P2-5 及 W2 验收通过。
依据：`portability.py:349`。内存探针确认计数行始终在 finding 前；过期项恢复扫描、真命中照报、无命中仍退 2；坏 JSON/schema/path/reason/due/重复项均退 3。
命令：`python -B -m codist.portability check --all`。结果：退出 0，首行“清理 0 处，冻结 72 处”。错误码、fix 与文档一致性测试通过。

[通过] 判据6：W3 基线迁移与棘轮保持正确。
依据：`checklist.py:322`、棘轮测试 `test_capability_claim_binding.py:49`。实测旧 324 项不变、新增恰好 8 项且认领映射正确；日期为 `2026-11-07`；基线和 inventory 均为 332，棘轮为 0。三个注入能力逐条报 `E_DELIVERABLE_NO_REQ`；`_subcommand_present` 与 HEAD 的 AST 完全一致。

[通过] 判据7：测试调整未放松判据。
依据：`test_next_stage.py:209` 的任务夹具与真实 DRW-0015 投影逐项相等，相关两项测试通过；`test_contract_e2e.py:298` 仍严格要求退出 2、错误码及里程碑名。实查旧“前置未收口”候选为空，新冻结目标为 M5。其余调整对应语义变化、冻结摘要更新或新增验收。

[通过] 判据8：范围与受保护对象符合要求。
依据：31 个已修改/未跟踪文件均在允许路径内；`git diff --exit-code -- prd arch drawings ledger reviews reqdiscuss` 退出 0；账本 189 行。claims SHA256 完整匹配：
`875a35f4569fa0e6b762758e4111e0c92cbe62457e6e6a873f71cba22214b457`。

[通过] 判据9：收据数字吻合。
依据：`commands.log:3` 共 10 条命令、全部退出 0；`gates.log:3` 共 12 条、全部退出 0；`full-suite.log:95` 记录 `Ran 2285 tests in 306.976s`、`OK`。这些属于历史收据，本轮未复跑全套。

结论：可交付。
