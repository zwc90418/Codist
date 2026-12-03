STATUS: blocked

# DRW-0056/T02 R38 收口阻塞

| 对象 | 卡住的规则与已试 | 下一步 |
| --- | --- | --- |
| #3 `test_delta_coverage_needs_prior_evidence` | 改前在第 1901 行调用 #2 后命中孤儿 REQ 断言。第一轮修复后通过该断言，停在 #2 下游的旧 `_slice_spans` 路径。第二轮接回原函数后 #2 完整通过。#3 继续执行到第 1906 行，直接调用冻结的 #6。#6 的 ARCH 反例手工构造的 exec 缺 `upstream_materials`，材料预检在 `/input/doc_receipt/exec/upstream_materials` 返回 `E_REVIEW_RECORD_STALE`，第 5132 行期望 `/coverage/lines` 的断言因此失败。 | 由材料预检轮按 R37 的已验方案从真实 exec 重绑 ARCH 夹具，然后复跑 #6、#3 和整套文档测试。如果 #6 必须继续冻结，需由督导授权解除 #3 对 #6 的重复调用，并让 #6 继续作为独立测试运行。 |
| M6 与五组关联回归 | 按合同设置 `TEMP`、`TMP` 后，`os.link`、`os.replace` 和 junction 夹具仍遭 Windows 权限拒绝。M6 的 66 项有 3 失败，五组的 93 项有 15 失败、3 错误。在独立进程内载入改前 `doc_facts` 后复跑，两组结果计数与失败、错误名称的顺序逐项相同。 | 在支持同目录硬链接、原子替换与 junction 的 Windows 工作区按合同复跑 66 项与 93 项。 |

`propose(continue)`。保留已验证的 #2 修复，交督导裁定 #3 与 #6 的接缝。文档套件实测 38 项、4 失败、0 错误，其中冻结三项与基线逐行一致，另一个失败是 #3 调用 #6。 [调用点](../../../tests/test_doc_review_run.py#L1906) · [失败断言](../../../tests/test_doc_review_run.py#L5132) · [文档套件](../../../run/r38/03-doc.out) · [共享回归对照](../../../run/r38/07-regression-comparison.out) · [R37 夹具探针](blocked-r37.md)
