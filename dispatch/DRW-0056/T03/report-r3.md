STATUS: done

# DRW-0056/T03 r3 修复回执

本轮完成 carbon-r1 的 P1-3 至 P1-7、P2-1 和 P2-2。C-1 至 C-8 全部通过。5 个新增反例和 5 条迁移用例均通过。逐次临时放宽判据的 11 次运行全部命中预期断言失败，测试执行错误为 0。放宽仅在测试进程内生效。[变异脚本](../../../run/t03-r3/mutations.py) · [变异总表](../../../run/t03-r3/mutations.out)

## 注册与失败记录

- **P1-3 · 权威重建失败阻断注册。** `review_inputs.py:148` 传回失败结果。 `review_checks.py:1018` 在复核前检查它，注册 findings 保留原 code、path 和 message。用已可通过注册的读回收据注入 `E_REVIEW_RECORD_STALE /input/prior`，断言注册拒绝且重放和凭据签发均未调用。临时忽略重建结果后原用例得到 `pass` 并变红。 [用例 test_doc_review_run.py:363](../../../tests/test_doc_review_run.py#L363) · [红测](../../../run/t03-r3/p1-3-ignore-failed-rebuild.out)
- **P1-4 · 前版按自己的注册时点执行原生会话判据。** `review_inputs.py:77` 从已验注册事件取前版时点，`review_inputs.py:119` 经 `prior_claim` 和单侧字段归并传递 `require_native`，`review_checks.py:1592` 在 `_load_binding` 前写入前版 `HostBinding`。反例重绑前版收据与执行摘要，分别移除成功行的 `receipt_hash`、使用 `custom-cli` 加 `declared`，两种都在 `/input/doc_receipt/exits/0` 拒绝，零读取凭据、零继承。原生前版与生效前旧凭据作为正例。临时关闭前版原生判据后，两种反例的 `receipt_verified` 都变为 `True` 并触发断言失败。 [用例 test_doc_review_run.py:391](../../../tests/test_doc_review_run.py#L391) · [红测](../../../run/t03-r3/p1-4-drop-prior-native-check.out)
- **P1-5 · 两类版本化 scope 各验形状。** `review_inputs.py:28` 校验宿主绑定和候选的 kind、id、rev、sha256，rev 必须满足 `type is int` 且大于 0。 `review_inputs.py:38` 按各自契约校验生效 scope 和宿主 scope，后者还校验作者字段与可选的执行摘要。反例覆盖 `true`、`"1"`、0、四个身份字段逐一缺失、有额外字段的生效 scope，以及非法执行摘要。放宽生效 scope 后，畸形记录错误确定了生效点。放宽 rev 类型后，布尔版本在宿主和候选两侧都能错误绑定。 [用例 test_doc_review_run.py:465](../../../tests/test_doc_review_run.py#L465) · [生效 scope 红测](../../../run/t03-r3/p1-5-relax-policy-shape.out) · [布尔版本红测](../../../run/t03-r3/p1-5-allow-bool-version.out)
- **P1-6 · 候选复读失败仍发布首败。** `review_record_gate.py:87` 将复读异常转为 `E_REVIEW_RECORD_STALE /artifact`，`review.py:852` 先发布失败记录再返回非零。夹具让首组退出 7、第二组退出 0 并给出合格答卷，在第二组回传前移除候选。断言首败报告的退出码和请求摘要、整次失败记录的 stale finding，以及正式报告路径。临时放任异常逃出时，首败报告数为 0，断言变红。 [用例 test_doc_review_run.py:489](../../../tests/test_doc_review_run.py#L489) · [红测](../../../run/t03-r3/p1-6-let-reread-exception-escape.out)
- **P2-1 · 尝试失败与整次失败分别记录。** `review_inputs.py:172` 仅发布 `ok=False` 的尝试失败，finding 绑定该尝试的分片与原因。整次失败带全局 findings，`attempt=null`。反例用真实分片执行接缝产出分片 1 成功、分片 2 失答。临时恢复给成功尝试出失败报告的逻辑后，结果含分片 1 的成功行，断言变红。 [用例 test_doc_review_run.py:515](../../../tests/test_doc_review_run.py#L515) · [红测](../../../run/t03-r3/p2-1-mark-successful-attempts-failed.out)
- **P2-2 · 恢复 baseline 断言的意图说明。** `test_review_model.py:234` 说明已注册且字节未变的 rev1 仍是首版，缺少 delta 前驱，因此保持 baseline。该项只改注释，C-3 覆盖原断言。 [注释](../../../tests/test_review_model.py#L234) · [C-3 日志](../../../run/t03-r3/c3.out)

## P1-7 · 五条迁移逐项核验

`test_review_channel.py:53` 按各自临时根内的相对路径和有效 `--at` 调用正式入口。 `test_review_channel.py:181` 核对 `E_FIELD_MISSING /shards/1` 及 `readonly_policy_unverified`，同一 findings 必须出现在对应失败记录中，同时核对候选路径、摘要、时间和失败结论。各条原有探针、账本事件及 code 路径断言继续执行。五条分别运行变异测试，临时允许 fake 拒绝结果继续发布正式报告，每条都因发现新增正式报告而变红。 [逐条绿测](../../../run/t03-r3/g4.out)

| 迁移 | 用例和对应反例 | 红测 |
|---|---|---|
| 3 | `test_review_channel.py:341`，c1 探针失败，选中 c2 fake，保留探针摘要断言 | [1 个失败](../../../run/t03-r3/p1-7-case-3-publish-fake.out) |
| 4 | `test_review_channel.py:372`，c1 探针通过但 fake 不能执行，账本仍只有种子事件 | [1 个失败](../../../run/t03-r3/p1-7-case-4-publish-fake.out) |
| 5 | `test_review_channel.py:603`，legacy 和 grouped 分别覆盖 reuse 缺失与漂移，每次核对新失败记录 | [4 个子用例失败](../../../run/t03-r3/p1-7-case-5-publish-fake.out) |
| 6 | `test_review_channel.py:696`，drawing 使用与原探针相配的 fake 组，保留 code 正例、摘要对比和后续拒绝断言 | [1 个失败](../../../run/t03-r3/p1-7-case-6-publish-fake.out) |
| 8 | `test_m8_review_formal_guard.py:60`，legacy 与 grouped 各自通过合法组的探针，正式文档执行明确拒绝 fake | [2 个子用例失败](../../../run/t03-r3/p1-7-case-8-publish-fake.out) |

## 验收记录

以下 Python 命令使用派工指定的解释器和 `-X utf8`。日志末行记录退出码。 [SHA-256 清单](../../../run/t03-r3/SHA256SUMS)

| 门禁 | 命令 | 结果 |
|---|---|---|
| C-1 | `-m unittest tests.test_doc_review_run` | 74 项通过，exit 0 · [日志](../../../run/t03-r3/c1.out) |
| C-2 | `-m unittest tests.test_m6_review tests.test_m8_review_formal_guard` | 69 项通过，exit 0 · [日志](../../../run/t03-r3/c2.out) |
| C-3 | `-m unittest tests.test_review_channel tests.test_review_run_path tests.test_milestones tests.test_review_model tests.test_milestones_confirm` | 93 项通过，exit 0 · [日志](../../../run/t03-r3/c3.out) |
| C-4 | `-m unittest -v -k test_r3_ tests.test_doc_review_run`，另运行 `run/t03-r3/mutations.py` | 5 个新用例通过，六次对应放宽均变红，两个命令均 exit 0 · [绿测](../../../run/t03-r3/c4.out) · [红测总表](../../../run/t03-r3/mutations.out) |
| C-5 | `-m codist.arch check arch/ARCH-0001.md --root .` | exit 0，输出 `W_ARCH_BUDGET_UNCALIBRATED` · [日志](../../../run/t03-r3/c5.out) |
| C-6 | `-m codist.drawing check drawings/DRW-0056.md --stage full --root .` | pass，exit 0 · [日志](../../../run/t03-r3/c6.out) |
| C-7 | `git diff --check -- src/codist tests` | exit 0，Git 输出行尾转换提示 · [日志](../../../run/t03-r3/c7.out) |
| C-8 | 按文件逐行计数并比较上限 | 四个文件均达标，exit 0 · [日志](../../../run/t03-r3/c8.out) |

| 文件 | 轮前 | 最终 | 上限 |
|---|---:|---:|---:|
| `src/codist/review.py` | 2089 | 2089 | 2105 |
| `src/codist/review_checks.py` | 1817 | 1807 | 1817 |
| `src/codist/review_inputs.py` | 252 | 312 | 400 |
| `src/codist/review_record_gate.py` | 274 | 279 | 400 |

为保持 `review_checks.py` 行数约束，前报单侧字段归并连同原说明移入 `review_inputs.py:127`。

## 未做项与交接

- 外审 P0、P1-1、P1-2 由 `toolfix-b9` 单列处理。本文回执沿用 carbon-r1 的原始分级与数量 P0=1、P1=7、P2=2。
- Git 操作限只读检查。真实账本零写入，账本夹具均在 `tempfile` 下执行。未执行 `arch register`、`drawing amend` 或 `drawing register`，受保护路径的 Git 状态为空。 [保护路径检查](../../../run/t03-r3/protected-paths.out)
