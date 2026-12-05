DRW-0020/T04 已完成。[worker_receipt.py](F:/codist/src/codist/worker_receipt.py:132) 校验字段闭集和三种评审状态，核对同一派发的 `config_digest`，并拒绝缺收据或收据无效的提交请求。

C-01 红探针按预期退出 `1`。`Receipt` 9 项、AC-173/c1–c5 和指定回归 211 项均通过。两次序列化的字节和 SHA-256 完全一致，完整收据与证据已写入 [receipt.md](F:/codist/dispatch/C10-M7/T04/receipt.md:1)。

顶层 `at` 逐字取自 `dispatch.ended.at`。DRW-0021 负责接入提交入口，传入已验证的事件封套，并从提交历史确认代码 `pending` 是否属于首次提交。

STATUS: done