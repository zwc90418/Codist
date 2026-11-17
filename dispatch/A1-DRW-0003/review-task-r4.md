# DRW-0003 rev17 第四轮独立评审（codex r3 的 3 P1 + 1 P2）

只读，不跑测试套件，不改文件，不用 Git。仓库根 `F:\codist`。

本轮针对 `dispatch/A1-DRW-0003/codex-r3.md` 逐条修：

- **R17-02（各拒绝情形输出 fix）**：`test_closure_codes_behavior.py` 的五种拒绝用例都加了实际输出断言：
  缺口/证据缺口断言 stdout 含 `fix`；冻结走真实 `drawing.main` full，断言 stderr/stdout 含
  `E_MILESTONE_NOT_READY` 与 `fix`；未知里程碑/缺 plan 断言 stderr 含码与 `fix`；重复 confirm 保持幂等成功。
  C-03 文案限定为“码表与 `docs/DRAWING-CODES.md` 一致性”，六种行为归 C-01。
- **R17-03A**：W-09 的 e2e 从 `--stage list` 改为 `--stage full`（注册后幂等），与 EP-04/C-08 一致。
- **R17-03B**：删除 W-15。`drawing._milestone_frozen` 在 `drawing.py` 内直接扫描传入事件，不调用
  `prd_revision#closed_milestones`；冻结门只保留 W-09（EP-04 → `drawing#frozen_guard`），
  EP-04 不再声明 `resolution_by`。负例仍是 `tests.test_milestone_frozen`（收口→新 revision→拒绝，
  无新产物/无新事件）。
- **R17-07**：T07 C-03 的命令加入 `tests.test_ledger_recover`（缺段/HEAD 不一致/篡改），
  与 `tests.test_ledger_e2e` 一起跑；`tests/test_ledger_recover.py` 如实登记为 T07 的既有回归交付物。

请判：
1. 五种拒绝的实际输出 `fix` 断言是否真的覆盖（不是只看码表/只看函数返回）。
2. W-09 的 `full` e2e、EP-04、C-08 是否统一在真实注册/冻结门入口；删除 W-15 后是否还有假边。
3. C-03 的 `test_ledger_e2e + test_ledger_recover` 是否覆盖交付物描述的篡改/缺段/HEAD 不一致。
4. 26 步、24 交付物、13 wiring 的结构是否完整；有没有删弱断言/交付物/scope。
5. 如果还有问题，请只报 drawing 本身能修的；R17-05 的全量复跑允许作为评审记录落地后的后置步骤。

输出：第一行 `CONCLUSION: pass|pass-with-notes|fail`，第二行 `FINDINGS: N`，然后
`severity | id | path:line | 证据 | 为什么 | 怎么修`；无 finding 写 `FINDINGS: 0`；可加 `NOTES:`。
