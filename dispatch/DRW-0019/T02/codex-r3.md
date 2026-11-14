```text
P0: 0
P1: 1
P2: 3
P3: 0
verdict: fail
```

- **P1 — [review_channel.py:818](/F:/codist/src/codist/review_channel.py:818)：r2 第 1 条未完全关闭。** 删除旧路径清理、增加发布后复检已落实，但 `os.replace` 仍通过可替换路径发布。最后一次检查后若目录被替换，可能覆盖替换目录中的同名目标；事后返回 `problem` 无法撤销损坏。违反 T02 写入边界。新增两个测试仅模拟 `_dir_changed` 返回值，没有真实替换目录。**最小修法：**创建与发布绑定已验证目录句柄，补实际目录替换测试。

- **P2 — [review_channel.py:1144](/F:/codist/src/codist/review_channel.py:1144)：r2 第 3 条仅关闭串行重复，未关闭并发重复。** 两个 tick 可同时读到“未派发”，随后分别进入 [review.py:1097](/F:/codist/src/codist/review.py:1097) 追加请求；账本追加锁不包含前面的去重判断。违反 T02 C-08“不额外发起”及 R7/R18。现有测试只连续调用两次。**最小修法：**按失败轮次建立幂等键，在同一账本锁内检查并追加；涉及 T07 的修改提交 repair，并补并发断言。

- **P2 — [review_channel.py:1157](/F:/codist/src/codist/review_channel.py:1157)：旧请求会吞掉下一轮重试。** 例如 10:15 派发后，探针用同一注入时点失败并推进到 attempt 2；11:15 到期时，旧请求因 `event_at >= record_at` 被算作新轮次已派发，导致永久漏派。违反 AC-28 三段退避推进。默认 tick 的落账还使用墙钟，未继承 `review-clock.json`，使此比较混用时钟。**最小修法：**以失败记录身份及 attempt 关联请求，统一注入时钟；补“派发→同时间失败→下一段到期”的接缝测试，向 T07 提 repair。

- **P2 — [backoff.py:32](/F:/codist/tests/review_channel/backoff.py:32)：red 探针因陈旧断言提前失败。** r2 第 2 条的路径标识修复已落实于 [review_channel.py:539](/F:/codist/src/codist/review_channel.py:539)，且 [碰撞测试](/F:/codist/tests/test_review_channel.py:524) 断言两条 due；但夹具标识已是 `drawing.b6671f68a356`，这里仍期待 `drawing`，无法到达预定 `self.fail`。违反 D-05/C-05 的红色收据合同，exit 1 掩盖了断言漂移。**最小修法：**更新预期标识，使用未派发的独立夹具，确保真实调用及三段断言通过后才执行指定 `self.fail`。