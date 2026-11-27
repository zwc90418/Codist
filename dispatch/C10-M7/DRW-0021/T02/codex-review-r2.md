**结论：阻塞。** r3 修通了代码评审的正常路径，但同一派发下，另一份制品仍能复用旧的评审请求。另有两条路径会把未完成的工作判为已清或已完成。未发现 P0。

**P1**

- **代码评审请求可以跨制品复用。** `begin_code_review` 把制品路径和摘要写进 `package.artifact`，但重试和最终验收都只匹配 `review_id`、`dispatch_id`。同一派发把制品 A 换成 B，只要 B 的报告和收据彼此匹配，A 的请求仍能让 B 进入 `accepted`。现有幂等测试只重放原提交。判据应为相同制品重试不增事件，制品路径或摘要变化则拒绝复用。`src/codist/submit.py:508`、`src/codist/submit.py:534`、`src/codist/submit.py:563`、`tests/test_worker_contract.py:2190`
- **其他评审的处置可以清掉当前 P0/P1。** `_gate_findings` 将整本账里 `finding.resolved`、`finding.adjudicated` 的 `fid` 收进同一集合，既不核对评审对象，也不读取裁决的 `verdict`。外部 finding 自报 `closed` 时，同名旧处置就能使其通过。现有正例甚至使用了没有绑定到当前报告的 `fixture-review`。判据应为处置属于当前 finding，且裁决结果确实允许关闭。`src/codist/submit.py:234`、`src/codist/submit.py:245`、`src/codist/ledger_shapes.py:207`、`tests/test_worker_contract.py:2428`
- **失败派发可以进入 `completed` 和 `reviewing`。** `_receipt` 只要求三个生命周期事件存在，共享收据校验核对派发 ID 和时间；两处都不检查本次 `dispatch.ended` 的 `outcome` 和 `exit_code`。因此失败结束的代码派发也能取得 `completed`，继而发起评审。判据应与讨论前序一致，要求成功结束。`src/codist/submit.py:79`、`src/codist/submit.py:178`、`src/codist/submit.py:533`、`src/codist/submit.py:558`、`src/codist/worker_receipt.py:121`

**P2**

- **P2 接收存在半落账窗口。** `accept_p2` 先写债表，再追加 `note.closed`。追加失败或进程在两者之间退出时，债表已有正式行，提交门仍因缺接收事件而拒绝。相同行可以重试，但改派 owner/due 会与残留行冲突。账本锁能串行化调用，不能回滚已写的债表。`src/codist/submit.py:428`、`src/codist/submit.py:435`、`src/codist/submit.py:438`
- **已生效的 P2 豁免可能再次被要求移交。** `_require_p2` 从全部 P2 中只扣除本次显式传入的一个 `waived_id`。可信报告已有有效豁免，或债表行已被有效豁免时，仍可能被要求重新申请，随后又因债表状态为 `waived` 被拒。现有测试仅覆盖本次提交携带 waiver 的路径。`src/codist/submit.py:271`、`src/codist/submit.py:350`、`src/codist/submit.py:365`、`tests/test_worker_contract.py:2406`

**r1 逐项核对**

| 项目 | 复审结果与判据 |
|---|---|
| P1-1 | 指定的 P2 自报关闭问题已修。外部 `closed/fixed/resolved` 均绕不过申请和接收。P0/P1 的处置关联另见上方。`tests/test_worker_contract.py:2363` |
| P1-2 | 已修。移交键含报告摘要和逐条 finding 摘要，债表还核对 artifact、summary。同 ID 换内容或换报告均须重新接收。`src/codist/submit.py:292`、`src/codist/submit.py:363`、`tests/test_worker_contract.py:2378` |
| P1-3 | 已修。写表使用督导选定的行，测试同时改派 owner 和 due 后通过提交门。`src/codist/submit.py:435`、`tests/test_worker_contract.py:2303` |
| P1-4 | 指定 worker 角色的两条拒绝路径成立。直接调用 `accept_p2` 保持快照，直接追加 `note.closed` 仅新增规定的 `capability.denied` 审计。测试证明到传入角色这一层。`tests/test_worker_contract.py:2337`、`tests/test_worker_contract.py:2346` |
| P1-5 | 部分修复。PRD 前序取自账本，测试先证明自报无效，再写讨论历史。代码最终验收要求督导 `review.requested`，但请求未绑定当前制品，失败派发也可进入评审。`src/codist/submit.py:72`、`tests/test_worker_contract.py:2090` |
| P1-6 | 路径与字节判据已修。报告限于 `reviews/`，解析与哈希使用同一份 `raw`，换字节沿用旧收据会被拒。注册会重读核对。本次调用证明的是读取时的快照，读取后同路径仍可被替换，后续消费者须按返回摘要使用报告。`src/codist/submit.py:130`、`src/codist/submit.py:158`、`src/codist/submit.py:495`、`tests/test_worker_contract.py:2432` |
| P1-7 | 摘要绑定已修。`sign` 只替换 `confirmation`，注册重算并核对，旧确认移到新报告会被拒。r1 另提的授权来源仍只校验非空文本。`src/codist/submit.py:473`、`src/codist/submit.py:491`、`tests/test_worker_contract.py:2208` |
| P2-1 | 已修。缺收据与配置冲突均交给共享收据门，monkeypatch 用缺收据分支证明实际调用及错误传播。`src/codist/submit.py:181`、`src/codist/worker_receipt.py:168`、`tests/test_worker_contract.py:2456` |
| P2-2 | 已修。discussion、arch、milestones、drawing 均有经过提交门的成功用例。`tests/test_worker_contract.py:2081`、`tests/test_worker_contract.py:2442` |

`review.requested` 满足账本规定的六个字段及类型，`ledger_core` 对该事件没有额外深校验。`worker_config` 接收显式事件映射，doctor 调用时读取 `worker_runtime.worker_events`，层接缝成立。`src/codist/ledger_shapes.py:171`、`src/codist/ledger_core.py:319`、`src/codist/worker_config.py:139`、`src/codist/doctor.py:778`

本次为只读静态复审。已有日志显示 r2 的 Lifecycle 仍有一项错误，r3 的 Lifecycle 9 项、Submit 23 项及指定回归 239 项通过。`dispatch/DRW-0021/T02/run/r2-acceptance.out:24`、`dispatch/DRW-0021/T02/run/r3-acceptance.out:13`、`dispatch/DRW-0021/T02/run/r3-acceptance.out:22`、`dispatch/DRW-0021/T02/run/r3-regression.out:4`

REVIEW: block