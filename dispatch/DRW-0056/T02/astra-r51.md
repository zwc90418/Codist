pass

上轮 2 条 fail-open 关闭、F1–F10 全 10/10、两种正例均通过（无误杀）、预算净减未见压行。

**P0 / P1 / P2 清单：** P0 0 项，P1 0 项，P2 0 项。

### Q1　注册门复现

用生产函数 `run_document_review` 生成 PRD 包，评审通道答卷和文件读取均由内存提供。原包为 `covered=4/4`、`inherited_count=0`，完整复核返回 `ok=True`。

| 路径 | 本轮实跑结果 |
|---|---|
| 分别篡改 `independence.note`、`summary.inherited_count`，各自重绑收据，保持宿主 exec 摘要不变，仅移除所引用的收据 | 两次 `gates` 均为 `fail`。正式入口 `review_record_gate.gate` 两次均返回 `/input/doc_receipt` 的 `block` finding。 |
| 保留证据，主报告改为 `covered_count=0`、`missing_count=4`、`brief` 为 `covered=0/4`，传回原先真实的成功复核结果 | `gates` 返回 `fail`，finding 落在 `/input/doc_receipt`，原因为“复核结果与当前报告不一致”。 |
| 生产端原样输出的报告、收据、exec 和分片均可读 | 默认注册门返回 `pass`、`findings=[]`，正式入口返回 `[]`。 |
| 当前策略允许省略收据，报告未声明 `doc_receipt`，只提供制品原文 | 默认注册门返回 `pass`、`findings=[]`，正式入口返回 `[]`。 |

R50→R51 的差分确认，捕获缺失收据后只比 `brief.startswith(prefix)` 即返回的分支已整段删除。默认入口现在实际读取收据，显式成功结果则核对当前主报告的 canonical SHA-256，随后用已验分片和重建行复算计数与 `brief`。[默认注册门](F:/codist/src/codist/review_checks.py:1015) · [收据读取失败出口](F:/codist/src/codist/review_checks.py:1453) · [报告摘要与计数校验](F:/codist/src/codist/review_checks.py:1037)

### Q2　F1–F10 拦截时点

F1–F9 均在移除 `.raw` 后实跑。每个反例的**成功签发次数和 `.raw` 读取尝试次数均为 0**。当前执行入口与历史入口都先处理签发拒绝，再调用 `read_prior_bytes`。F1、F3、F4、F9 的拦截点保持在读取前。[当前入口](F:/codist/src/codist/review_checks.py:1442) · [历史入口](F:/codist/src/codist/review_checks.py:1596)

| 判据 | 本轮反例与拦截位置 | 时点 |
|---|---|---|
| F1 ✓ | `coverage.req_refs=true` 与错误 rubric 分别落 `/coverage/req_refs`、`/input/rubric`。[schema](F:/codist/src/codist/doc_receipt_binding.py:391) · [rubric](F:/codist/src/codist/doc_receipt_binding.py:373) | 签发前 |
| F2 ✓ | 宿主 exec 摘要换为另一合法 hex64，落 `/input/doc_receipt/exec`。[摘要绑定](F:/codist/src/codist/doc_receipt_binding.py:319) | 签发前 |
| F3 ✓ | 主报告改为 `fail`、收据保留 `pass`，落 `/conclusion`。[结论一致性](F:/codist/src/codist/doc_receipt_binding.py:375) | 签发前 |
| F4 ✓ | 仅将收据 exit 的 `true` 改成整数 `1`，与 exec 的 canonical bytes 不一致，落 `/input/doc_receipt/exec`。[严格比对](F:/codist/src/codist/doc_receipt_binding.py:356) · [来源版本资格](F:/codist/src/codist/doc_receipt_binding.py:233) | 签发前 |
| F5 ✓ | 答卷路径从 rev1 改指 rev2，摘要不动，落 `/input/doc_receipt/answers/1`。[答卷路径绑定](F:/codist/src/codist/doc_receipt_binding.py:214) | 签发前 |
| F6 ✓ | 同步篡改收据与 exec 的单片正文摘要，落 `/input/doc_receipt/content_shards/0/sha256`。[分片校验](F:/codist/src/codist/doc_delta.py:364) | 签发前 |
| F7 ✓ | 两边同步把 exit 的 `ok` 改成整数 `1`，落 `/input/doc_receipt/exits/0`。另将 `attempt_count` 改为布尔值，落同名字段。[退出记录](F:/codist/src/codist/doc_receipt_binding.py:183) · [尝试次数](F:/codist/src/codist/doc_receipt_binding.py:371) | 签发前 |
| F8 ✓ | `input.materials` 增加权威集合之外的路径，落 `/input/materials`。[材料与 pins 顺序](F:/codist/src/codist/doc_receipt_binding.py:292) | 签发前 |
| F9 ✓ | 分片 `index=true` 与主报告 `covered_count=99` 分别落 `/input/doc_receipt/evidence_shards/0`、`/input/doc_receipt/covered_count`。[清单类型](F:/codist/src/codist/doc_receipt_binding.py:151) · [计数核对](F:/codist/src/codist/doc_receipt_binding.py:165) | 签发前 |
| F10 ✓ | `KeyError`、`FileNotFoundError` 返回 `missing`；`PermissionError`、字符串返回 `error`。哈希期间改写原 `bytearray`，返回值仍是通过校验的原始 `bytes`。[读取与冻结](F:/codist/src/codist/review_checks.py:806) | 读取边界 |

### Q3　预算与回归

按 R50、R51 的 Git 对象复算，`review_checks` 为 **1807→1805**。其余六个文件均 Δ0：`doc_review` **400/400**，`doc_receipt_binding` 394，`doc_delta` 399，`doc_materials` 398，`doc_snapshot` 393，`doc_facts` 396。

对 R51 生产代码和测试的改动行做了 AST 与分词检查，同一行开始的多条语句为 **0**，分号分隔语句为 **0**。注册门的一处文档串和测试中的两处注释随行为更新，均保留在原位。3b/3c、唯一构造点与唯一读点、`attempt_count`、pins 顺序、字节冻结的既有断言均保留。[3b](F:/codist/tests/test_doc_review_run.py:5652) · [3c](F:/codist/tests/test_doc_review_run.py:5688) · [唯一构造点](F:/codist/src/codist/doc_receipt_binding.py:393) · [唯一读点](F:/codist/src/codist/review_checks.py:811)

`run/r51/01`–`06`、`10`–`11` 八份证据的 SHA-256 全部与回执一致。本次未运行测试套件，未修改文件、Git 或账本。[R51 回执](F:/codist/dispatch/DRW-0056/T02/report-r51.md)

**F1 ✓ ｜ F2 ✓ ｜ F3 ✓ ｜ F4 ✓ ｜ F5 ✓ ｜ F6 ✓ ｜ F7 ✓ ｜ F8 ✓ ｜ F9 ✓ ｜ F10 ✓　10/10**