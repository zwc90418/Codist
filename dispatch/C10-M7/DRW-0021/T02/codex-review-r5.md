**阻断。** r6 修复了报告换版、4 KiB 边界和债表改值问题。正式 `argue` 的小写文件名用例也已通过，但仍有两条 P1 会让提交门错误放行。未发现 P0，无新增 P2。

- **P1 · AC-168/c4：正式 P3 争议仍可漏判。** `argue` 按 `casefold()` 识别同一评审，却把调用者给的 `review_id` 原样写入事件。提交门按区分大小写的字符串匹配。因此 `ARCH.JSON` 上的未决争议不会阻塞 `reviews/arch.json`，尽管正式入口把两者认作同一评审。应让提交门沿用入口的标识比较规则。`src/codist/review.py:1305`、`src/codist/review.py:1431`、`src/codist/submit.py:274`
- **P1 · AC-168/c7：外部 P1 可以借用另一条 finding 的裁决。** `report_sha256` 绑定磁盘报告，不包含 `submission.findings`。提交门保留外部 finding 的 `argued` 状态，再按 `fid` 把它置为 `closed`。因此，同一报告已有关闭裁决时，内容不同但同 `fid` 的外部 P1 也会被清除。现有反例只检查外部自报 `closed`，未覆盖 `argued`。`src/codist/submit.py:256`、`src/codist/submit.py:280`、`src/codist/submit.py:289`、`src/codist/submit.py:296`、`tests/test_worker_contract.py:2491`

**r4 四项复核**

1. **裁决绑报告：通过。** 账本形状允许历史事件缺摘要，但提交放行必须匹配当前报告原始字节的 SHA-256。同路径、同 `at` 修改 finding 并重绑收据后，旧裁决失效，新裁决放行。`src/codist/ledger_shapes.py:209`、`src/codist/submit.py:172`、`src/codist/submit.py:280`、`tests/test_worker_contract.py:2538`
2. **正式争议：部分通过。** 相同大小写的路径、文件名和 stem 均命中。r6 日志记录 P3 争议在 `seq=5` 阻塞，绑定当前摘要的 stem 裁决在 `seq=7` 放行。大小写变体仍受第一条 P1 影响。`src/codist/submit.py:269`、`dispatch/DRW-0021/T02/run/r6-acceptance.out:85`
3. **4 KiB 边界：通过。** `reason` 只含路径与 `rows_sha256`。既有日志记录 7,443 字节的 rows 对应 662 字节的完整事件。超限检查先于写表和追加事件。`dispatch/DRW-0021/T02/run/r6-acceptance.out:94`、`src/codist/submit.py:539`、`src/codist/submit.py:549`
4. **债表改值：通过。** 接收 A 后把 `owner/due` 改为 B，直接提交与接收重试均拒绝；恢复 A 后提交通过，重试复用原事件。只有债表或只有接收事件也不能放行。`src/codist/submit.py:433`、`src/codist/submit.py:440`、`src/codist/submit.py:530`、`tests/test_worker_contract.py:2660`、`tests/test_worker_contract.py:2704`

REVIEW: block