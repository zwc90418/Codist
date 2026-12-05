**复审不通过。** r1 的 #3、#5、#7、#8 已关闭；#1、#2、#4、#6 未完全关闭。另发现一处 P1：自动报告可能把含阻断 finding 的评审写成可放行结论。

| 级别 | 对应项 | 位置 | 发现 |
|---|---|---|---|
| P1 | 新增 | `src/codist/review.py:1011` | 报告复制三透镜的 `findings`，却固定写入 `conclusion="pass-with-notes"`。本轮改动后，若通道独立、覆盖非空且 `at` 带时区，即使报告包含 P1，`check_release_basis` 也不会因该 finding 拒绝。此前固定为假的独立性声明会挡住这条路径。 |
| P1 | #1 | `src/codist/review_schema.py:878` | 已改取 `started.runner`，请求 A／启动 B 和缺失 `started` 的反例也已覆盖。但显式派发和探针分支都用 `req.get("kind", "worker")`：缺 `kind` 会被当成已证明是 worker，仍可据此声明独立。 |
| P1 | #2 | `src/codist/review_schema.py:876` | 显式 ID 只在 `requested` 中判定是否命中账本；若仅有该 ID 的 `started`，会转入探针分支，可能借到另一派发。另在 `src/codist/review_schema.py:883`，bundle 已指向运行 A、但显式派发的 `runner.run_id` 缺失或不是字符串时，仍返回该 runner，而非 `None`。 |
| P1 | #4 | `src/codist/review_inputs.py:112` | JSON 和 Markdown 都已重算正文哈希，但 `trace_anchors` 优先取 `traces.prd`。当图纸 pin 为 A、traces 自带有效 pin B 时，核实的是 B，返回的也是 B 的锚点。`tests/test_review_schema.py:206` 的正例甚至无需传入图纸；它不能证明锚点绑定了图纸 pin。 |
| P2 | #6 | `src/codist/review_inputs.py:109` | `requirements: 1` 和字符串 `source_refs` 已正确返回 `()`；但 `req_refs=["REQ-170", 1]` 会静默丢弃 `1`，继续发布锚点。`src/codist/review_inputs.py:132` 对非字符串 `req_id` 也只跳过该行。混合好坏数据仍返回部分结果，不符合结构损坏即返回 `()` 的要求。 |

已关闭项逐条核对：**#3** 只从三栏提取 REQ/AC，不采纳行内或 `traces.anchors`；**#5** 两个入口共用不可变字段比较，并有合法签字副本与篡改 `findings` 的对照测试；**#7** 目标文件和 `prd/` 祖先均经过 reparse 检查；**#8** 生产路径生成的固定缺失原因在计数回退后完整保留，短版不超过 600 字。

C-01 收据确认 `RELEASE-PROBE` 的 `run`、`check` 均退出 0，原报告仅因 `/at` 被拒，补入时点后通过，探针产物已清理。这验证了正例，不覆盖表中反例。本次未修改文件，未运行测试套件。

SUMMARY: P0=0 P1=4 P2=1 P3=0 VERDICT=fail