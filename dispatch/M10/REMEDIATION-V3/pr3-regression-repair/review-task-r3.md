# PR #3 回归修复独立复审 r3

你是只读 reviewer。禁止修改仓库、禁止写 Git、禁止运行测试套件；可读文件与 `git diff`。只把复审正文写到指定输出文件。

## 本轮对象

- r2 P1：锁前成功读取也可能在轮转窗口返回缺失 foundation 的历史。
- r3 修复：`activation.py` 删除锁前 foundation 读取；锁前仅纯输入校验，账本目录不存在时做无写入拒绝；账本存在时 foundation/时间判断全部进锁内。
- r3 同时补强：真实损坏持锁读取与字节不变、预算“正常→耗尽→恢复”、Lifecycle 隔离账本前后快照。

## 必须回答

1. r3 是否彻底消除两类轮转竞态（锁前抛错、锁前成功但缺尾段）；是否仍保留空仓库无写入拒绝与既有 future-tolerance-before-lock 契约。
2. 真实损坏、预算耗尽/恢复、隔离账本副作用三项 P2 是否真正补强；有没有为通过测试削弱生产判据。
3. 累计 diff 是否仍有 P0/P1；仅允许保留 `Activation.test_c5` 与 `Teaching.test_collect_teaching_gaps_leave_evidence_and_ledger_unchanged` 两条 base 既有失败。

## 输出

首行 `conclusion: pass | fail`，然后按 P0/P1/P2/P3 列 findings；无 finding 明确写 `findings=[]`。每条给 `file:line`、可复现理由与最小修法。
