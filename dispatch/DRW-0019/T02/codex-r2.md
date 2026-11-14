```text
P0: 0
P1: 1
P2: 2
P3: 0
verdict: fail
```

- **P1 — [review_channel.py:795](/F:/codist/src/codist/review_channel.py:795)：r1 写入边界未完全关闭。** 检测到目录替换后仍执行 `os.unlink(temporary)`，该路径可能已指向替换目录中的同名文件，造成越界删除。第 807 行发布也未绑定目录句柄，且没有声称的发布后身份复检。违反 T02 写入边界。**最小修法：**目录身份失效后禁止通过该路径清理；创建、发布和清理须绑定已验证目录，并补目录替换时序测试。现有硬链接/junction 测试仅覆盖预先存在的链接。

- **P2 — [review_channel.py:1204](/F:/codist/src/codist/review_channel.py:1204)：不同制品的到期任务仍被合并。** `a/drawing.md`、`b/drawing.md` 虽已生成不同失败文件，但 `_review_id()` 均返回 `drawing`，此处去重后只剩一个任务；T07 `tick` 因而只追加一条请求。违反 AC-28 的独立重试语义。**最小修法：**让评审标识包含完整制品身份，并扩展现有碰撞测试，断言两个到期任务及对应请求均保留。

- **P2 — [review_channel.py:1203](/F:/codist/src/codist/review_channel.py:1203)：同一到期轮次可被重复发起。** `backoff` 每次都返回同一到期记录，不检查该轮是否已有请求；T07 `command_tick` 对每次返回都追加 `review.requested`。连续两次相同时间的 tick 会重复派发。违反 DRW-0019/T02 C-08“只按 retry_after 重试，不额外发起”。**最小修法：**按失败记录身份与 attempt 判定已派发状态，并为落账增加原子幂等保证；需要修改 T07 时提交 repair，不越权改 `review.py`。补连续及并发 tick 的去重断言。