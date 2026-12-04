fail

**P0 0 项，P1 2 项，P2 0 项。F1–F10 成立 10/10，上轮 4 条关闭 3 条。** 未关闭的是派生字段的注册判定。三个指定篡改在完整重放时都返回 `ok=False`，但默认注册入口和复用旧复核结果的入口各有一条可复现的放行路径。

### P1 清单

1. **默认注册入口在引用的收据缺失时仍可放行。** 从真实覆盖 4/4、继承数为 0 的 PRD 对照包出发，分别篡改 `independence.note` 和 `summary.inherited_count`，重绑收据并保持宿主 exec 摘要不变。让注册入口读得到制品、读不到所引用的收据，两例均得到 `registration.verdict="pass"`、`findings=[]`。该分支遇到 `FileNotFoundError` 后只比对 `brief` 前缀便返回。正式注册调用也使用这组默认参数。应在报告已声明 `doc_receipt` 而该收据不可读时返回 `/input/doc_receipt` finding，或消费与当前报告绑定的成功复核结果。[review_checks.py:1020](F:/codist/src/codist/review_checks.py:1020) · [review_record_gate.py:187](F:/codist/src/codist/review_record_gate.py:187)

2. **显式传入的成功复核结果可被改过的主报告复用。** 先对干净的 4/4 报告取得 `ok=True`，再把主报告引用的计数改成 `covered_count=0, missing_count=4`，同步把 `brief` 改成 `covered=0/4`。收据、exec 和盘上证据均保持原样。重新复核在 `/input/doc_receipt/covered_count` 拒绝，但向 `gates` 传入原先真实的成功结果却得到 `pass`。注册门核对了收据字节，随后用改过的主报告计数复算 `brief`。应把成功结果绑定到实际复核过的主报告摘要，并从已验收据或重建行取得计数。[review_checks.py:1042](F:/codist/src/codist/review_checks.py:1042) · [review_checks.py:1048](F:/codist/src/codist/review_checks.py:1048)

### Q1 · 上轮四条

**F4、F8、预算文件中的合并赋值已关闭。** F4 在当前执行入口捕获到的 `HostBinding.prev_revs` 实值为 `(1,)`。F8 的对照尤其明确：同样缺 `.raw`，保留权威 `[11]` 得到 `missing_snapshot`；只把它换为 `[1..11]` 并重绑收据，立即得到 `rejected`。`derive_lines` 参数已删除，历史路径通过 `expected_upstream_excerpts` 调用生产端的 `upstream_material_excerpts`。历史缺快照进入继承分流时，实测 `inherited={}`，四个 scope 内未变项均列入缺口。[review_checks.py:1444](F:/codist/src/codist/review_checks.py:1444) · [doc_materials.py:375](F:/codist/src/codist/doc_materials.py:375) · [review_checks.py:1707](F:/codist/src/codist/review_checks.py:1707)

**派生字段项未关闭。** 下表每行只改一个指定字段。三次完整重放均签发一次、读取 `.raw` 一次，再落到具体字段。

| 篡改 | 完整重放 `ok=False` 的路径 | 注册可读完整证据 | 注册收到本次失败复核 | 默认注册读不到收据 |
|---|---|---|---|---|
| `brief` 改为 `covered=0/4` | `/brief` | fail | fail | fail |
| `independence.note` 改为“作者与评审相同” | `/input/doc_receipt/independence/note` | fail | fail | **pass** |
| `summary.inherited_count` 改为 `1` | `/input/doc_receipt/summary/inherited_count` | fail | fail | **pass** |

### Q3 · 预算与回归

按 R49 `4c06d3d9` 与 R50 `a2c3e157` 的 Git 对象逐文件计算物理行，七个文件**全部净减或持平，合计减少 8 行**。

| 文件 | R49 → R50 | 文件 | R49 → R50 |
|---|---:|---|---:|
| `doc_receipt_binding` | 399 → 394 | `review_checks` | 1810 → 1807 |
| `doc_delta` | 399 → 399 | `doc_review` | 400 → 400 |
| `doc_materials` | 398 → 398 | `doc_facts` | 396 → 396 |
| `doc_snapshot` | 393 → 393 | | |

原先两处赋值已展开。对 R50 改动行做 AST 检查，同一物理行起始的多个语句为 **0**；逐项比较注释和文档串，原有内容删除数也为 **0**。预算文件有多行调用改成单行调用。测试新增行中仍有一行并列调用两次 `_register_prd`，属于单个元组赋值，未给七个预算文件节省行数。[doc_receipt_binding.py:142](F:/codist/src/codist/doc_receipt_binding.py:142) · [test_doc_review_run.py:8307](F:/codist/tests/test_doc_review_run.py:8307)

R50 对 `tests` 的差异为新增 237 行、删除 0 行。独立反例未发现 F6、F9、F10 回退。另核对了所列十份既有证据的文件摘要，九份与回执一致；`11-red-p12.out` 的实际 SHA-256 末尾为 `917b4`，回执漏了最后的 `4`。该文件尾部确为 `FAILED (failures=3)`，本次 F8 结论来自独立内存复现。全程未运行测试套件，未修改文件、Git 或账本。[report-r50.md:41](F:/codist/dispatch/DRW-0056/T02/report-r50.md:41)

### Q2 · F1–F10 打勾表

下表的 **0/0** 表示移除 `.raw` 后，实测成功签发次数和尝试读取 `.raw` 次数均为零。

| 判据 | 结果 | 独立反例与拦截时点 | 实现位置 |
|---|---|---|---|
| F1 | ✓ | `coverage.req_refs=true`、错误 rubric 分别落到 `/coverage/req_refs`、`/input/rubric`。签发前 0/0。 | [doc_receipt_binding.py:373](F:/codist/src/codist/doc_receipt_binding.py:373) · [doc_receipt_binding.py:391](F:/codist/src/codist/doc_receipt_binding.py:391) |
| F2 | ✓ | 将宿主 exec 摘要换成另一合法 hex64，拒于 `/input/doc_receipt/exec`。签发前 0/0。 | [doc_receipt_binding.py:319](F:/codist/src/codist/doc_receipt_binding.py:319) |
| F3 | ✓ | 主报告改 `fail`、收据保留 `pass`，拒于 `/conclusion`，0/0。向历史里程碑显式传入 `b'\xff'`，材料阶段即拒于 `/input/prior/artifact`。 | [doc_receipt_binding.py:375](F:/codist/src/codist/doc_receipt_binding.py:375) · [review_checks.py:1343](F:/codist/src/codist/review_checks.py:1343) |
| F4 | ✓ | 当前 rev3、已注册 `{1}`、receipt 与 exec 一致声明来源 rev2。拒于 `/input/doc_receipt/prior_source/artifact_rev`，签发前 0/0。 | [review_checks.py:1439](F:/codist/src/codist/review_checks.py:1439) · [doc_receipt_binding.py:233](F:/codist/src/codist/doc_receipt_binding.py:233) |
| F5 | ✓ | 将 rev1 的答卷路径换入 rev2 证据目录，摘要不变，拒于 `/input/doc_receipt/answers/1`。签发前 0/0。 | [doc_receipt_binding.py:214](F:/codist/src/codist/doc_receipt_binding.py:214) |
| F6 | ✓ | 同步改动 receipt 和 exec 的单片整件摘要，或将行区间改为 `5..2`，分别拒于分片的 `/sha256`、`/start_line`。签发前 0/0。 | [doc_delta.py:364](F:/codist/src/codist/doc_delta.py:364) |
| F7 | ✓ | 两份退出记录同时把布尔 `true` 改成整数 `1`，拒于 `/input/doc_receipt/exits/0`。签发前 0/0。 | [doc_receipt_binding.py:183](F:/codist/src/codist/doc_receipt_binding.py:183) |
| F8 | ✓ | 历史里程碑的 PRD 摘录 `[11] → [1..11]`，重绑后拒于 `/input/doc_receipt/upstream_lines/prd/PRD-0001.rev1.json`，0/0。另使历史 scope 无法确证，得到 `/input/prior/upstream_lines`。 | [review_checks.py:1367](F:/codist/src/codist/review_checks.py:1367) · [doc_receipt_binding.py:257](F:/codist/src/codist/doc_receipt_binding.py:257) |
| F9 | ✓ | 分片 `index=true` 与主报告 `covered_count=99` 分别拒于 `/input/doc_receipt/evidence_shards/0`、`/input/doc_receipt/covered_count`。签发前 0/0。 | [doc_receipt_binding.py:151](F:/codist/src/codist/doc_receipt_binding.py:151) · [doc_receipt_binding.py:165](F:/codist/src/codist/doc_receipt_binding.py:165) |
| F10 | ✓ | 在哈希完成时改写原 `bytearray`，返回值仍为参与哈希的原字节。`KeyError`、`FileNotFoundError` 得 `missing`，`PermissionError` 和字符串得 `error`。均在读取边界判定。 | [review_checks.py:806](F:/codist/src/codist/review_checks.py:806) |

**F1 ✓ · F2 ✓ · F3 ✓ · F4 ✓ · F5 ✓ · F6 ✓ · F7 ✓ · F8 ✓ · F9 ✓ · F10 ✓　10/10**