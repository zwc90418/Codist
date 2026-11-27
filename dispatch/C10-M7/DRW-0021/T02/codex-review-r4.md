**阻断。未发现 P0。** r3 的豁免授权已通过复核，裁决仍可跨报告版本放行。P2 原值恢复已修复，但提交门仍可接受与督导接收记录不一致的债表行。

**r3 逐项验收**

- **P1-1 豁免授权｜通过。** 报告豁免要求 `authorization` 命中 `WAIVER_AUTHORIZATION`，并以带时区的时点判定 `now < expires_at`。到期当刻即失效。外部 finding 自带的豁免会被剥离，匹配债表行的豁免也须通过校验。缺授权或过期不能解除 P0/P1，也不能免除 P2 移交。`src/codist/submit.py:235`、`src/codist/submit.py:256`、`src/codist/submit.py:385`、`src/codist/review_debt.py:1402`
- **P1-2 裁决版本｜仍阻断。** `reviews/./x` 与 `reviews/x` 提交时得到同一 scope。两侧时间按带时区的时点比较，缺失、畸形或 `unspecified` 的报告时间均不能放行 `argued`。但同路径、同 `fid` 的新报告只要保留原 `at`，即使 finding 内容和收据摘要已变，旧 `accepted` 仍会关闭新 P1。验收判据是只改 finding 内容、重绑收据摘要、保留 `at` 后必须重新裁决。现有测试同时改了内容和时间。`src/codist/submit.py:150`、`src/codist/submit.py:279`、`src/codist/submit.py:294`、`tests/test_worker_contract.py:2551`
- **P2-1 接收 rows｜原值恢复通过。** `accept_p2` 从匹配的督导事件读取 JSON，与本次合法 rows 比对后才补行。改 `owner/due` 会拒绝，旧路径字符串不能恢复缺行，原值且两边齐全时不增事件。`src/codist/submit.py:343`、`src/codist/submit.py:507`、`tests/test_worker_contract.py:2643`、`tests/test_worker_contract.py:2663`

**新增发现**

- **P1｜正式 `argue` 入口产生的争议会被提交门漏掉。** CLI 要求 `review_id` 是不含 `/` 的单个文件名，提交门却只接受与 `reviews/…` 路径完全相等的事件。一个原本不阻塞提交的 P3 即使已有未裁决争议，也能通过。验收应从正式 `argue` 入口写入争议，再确认对应报告得到 `E_SUBMIT_DISPUTED`。`src/codist/review.py:85`、`src/codist/review.py:1349`、`src/codist/review.py:1430`、`src/codist/submit.py:273`
- **P1｜合法 P2 接收可写出超过 4 KiB 的账本事件。** `reason` 的字符串形状兼容 `note.closed`，但它现在包含全部 rows。多行或长摘要可使完整 payload 超过 4096 字节。普通 `append` 仍会写入，随后账本包络校验报 `E_PAYLOAD_TOO_LARGE`。验收应覆盖完整 payload 的字节边界，超限时不得先改债表或追加事件。`src/codist/submit.py:516`、`src/codist/ledger_store.py:321`、`src/codist/ledger_store.py:344`、`src/codist/ledger_core.py:891`
- **P2｜债表的 `owner/due` 改值后，直接提交仍可通过。** 督导接收 A 后，把表中责任人、到期日改成另一组合法值 B，`submit_gate` 只核对接收事件存在及 `id/artifact/summary` 匹配。现有测试证明 `accept_p2` 重试会拒绝，却没检查此时直接提交。验收应要求没有后续授权变更记录的 B 无法通过提交门。`src/codist/submit.py:407`、`src/codist/submit.py:412`、`tests/test_worker_contract.py:2660`

本次为只读静态复审。r5 最终日志记录 `Lifecycle` 12 项、`Submit` 32 项及指定回归 239 项通过。`dispatch/DRW-0021/T02/run/r5-acceptance.out:267`、`dispatch/DRW-0021/T02/run/r5-acceptance.out:306`、`dispatch/DRW-0021/T02/run/r5-regression.out:12`

REVIEW: block