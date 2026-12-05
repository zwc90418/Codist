```text
P0: 0
P1: 1
P2: 1
P3: 0
verdict: fail
```

- **P1 — [review_channel.py:817](/F:/codist/src/codist/review_channel.py:817)：目录替换后仍可越界创建文件，r3 第 1 条仅部分关闭。** 最后一次目录检查与 `os.open(target, O_EXCL)` 之间，若 `reviews/` 被换成指向外部目录的 junction，且目标文件不存在，创建和写入仍会成功；837 行事后检查只能报告问题。`O_EXCL` 防覆盖，但不能约束父目录。违反 T02 写入边界及 R20。新测试 [test_review_channel.py:647](/F:/codist/tests/test_review_channel.py:647) 放入同名受害者，只证明不覆盖，未覆盖“替换目录中目标不存在”。**最小修法：**将创建绑定已验证目录句柄，或在 Windows 写入期间持有阻止目录替换的句柄；补真实 junction 替换、目标不存在且外部目录无新增文件的断言。

- **P2 — [review_channel.py:560](/F:/codist/src/codist/review_channel.py:560)：配置变化后派发 ID 重用，旧请求仍可吞掉新失败链。** `_matching_failures` 按配置哈希区分失败链，配置改变后 attempt 从 1 开始；但派发 ID 只有制品身份与 attempt。配置 A 的 `.a1` 已派发后，配置 B 全失败产生的新 `.a1`，会被 1170 行永久判为已派发。违反 AC-28 三段退避及 R7 幂等键约定。**最小修法：**派发 ID 纳入失败链的配置身份，并补“旧配置已派发→新配置全失败→到期仍产生新请求”的回归；无需改 `review.py`。

逐项复核（只读静态判断，未运行套件）：

1. 三个接口签名、返回结构符合 T07 §4；拒绝码均已登记；成功的 `backoff` 返回数组 `due` 和 `[900,3600,10800]`。现有基线未提供文件哈希，无法据此证明 `review.py` 历史上未改动。
2. 组数、优先级顺序、首个成功即用、全失败返回 false、正常写入失败记录、三段到期判断及串行去重均有实现和断言；配置变化漏派见上述 P2。账本事件登记仍待 repair。
3. c4 确实解析新生成的报告正文，并断言实际组与提示词哈希：[test_review_channel.py:217](/F:/codist/tests/test_review_channel.py:217)。
4. 通道模块只使用注入时钟；需要退避或记录失败时，缺时钟会拒绝且不写空时间记录。首次成功、无失败记录时允许无时钟。默认传输无真实网络调用。
5. 三个 red 探针均真实调用后执行指定 `self.fail`；文件名不匹配默认 discover 的 `test*.py`。backoff 的既有输出已指向指定 `self.fail`。
6. 所审测试写入夹具或临时副本，夹具账本位于夹具树内；`review.failed` 未登记已在 `propose.md` 明说。本次未写文件、未用 Git、未跑 closure；仅凭现有文件不能认证 worker 历史上未碰全部禁写目录或未用 Git。
7. r3 四项：①部分关闭，见 P1；②同配置跨 attempt 问题已关闭，代码 553/1170 行、测试 353 行支持，但新增配置身份缺口见 P2；③**已移交 T07 / 不属 T02 P 级**，依据 [propose.md:47](/F:/codist/dispatch/DRW-0019/T02/propose.md:47)，并发原子去重尚未实现；④已关闭，见 [backoff.py:34](/F:/codist/tests/review_channel/backoff.py:34) 的临时副本、精确 ID 断言与指定失败点。