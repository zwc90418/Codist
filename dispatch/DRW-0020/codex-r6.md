[P2] [§5.3 第217行](F:/codist/drawings/DRW-0020.md:217) — r5 第一条尚未完全修完：接口表、T04/D-01、`authority_of` 和 W-15 已同步，但正文仍称 `Receipt.test_c4` 断言空/坏收据被 `check_receipt` 拒，与 T04/C-02 要求直接验证提交收据判定相冲突 — 改为直接验证 `require_receipt_for_submit(submission, requested)`：无收据/不符拒绝、合法放行；同步生成器第1464行。

r5 第二条已修完：W-11 与 T04/D-02、生成器均使用 `test_config_digest_not_string_rejected`。未发现其他可改在图纸里的 P0/P1/P2。

现存 `_c16.json` 确实只有 `E_PLACEHOLDER_MISSING`。源码表明它**不会短路 list 的后续检查**：`check_impact_gate` 追加 finding 后继续检查复验债务，调用方继续检查追溯、自证、引用等。

但不能据此保证完整注册只剩这一项：`list` 不检查 confirmation，也不执行完整注册门；`full` 在已有 block 时会提前返回，跳过 `register_check`。补占位或评审记录后仍须复核。此次指定命令返回 `No installed Python found!`，因此“当前唯一机器 block”只能依据已有收据，未获本轮实跑确认。

VERDICT: changes-requested