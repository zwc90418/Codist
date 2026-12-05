# DRW-0003 rev17 第三轮独立评审（codex r2 的 3 P1 + 1 P2）

只读，不跑测试套件，不改文件，不用 Git。仓库根 `F:\codist`。

本轮针对 `dispatch/A1-DRW-0003/codex-r2.md` 逐条修：

- **R17-02（六种情形行为证据）**：新增 `dispatch/A1-DRW-0003/tools/test_closure_codes_behavior.py`，
  六条用例各真跑一次：缺口 confirm 退 2、冻结后新 revision 被拒、未知里程碑退 3、缺 plan 退 3、
  证据退出码不符退 2、重复 confirm 幂等退 0。T03 C-01 的 `discover -p "test_closure_*.py"` 同时跑
  这个文件与 `test_closure_reject.py`（真拒绝 + `E_REVIEW_DEBT_SHAPE` + `fix:`）；C-03 保留码表回归；
  X-01 同时引用两者。
- **R17-03（EP-04 走真实冻结门）**：EP-04 改回 `--stage full`（`drawing.py:941` 的冻结门只在 full 分支），
  C-08 在注册后幂等复跑 full；负例仍是 `tests.test_milestone_frozen`（收口→新 revision→冻结拒绝）。
  第二轮用 `--stage list` 是错的，已撤销。
- **R17-04（外部账本消费）**：移除 EP-03 与 W-14。`ledger verify --full` 是纯外部消费，`@7` 的 wiring
  无法表达外部符号归属，本地消费者出边只能造假；T07 C-03 改为 `tests.test_ledger_e2e` 的离线账本链
  收据，真实本仓账本的 `verify --full` 前后比较由 C-05 覆盖；`tests/test_ledger_e2e.py` 如实登记为
  T07 的既有回归交付物（infrastructure）。
- **R17-05**：`dispatch/DRW-0003/dry-run.md` 已追加更正：旧 62F/5E 明确包含本图 rev17 的
  `E_PLACEHOLDER_MISSING`，此前“全部外部”的归因作废；记录落地后固定输入副本重跑并逐项归因。

请判：
1. 六种情形行为测试是否真的覆盖六种行为（不是码表自证）；C-01/C-03/X-01 的引用是否一致。
2. EP-04 `--stage full` 是否真是冻结门所在入口；C-08 的“注册后幂等复跑”与负例是否足以证明
   “收口→尝试注册新 revision→冻结拒绝”；`resolution_by` 与链上属主是否一致。
3. 移除 EP-03/W-14 后，T07 C-03 的离线测试与 C-05 的真实账本比较是否覆盖了原意图；
   有没有把“外部消费”偷偷变成“本地假调用”。
4. 26 步、23 交付物、14 wiring 的结构是否仍然完整；有没有删弱断言/交付物/scope。
5. R17-05 的更正是否足够，还是必须等记录落地后的全量复跑才能放行（允许作为后置步骤）。

输出：第一行 `CONCLUSION: pass|pass-with-notes|fail`，第二行 `FINDINGS: N`，然后
`severity | id | path:line | 证据 | 为什么 | 怎么修`；无 finding 写 `FINDINGS: 0`；可加 `NOTES:`。
