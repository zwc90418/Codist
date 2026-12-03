STATUS: blocked

# DRW-0056/T02 R37 收口阻塞

| 对象 | 卡住的规则与已试 | 下一步 |
| --- | --- | --- |
| #3 `test_delta_coverage_needs_prior_evidence` | 发布归并链后，缺链、完整链、祖先篡改用例都越过了原首红。第 1901 行仍直接调用冻结的 #2，并在同一个 `to_state.provable` 断言失败。既要 #2 在这个断言保持红，又要 #3 无条件调用 #2 后通过，两个判据不能同时满足。[调用点](../../../tests/test_doc_review_run.py#L1901) · [断言](../../../tests/test_doc_review_run.py#L2632) | 在 R38 修复 #2 后重跑 #3，或由督导另行授权把两项隔离，保留 #2 的独立测试及其所有断言。 |
| #6 `test_delta_prior_replay_requires_historical_facts` | 历史来源重放、来源替换负例和摘要计数均越过原首红。最终 ARCH 反例手造的 exec 缺 `upstream_materials`，`verify_document_receipt` 在材料预检按契约返回 stale，未进入 `/coverage/lines` 核对。内存探针沿用真实 exec 模板、只更新 `exits` 并重绑 SHA 和长度，实测同一篡改按 `/coverage/lines` 拒绝。正式夹具超出本班获准的私有入口接线范围。[夹具](../../../tests/test_doc_review_run.py#L5101) · [材料预检](../../../src/codist/review_checks.py#L1501) · [探针](../../../run/r37/07-digest-and-arch-probe.out) | 授权后按已验证的模板重绑该夹具，保留原断言及材料预检，再跑 #6 全方法。相邻的 PRD 缺 rubric 反例同样手造旧形状 exec，重绑时一并核实它能到达目标校验。 |
| M6 及五组关联回归 | Windows 硬链接发布和 junction 夹具遇到 WinError 5 或 `mklink /J` 退出 1。按合同设置 `TEMP`、`TMP` 后复跑，M6 为 3 失败，五组为 15 失败、3 错误。内存恢复本班改动前代码复跑，失败和错误名称、顺序完全一致。[基线对照](../../../run/r37/10-regression-comparison.out) | 在允许同目录硬链接及 junction 的 Windows 工作区按合同复跑 66 项与 93 项。 |

`propose(continue)`：保留已验证的前驱链改动，交督导裁定两处测试接缝，并补跑受环境限制的回归。当前文档套件为 38 项、5 失败、0 错误，冻结三项的名称、顺序和失败断言均与改动前一致。[完整输出](../../../run/r37/03-doc.out) · [冻结对照](../../../run/r37/11-frozen-comparison.out)
