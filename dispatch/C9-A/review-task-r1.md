# C9-A 第 1 轮只读评审

请审查工作区中 `docs/capability-baseline.json` 和后述四个测试文件的 diff。请逐项对比原断言与新断言，重点找断言弱化、回归漏报、认领不当或为了通过测试而放宽门禁的情况。请只读检查 diff、源码和注册产物，避免执行测试套件。发现问题请列优先级 P0/P1/P2、文件行和可复核依据，否则给出 `pass`。

1. `tests/test_capability_claim_binding.py` 将真实清单和冻结基线的精确数量从 391 增至 393，保留零未认领和三条假能力逐条被拒的原断言。基线仅登记 C8-C 的 `codist.portability` 与 `codist.prd` 两个 `--now`，到期沿用 `closure` 和 `drawing` 两条注入开关的 `M6`。PRD rev34 的 REQ-84 明确要求入口注入判定时钟。AC-103 的证词 `tests.test_arch_drivers` 覆盖 ARCH 驱动检查，两个 CLI 注入面直接落实 REQ-84。请核对认领层级。
2. `tests/test_contract_e2e.py` 的 EP-02 保留首行精确等于 `pass` 和无 `E_PRD_HASH_MISMATCH`，将历史段与三个单独排除的旧断言换成恰好三行输出、历史段计数为 1、唯一记录为 M2 已收口的 `DRW-0007 rev3` 与注册时的 `PRD-0001 rev17`。最新 PRD revision 从副本账本取得，当前为 34。行数与记录身份同时约束额外豁免。依据是 REQ-37 / A5 D4 与 `21297fc`。
3. `tests/test_audit_fixes.py` 的 AC-138/c3 用“当前 pin 的 PRD id、revision 和 hash 对应账本注册事实，且 revision 不早于 rev2 样本”替换“当前 pin 等于最新 PRD revision”。REQ-37 允许保留历史 pin。原有断言仍要求 rev2 钉的 PRD 早于最新版，历史 hash 同时匹配账本、注册 JSON 及 machine 重算值，当前图纸的 CLI 校验仍退 0。
4. `tests/test_owner_handover.py` 按 DEC-20 在临时根按注册顺序物化全部图纸，逐字节对比仓库级 `OWNERS.json`。原有 DRW-0002 投影 32 条断言保留。幂等检查比较重写后的字节与先前保存的字节，避免原断言在两边都读到重写后的同一路径。
