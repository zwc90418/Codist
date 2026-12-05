fail

R47 修好了跨版 ARCH 误取 rev2、零证据分片、布尔展示行和三条负例的拒因绑定，但**没有证明 `REQ-01` 已继承**。另外，无版本跨图依赖出现了一个新回归。签发器也仍能给元数据已经自相矛盾的包签发 `SealedBytes`，历史入口在缺 `.raw` 时随即返回 `missing_snapshot`。

工作树的 `src/codist`、`tests` 与 `9626742d` 一致。我核对了指定 diff 和 `run/r47/01`–`06`、`10`–`16`，另用纯内存输入调用了签发器、选版函数和读取函数。53 / 66 / 93 是已有运行记录。本次未运行测试套件，未修改文件、Git 或账本。

### P0

无。

### P1

1. **跨版 ARCH 只实现了“只派 `REQ-02`”，没有产出 `REQ-01` 的继承证据。** rev1 引用 `{01}`、rev3 引用 `{01,02}` 时，ARCH 用对称差生成 scope，得到 `{02}`。继承循环只遍历这个 scope，`01` 根本没有机会写入 `inherited`。当前用例断言了 scope、`delta_current` 和实际派发键，三者全对也可以没有 `01` 的来源。应保留差量派发，同时让未变项进入继承核算，并断言最终收据里 `REQ-01` 的 `source`、来源 rev1 和摘要。[doc_facts.py:345](F:/codist/src/codist/doc_facts.py:345) · [review_checks.py:1705](F:/codist/src/codist/review_checks.py:1705) · [test_doc_review_run.py:7538](F:/codist/tests/test_doc_review_run.py:7538)

2. **R47 新增的无版本跨图选版会跳过已登记的声明版本。** 令注册投影只有 rev2，已验事件里有 rev1 的 `drawing.validated`，声明 pin 指向 rev1。内存复核中，同一会话显式指定 rev1 得到 `[1]`，无版本引用加同一声明却得到 `[2]`，两者均无 finding。原因是无版本分支只查投影成员资格，显式分支才补查事件。合法历史 pin 因此会被换掉，随后可能被报为 pins 不符。应让两条分支共用“投影或已验事件已登记”的判定，仅在确证声明版本不存在后选最新版。[doc_receipt_binding.py:137](F:/codist/src/codist/doc_receipt_binding.py:137) · [doc_snapshot.py:134](F:/codist/src/codist/doc_snapshot.py:134)

3. **`bytearray` 的校验对象与返回对象可以不同。** `read_prior_bytes` 在算哈希时做第一次 `bytes(raw)`，返回时又复制一次。我在哈希完成后模拟共享缓冲区的一次等长改写，函数返回 `ok`，返回值的 SHA 却不等于 `sealed.sha256`。应在 reader 返回后立即冻结一次，长度、哈希和返回值都使用同一份 `bytes`。[review_checks.py:897](F:/codist/src/codist/review_checks.py:897)

4. **历史 delta 能先给自引用的 `prior_source` 签发。** 令 rev3 的收据与受信 exec 都声明 `prior_source.artifact_rev=3`。两份声明相等，签发器放行；版本必须小于 3 的检查排在 `.raw` 读取之后。内存反例取得了 `SealedBytes`，缺快照时读取返回 `missing`，历史入口会在检查自引用前返回。应把来源版本、已注册成员资格和两个摘要的形状前移，分别定位到 `/input/prior/prior_source/<字段>`。[doc_receipt_binding.py:364](F:/codist/src/codist/doc_receipt_binding.py:364) · [review_checks.py:1609](F:/codist/src/codist/review_checks.py:1609) · [review_checks.py:1650](F:/codist/src/codist/review_checks.py:1650)

5. **正文分片有不读原文即可判定的矛盾。** 单片恰好覆盖 `[0, bytes_len)` 时，其 SHA 必须等于制品 SHA。历史调用未直传 raw 时，把收据和 exec 的该片 SHA 同改为另一个合法摘要，仍能签发。另一个独立反例是 `start_line=7, end_line=1`，也取得了凭据。应在签发前核整件片摘要及声明行区间，将拒因落到 `/input/doc_receipt/content_shards/0/sha256` 或对应行字段。[doc_receipt_binding.py:100](F:/codist/src/codist/doc_receipt_binding.py:100) · [doc_receipt_binding.py:374](F:/codist/src/codist/doc_receipt_binding.py:374)

6. **证据分片只核了部分清单字段。** 一片包的路径仍为 `shard-001`，只把该行 `index` 改成 `9`，可以签发。把证据 JSON 的 `bytes_len` 改成 `0` 也可以签发。再单独把主报告 `covered_count` 从收据 summary 的 `0` 改成 `99`，同样放行。前两项无需打开分片，后一项甚至无需重绑收据。应逐项核 `shard_id/index/total`、非空 JSON 长度与计数关系，再交叉核对清单、summary 和主报告引用，返回首个矛盾字段的路径。[doc_review.py:128](F:/codist/src/codist/doc_review.py:128) · [doc_review.py:260](F:/codist/src/codist/doc_review.py:260) · [doc_receipt_binding.py:167](F:/codist/src/codist/doc_receipt_binding.py:167)

7. **答卷及执行证明没有严格绑定到同一对象。** 三个独立内存反例均能签发：rev3 的答卷路径改指 rev2 的证据目录并保留正确文件名；主报告 `reviewer.channel.shard_index` 从 `1` 改成 `true`；受信 exec 的 `exits[0].ok` 改成整数 `1`，收据仍是布尔 `true`。前者只核通用目录形状和文件名，后两者命中 Python 容器宽松相等。应从当前制品生成完整答卷地址，并对 exec、收据和主报告证明作类型严格的逐字段比较，返回实际冲突的路径。[doc_receipt_binding.py:228](F:/codist/src/codist/doc_receipt_binding.py:228) · [doc_receipt_binding.py:236](F:/codist/src/codist/doc_receipt_binding.py:236) · [doc_receipt_binding.py:364](F:/codist/src/codist/doc_receipt_binding.py:364)

8. **主报告自身和收据之间的矛盾仍能越过签发。** 将 `coverage.req_refs` 改为 `true`，历史签发仍成功，数组形状要到读后才查。当前执行入口另有反例：报告结论改为 `fail`、收据保持 `pass`，仍能签发并进入快照读取；读后结论检查又只在主报告声称通过时执行。主报告 `input.rubric` 与收据版本不同也能签发。应在两个签发入口共用报告形状和跨文档一致性检查，分别指向 `/coverage/req_refs`、`/conclusion`、`/input/rubric`。[doc_receipt_binding.py:381](F:/codist/src/codist/doc_receipt_binding.py:381) · [review_checks.py:1457](F:/codist/src/codist/review_checks.py:1457) · [review_checks.py:1572](F:/codist/src/codist/review_checks.py:1572)

9. **显式传入但不可解析的历史里程碑原文会走“没有原文”的分支。** `prior_artifact_raw` 已给出，`receipt_machine` 返回 `None` 时，代码仍用 `plan=None` 查确认事件，再用事件块提供 pins。若收据和 exec 与这些不可解析字节的长度、SHA 一致，已知的解析失败就能越过签发。缺 `.raw` 时被归入 `missing_snapshot`；若读回相同的非 UTF-8 字节，还会在裸 `decode` 处抛异常。应在显式原文解析失败时立即返回 `/input/prior/artifact`，仅在调用方未提供原文时使用事件分支。[review_checks.py:1375](F:/codist/src/codist/review_checks.py:1375) · [review_checks.py:1397](F:/codist/src/codist/review_checks.py:1397) · [review_checks.py:1615](F:/codist/src/codist/review_checks.py:1615)

10. **R47 改动行仍有合同禁止的一行多语句。** 历史直接前驱不可核时，`if`、追加 findings、`return` 仍在同一物理行。与上一版相比，此行只替换了变量名，同行布局早已存在。R47 的 AST 用例只扫描 `_replay_upstream_lines`，因此不能支持模块级结论。应将这个本轮触及的分支展开，并让检查覆盖两个预算模块的改动行。实测行数确为 395/400 和 1811/1817，展开该分支仍在预算内；R47 生产代码增量未见删除解释性注释或文档串来腾行。[review_checks.py:1648](F:/codist/src/codist/review_checks.py:1648) · [test_doc_review_run.py:7805](F:/codist/tests/test_doc_review_run.py:7805) · [06-budgets.out](F:/codist/run/r47/06-budgets.out)

### P2

1. **非执行会话重建仍会把材料错误报到展示行。** 保持 `upstream_lines` 完全正确，只替换主报告 `materials` 中一个上游 SHA，且不传可选的 `expected_materials`。`full_mats` 比较失败后，finding 指向 `/input/doc_receipt/upstream_lines`。此外，上游 `verified_snapshot` 返回错误时，`_binding_materials` 仅保留首条 message，丢掉其 path。应保留材料读取错误的原路径，并把映射差异定位到 `/input/materials/<材料路径>`。[review_checks.py:1336](F:/codist/src/codist/review_checks.py:1336) · [review_checks.py:1371](F:/codist/src/codist/review_checks.py:1371)

### 原七条与前轮不变量核对

| 项目 | 复审结果 |
|---|---|
| 跨版 ARCH | 前版取值已集中。`_load_mid_node`、`_replay_upstream_lines`、`_verify_prior_node`、`_check_prior_inputs`、`document_receipt_inputs` 共五个调用方、六个调用点。历史签发与读后重算复用同一 `prev_rev/prev_block`，相关路径未见 `rev - 1`。显式继承仍缺，见 P1-1。[前版选择](F:/codist/src/codist/review_checks.py:986) · [历史共用点](F:/codist/src/codist/review_checks.py:1598) |
| 零片证据 | **关闭。** 即使空列表摘要正确，`count < 1` 仍在构造凭据前拒绝。用例同时锁定零签发、零 `.raw` 读取、零派发和 `missing_snapshot=False`。[签发检查](F:/codist/src/codist/doc_receipt_binding.py:163) · [反例](F:/codist/tests/test_doc_review_run.py:7620) |
| 布尔展示行 | **关闭。** 会话和仅摘录两个分支共用 `check_upstream_lines`。`true`、`"1"`、`1.0` 均在整数检查处被拒，重复、倒序和非正数也被拒。[纯校验](F:/codist/src/codist/doc_receipt_binding.py:248) · [两个调用点](F:/codist/src/codist/review_checks.py:1338) |
| 三条负例 | **关闭。** 夹具重绑 exec、宿主摘要和 `attempt_count`。坏正文 SHA、缺第 2 片执行、成功退出却标失败分别断言单元素 finding 路径 `/input/doc_receipt/content_shards`、`/input/doc_receipt/answers/2`、`/input/doc_receipt/exits/0`。[重绑](F:/codist/tests/test_doc_review_run.py:2048) · [前两项](F:/codist/tests/test_doc_review_run.py:2075) · [第三项](F:/codist/tests/test_doc_review_run.py:2123) |
| 历史里程碑复用 | **合法原文路径关闭。** 计划投影与事件、两边 pins 均核对后，保留原文块和 SHA。计数用例覆盖显式 `prior_artifact_raw`，锁定原文解析一次、签发一次、重放一次。[实现](F:/codist/src/codist/review_checks.py:1392) · [计数断言](F:/codist/tests/test_doc_review_run.py:7456) |
| 跨图 `StoreError` | 两条分支实际抛出的异常均保留 `exc.path` 和 `exc.detail`，原 `except: pass` 已移除。投影缺项时仍可在异常产生前静默改选，见 P1-2。[异常边界](F:/codist/src/codist/doc_receipt_binding.py:148) |
| 一行多语句 | R45 指定的那一行已展开。`review_checks` 模块级结论仍不成立，见 P1-10。[原问题位置](F:/codist/src/codist/review_checks.py:1331) |

其余 Q2 核对中，生产代码只有一个 `SealedBytes` 构造点和一个规范 `.raw` reader 调用点。签发器仍校验 pins 顺序、严格递增的正整数展示行、各证据分片的规范路径/摘要/长度，以及 `attempt_count == len(exits)`。3b/3c 仍分别断言执行入口的唯一 finding，非执行重建仍禁止签发、禁止读取 `.raw` 并逐项检查缺项。上述唯一入口成立，但入口内部的字节一致性和分片字段完整性分别受 P1-3、P1-6 影响。[唯一构造点](F:/codist/src/codist/doc_receipt_binding.py:394) · [唯一读点](F:/codist/src/codist/review_checks.py:894) · [3b](F:/codist/tests/test_doc_review_run.py:5622) · [3c](F:/codist/tests/test_doc_review_run.py:5658)

**计数：P0 0 / P1 10 / P2 1**