# DRW-0003 rev17 第五轮独立评审（codex r4 的 2 P1 + 1 P2）

只读，不跑测试套件，不改文件，不用 Git。仓库根 `F:\codist`。

本轮针对 `dispatch/A1-DRW-0003/codex-r4.md`：

- **R17-08** W-11 的 `from` 从 `closure#main` 改为 `entrypoint:EP-04`（drawing 注册入口的
  `run_attached_checks` 挂载点），e2e 改 full；负例改为 `tests.test_prd_revision_closed`，
  码 `E_PRD_HASH_MISMATCH`（未收口图仍报，已收口图历史 pin 不追溯）。
- **R17-09** W-13 的 `from` 改为 `entrypoint:EP-04`，与 `drawing.py:78` 的 CHECK_MODULES 真实挂载点一致；
  `resolution_by` 随链调整（EP-04 只列 T06）。
- **R17-07** C-03 文案分开“HEAD 哈希不符但可恢复”和“HEAD 序号越界拒绝”；D-03 只声明
  `test_ledger_e2e` 真实覆盖的轮转/篡改，缺段/HEAD 场景归 D-04（`test_ledger_recover`）。
  EP-01 的 `resolution_by` 去掉不再在链上的 T06。

请判：
1. W-11/W-13 是否接到真实挂载点；负例与 `error_code` 是否对得上；还有没有 `closure#main` 的假边。
2. C-03/D-03/D-04 的覆盖声明是否与命令和测试实际断言一致（可恢复 vs 拒绝）。
3. 26 步、24 交付物、13 wiring 的结构是否完整；`resolution_by` 与链上属主是否一致；
   有没有删弱断言/交付物/scope。
4. 如果只剩 R17-05 的全量复跑（评审记录落地后的后置步骤），请明确放行/条件放行。

输出：第一行 `CONCLUSION: pass|pass-with-notes|fail`，第二行 `FINDINGS: N`，然后
`severity | id | path:line | 证据 | 为什么 | 怎么修`；无 finding 写 `FINDINGS: 0`；可加 `NOTES:`。
