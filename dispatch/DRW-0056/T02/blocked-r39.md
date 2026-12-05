STATUS: blocked

# DRW-0056/T02 R39 收口阻塞

`tests.test_doc_review_run` 从 38 项、4 失败修到 **38 项、0 失败、0 错误**。`git diff --check -- src/codist tests` 退出 0。66 项和 93 项的两组回归仍受 Windows 文件操作权限阻断。合同 §7 要求全绿后启动自评审，尚未生成 `astra-r39.md`，P0/P1/P2 未评，也未写 `report-r39.md`。 [改前输出](../../../run/r39/01-red.out) · [38 项输出](../../../run/r39/03-doc-final.out) · [diff 检查](../../../run/r39/06-diff-check.out)

## 阻塞与下一步

| 对象 | 两次结果与阻塞规则 | 下一步 |
| --- | --- | --- |
| `tests.test_m6_review` | 两次都 `Ran 66 tests`、`FAILED (failures=3)`。`ReviewArgue.test_cli_requires_evidence_ref` 发布反证时的原子替换被拒，`ReviewEntry.test_c2` 的发布能力预检被 `os.link` 拒绝，`ReviewEntry.test_c3` 未到达发布替换探针。 | 在支持同目录硬链接和原子替换的 Windows 执行环境，用合同第 0 节的解释器及变量复跑，要求 66 项 OK。 [首次](../../../run/r39/04-m6.out) · [第二次](../../../run/r39/04-m6-final.out) |
| 五组关联回归 | 两次都 `Ran 93 tests`、`FAILED (failures=15, errors=3)`。直接错误栈指向 `os.link` 的 `WinError 5` 和 `mklink /J` 非零退出。多项入口在 `/publish` 能力预检就退出。 | 同一环境须支持 junction。复跑 `tests.test_review_channel tests.test_review_run_path tests.test_milestones tests.test_review_model tests.test_milestones_confirm`，要求 93 项 OK。 [首次](../../../run/r39/05-regression.out) · [第二次](../../../run/r39/05-regression-final.out) |

两组各两次的失败和错误标题、顺序、计数均与 R38 原始证据逐项一致。完成剩余回归门后，按合同的 `scripts/review.py --prompt-file … --out … --model gpt-6.2-astra --effort high` 发起只读评审。P0/P1 清零后写 `report-r39.md`，逐条处置 P2。 [对照输出](../../../run/r39/07-audit.out) · [评审提示词](review-task-r39.md)

## 已验证的增量

- **#7** 两入口共享制品身份与 exec/receipt 绑定检查、纯元数据材料预检。在生成 seal 前检查清单、pins、内容哈希、路径到原文 SHA 的一一对应。独立重放从操作会话重取上游整件，核对身份、路径、原文 SHA、长度和内容哈希。仅有摘录或改过的等价转义均得到 stale。两入口对矛盾清单且缺 `.raw` 的 reader 调用都精确为 receipt、exec 两次。非法 seal 明确拒绝。`_obj_raw_bytes` 用空元组表达缺项，保持逐跳比较语义并通过保留的事实层断言。纯预检放进 `doc_delta` 后，原模块行数上限通过。 [元数据预检](../../../src/codist/doc_delta.py#L78) · [执行重放](../../../src/codist/review_checks.py#L1471) · [前驱核验](../../../src/codist/review_checks.py#L1588) · [行数与断言证据](../../../run/r39/03-doc-final.out)
- **#6 和 #3** 从真实 exec 模板复制，只更新答卷重绑带来的 `exits`，同步更新收据、分片和 exec 的摘要、长度、引用及宿主 SHA。探针实测 PRD 缺 rubric 的唯一 finding 是 `/rubric`，ARCH 缺 lines 的唯一 finding 是 `/coverage/lines`。#6 的 144 条断言全部保留，#3 的方法 AST 不变。 [PRD 夹具](../../../tests/test_doc_review_run.py#L5092) · [ARCH 夹具](../../../tests/test_doc_review_run.py#L5128) · [探针](../../../run/r39/07-audit.out)
- **#8** 合法 rev1 baseline 和 rev1 收据改引 rev2 的真 exec，宿主 SHA 同步。读取顺序只含 receipt、exec，finding 精确指向 `/input/prior/artifact`，`.raw` 零读，派发为 0。原来的两条 stale 和 `missing_snapshot=False` 均保留。计划拒读校正为 `E_RUBRIC_FACTS_UNREADABLE`，断言精确计划路径、`block`、原 `PermissionError`，计划及前报拒读各补零派发。 [错版及 I/O 夹具](../../../tests/test_doc_review_run.py#L5929)

## 断言修订

- 旧 6181 行的局部变量字符串匹配改为观察非空 pin 缺整件、磁盘等价转义且传旧摘录、矛盾清单且缺 `.raw` 三种结果，核对 stale 路径与两个入口的精确读取序列。原 seal 唯一构造点和 `.raw` 读取出口断言保留。 [新行为断言](../../../tests/test_doc_review_run.py#L6214)
- 旧 6185 行的 `prior_chain` 名称集合改为 AST 节点精确匹配。归并器外只出现一次原链加载，且该加载必须是入口调用 `merge_prior_chain` 的原样位置参数。该断言拒绝入口或其他函数枚举、索引、读取内容，也拒绝多次转交。原节点缓存单写者断言保留。 [新归并断言](../../../tests/test_doc_review_run.py#L6276)
- 旧 5976 行的计划 I/O 期望码按裁定改为 `E_RUBRIC_FACTS_UNREADABLE`，同步加严 finding 与派发断言。其余断言修改仅为合同 §4 授权的新增约束。 [新计划断言](../../../tests/test_doc_review_run.py#L6001) · [AST 对照](../../../run/r39/07-audit.out)

`propose(continue)`。保留经验证的 R39 增量。未改账本、图纸、ARCH 或 `reviews/`，未运行 `codist.arch register`，未 commit，未碰 0058/0059 在途文件，未开宿主 Goal 或 Stop-Hook。 [R39 源码增量](../../../run/r39/08-review-diff.patch)
