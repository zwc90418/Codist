**阻断。未发现 P0。r2 的五项均已逐条核对，仍有两条 P1 和一条 P2。**

**阻断项**

- **P1｜无授权的报告豁免能清掉 P1，也能免除 P2 移交。** 报告 finding 的 `waiver` 只要有未来的 `expires_at`，即使缺少 `authorization`，也会被 `waiver_active` 判为有效。报告校验不检查授权，P1 派发门和 P2 扣除逻辑都采用这一结果。判据应为：缺少或格式错误的授权不能解除 P1，也不能免除 P2 移交。`src/codist/submit.py:288`、`src/codist/submit.py:371`、`src/codist/review_schema.py:778`、`src/codist/review_debt.py:1402`
- **P1｜裁决绑定报告路径，仍可跨报告版本关闭 P1。** 同一路径换成新报告后，只要沿用同一 `fid` 且状态为 `argued`，旧报告的关闭裁决就会把新 finding 改为 `closed`。即使新收据与新报告摘要完全匹配，也无法证明旧裁决针对新内容。反过来，同一文件通过 `reviews/./arch.json` 提交，又会漏掉记在 `reviews/arch.json` 下的争议。判据应为：同一报告的等价路径得到相同判定，内容改变后旧裁决失效。`src/codist/submit.py:146`、`src/codist/submit.py:257`、`src/codist/submit.py:269`、`src/codist/submit.py:281`
- **P2｜补债表行时不能还原督导当初接收的内容。** 现有行若与重试参数冲突，会正确拒绝。但行丢失后，接收事件只绑定 worker 的申请，没有保存督导最终选定的 `owner/due`。重试传入另一组合法值就能补写新行，同时返回旧 `note.closed`。判据应为：原值重试恢复原行，改值重试拒绝。现有测试只用原值补行。`src/codist/submit.py:450`、`src/codist/submit.py:465`、`src/codist/submit.py:473`、`tests/test_worker_contract.py:2372`、`tests/test_worker_contract.py:2551`

**r2 逐项验收**

| 项目 | 静态核对结果 |
|---|---|
| P1-A 制品绑定 | 通过。发起和验收均重算当前制品摘要，同时比对路径。换路径或摘要均得 `E_STAGE_SKIP`，缺 `package.artifact` 的旧请求也被拒绝。原样重试复用事件。`src/codist/submit.py:559`、`src/codist/submit.py:583`、`src/codist/submit.py:605`、`tests/test_worker_contract.py:2210` |
| P1-B 处置范围 | 字面判据通过。已移除全账 `adjudicated_ids`，外部自报关闭按 `open`。不同报告路径的同名裁决无效，只有 `resolved/closed/accepted/dismissed` 可以关闭 `argued`，任意字符串不能清掉 P1。报告版本与路径别名仍有上述 P1。`src/codist/submit.py:28`、`src/codist/submit.py:245`、`src/codist/submit.py:278`、`tests/test_worker_contract.py:2508` |
| P1-C 失败派发 | 通过。讨论前序使用同一成功谓词，代码三个阶段均经 `_receipt`，只认 `returned` 且 `exit_code == 0`。`null` 不算成功，缺键在账本验证时已被拒绝，没有新增旧账 `KeyError` 路径。`src/codist/submit.py:73`、`src/codist/submit.py:91`、`src/codist/submit.py:192`、`src/codist/ledger_shapes.py:239`、`src/codist/ledger_core.py:955` |
| P2-A 半落账 | 相同输入下，两种半落账均可修复，两边齐全时重试不增事件。已有行的内容冲突先于旧 note 复用被拒绝。缺行后改值重试仍有上述 P2。`src/codist/submit.py:465`、`src/codist/submit.py:473`、`tests/test_worker_contract.py:2534` |
| P2-B 有效豁免 | 报告和匹配债表行的有效豁免均能免除申请。到期时刻即失效，已过期项不会被扣除。报告端缺授权仍有上述 P1。`src/codist/submit.py:371`、`src/codist/submit.py:378`、`tests/test_worker_contract.py:2557`、`tests/test_worker_contract.py:2566` |

本次只读核对。r4 最终日志记录 `Lifecycle` 12 项、`Submit` 27 项及指定回归 239 项通过，均为已有运行结果。`dispatch/DRW-0021/T02/run/r4-acceptance.out:89`、`dispatch/DRW-0021/T02/run/r4-acceptance.out:130`、`dispatch/DRW-0021/T02/run/r4-regression.out:4`

REVIEW: block