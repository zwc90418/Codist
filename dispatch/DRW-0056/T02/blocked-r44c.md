STATUS: blocked

# DRW-0056/T02 R44c 阻塞回执

五条 P1 和 P2-1 的针对性测试全部通过。C-1 跑了 43 项，剩余 1 个失败，卡在 P2-1 与 S4 既有断言的冲突。C-2 的 66 项、C-3 的 93 项均通过，ARCH 检查退出 0 并报两条预期告警，空白检查和七文件预算通过。指定 Astra 复评的全绿前置尚未满足，当前没有可签认的 P0/P1 计数。 [针对性测试](../../../run/r44/27-green-targeted.out) · [C-1](../../../run/r44/31-doc.out) · [C-2](../../../run/r44/32-m6.out) · [C-3](../../../run/r44/33-regression.out) · [C-4](../../../run/r44/34-arch.out) · [C-5](../../../run/r44/35-diff-check.out) · [C-6](../../../run/r44/36-budgets.out)

## P2-1 与 S4 断言

1. 红测使用有效包，省略宿主 SHA 并传入 scope 内的 expected_missing。入口仅读收据和 exec，仍多返回了 /coverage/req_refs。修复删除这个由预期数据生成的 finding，针对性测试转绿。 [红测](../../../run/r44/26-red-p21.out) · [签发拒绝出口](../../../src/codist/review_checks.py#L1465)
2. 全套复跑保留 S4 断言。中间归档矛盾的场景正确零派发，产生的失败包缺少正文分片的评审证明，执行重放在 /input/doc_receipt/independence/reviewers 拒签。旧断言仍要求该返回里额外带 E_FIELD_MISSING /coverage/tasks 和 T01。该测试后面的中间归档缺件场景也写有同一要求，实际运行先停在第一处断言。修复 pins 序列化后复跑，C-1 仍只报这处契约冲突。 [失败实录](../../../run/r44/31-doc.out) · [矛盾场景断言](../../../tests/test_doc_review_run.py#L5608) · [缺件场景断言](../../../tests/test_doc_review_run.py#L5623)

`propose(fix-only)`。这是判据冲突。建议授权修改这两处 S4 断言的取证方式，在执行重放中继续锁定 stale、零派发、覆盖为空及唯一绑定拒因，另用显式非执行重建检查分片实际记录的 T01 缺项。这样可保留 S4 关于未覆盖项的核验，又满足 P2-1 的诊断来源要求。这两处超出本轮 P1-5 授权的负例范围。

## 已验证的修复

- P1-1 的三种元数据冲突叠加缺快照时，均由旧行为的一次签发、一次 .raw 读和一次派发变为三项全零。完整 baseline ARCH 包仍能签发、读取并派发。 [红测](../../../run/r44/21-red-p11.out)
- P1-2 锁定缓冲区在签发后被覆写仍可重放，且收据与 exec 的封存值均为原始不可变字节。 [红测](../../../run/r44/22-red-p12.out)
- P1-3 保留索引查重并核对列表顺序。带文档收据的报告序列化保留该顺序，既有双入口矩阵的序列化正例通过。旧版序列化报告若已被重排且与同包收据顺序不同，会被严格顺序要求拒绝。 [红测](../../../run/r44/23-red-p13.out) · [序列化](../../../src/codist/review_schema.py#L350)
- P1-4 真实注册表损坏由逸出异常变为 E_REVIEW_RECORD_STALE，finding 定位 /registry。 [红测](../../../run/r44/24-red-p14.out)
- P1-5 材料缺项命中 /input/materials，重复成功退出命中追加位置的 /input/doc_receipt/exits/{位置}，伪造分流命中 /evidence_shards/1。三组完整对照均通过。 [红测](../../../run/r44/25-red-p15.out)

## 上一轮 blocked 的归因

- 66 项旧日志中，发布 pending 反证的 os.replace 和同卷发布预检 os.link 遇 WinError 5。目录替换用例只记录回调未到达，按调用顺序推断为同类预检阻断。另有 ReviewInput.test_c4 缺 ARCH rev70 注册记录。上一班记录督导已从已验证的账本和快照重建注册投影，rev70 来自 arch.registered seq=1683。C-2 本轮全绿。 [旧日志](../../../run/r44/03-m6.out) · [上一班记录](blocked-r44b.md) · [本轮 C-2](../../../run/r44/32-m6.out)
- 93 项旧日志有 14 个同卷预检 os.link WinError 5 失败，一个探针调用计数为零，另有两个夹具 os.link WinError 5 和一个 mklink /J 失败。C-3 本轮全绿。 [旧日志](../../../run/r44/04-regressions.out) · [本轮 C-3](../../../run/r44/33-regression.out)

复评提示词已备好。R44 的四处结构断言保持原样。账本、图纸、ARCH、reviews/、arch/REGISTRY.json 及三个 DRW-0058 在途文件未修改。未运行 arch register，未暂存或提交。 [复评提示词](review-task-r44c.md)
