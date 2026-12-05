结论：P0=1 P1=1 P2=1 REVISE

## P0

- [dispatch/M4/session_send.py:1](/F:/codist/dispatch/M4/session_send.py:1)：工作树存在允许清单之外的新增文件，评审前后均为 `?? dispatch/M4/session_send.py`，不满足 §2.5 边界要求。文件自述为督导工具，现有证据不能认定由 A5b worker 创建；请督导核定归属并隔离其他任务改动，或明确补充授权后重新核对。评审未修改该文件。

## P1

- [dispatch/M4/A5/logs/c14-normalized-diff.txt:60](/F:/codist/dispatch/M4/A5/logs/c14-normalized-diff.txt:60)：C-14 **如实披露不一致、不把 hash 判通过，这部分处理诚实**；但“依赖收口时未跟踪上下文、今天无法复现”的结论证据不足。旧版复跑明确因 `old2-stderr.txt` 非 UTF-8 触发两条失败，失败输出的 hash 无法检验历史成功输出能否复现。仍可由施工方在无额外文件的 `8b4ce6d` 副本中复跑，将 stdout/stderr 捕获到副本外，记录环境与前后状态。完成前应改为“尚未复现，原因未确定”，同步收据、报告及分析脚本。

## P2

- [dispatch/DRW-0014/T01/receipt.md:70](/F:/codist/dispatch/DRW-0014/T01/receipt.md:70)：“原始 stdout/stderr sha256 各不相同”表述不准确。C-01～C-03 的 stdout 均为空、hash 相同；stderr hash 分别不同。建议改为“原始 stderr hash 各不相同；stdout 均为空”。不影响实跑判断。

## 逐项核对

本次未写文件。`py -3` 启动器在评审环境不可用，抽查使用日志中同一 Python 3.12.9 可执行文件，并禁写字节码；抽查前后工作树状态及已核文件字节摘要一致。

| 检查项 | 结果 | 依据 |
|---|---|---|
| 42 条覆盖 | ✓ | closure、summary、8 份收据恰好对应 42 个唯一键；各任务为 5/4/4/3/4/5/2/15 条。命令逐字一致，仅替换解释器。 |
| exit 一致 | ✓ | 42 条 expect、closure actual、复跑 exit 全为 0。 |
| hash 一致 | ✓／历史复现未闭合 | 收据与 summary 42/42 一致；与 closure 41/42 一致，C-14 正确标为不一致。相关捕获文件重算 hash 均吻合；剩余问题见 P1。 |
| 真跑证据 | ✓ | 42 条日志必需字段齐全，时间、耗时和输出摘要相符，`mutated=false`。实际 unittest 为 **20 条**，不是任务书所述 30 条；未发现 unittest/CLI 跨族同 hash。全量日志有 `Ran 2104 tests … OK`。 |
| 独立抽查 | ✓ | `arch check`、`review_debt check`、`ledger verify --full` 均 exit 0。`arch rebuild --dry-run` exit 0，内存重建序列化结果与现有 REGISTRY 字节相同。 |
| REVIEW-DEBT | ✓ | 15→16；既有条目未动，只有新增块及更新时间变化。新增字段符合要求；`14a5004f…` 与 registry、seq171、placeholder 一致；快照实算 `6ed8ee07…` 写在 reason。 |
| TODO 三处 | ✓ | 恰好替换指定 5 行；所列文件、符号、§8.20 和提交均存在。第 221 行保持原文，符合本轮授权，不算遗漏。 |
| G-2 未误标 | ✓ | 仍为 `[ ]`，期限为 M5 / ARCH rev5；已接线与未接线内容均明确。 |
| 图纸门禁日志 | ✓ | 13 张图纸 list、本图 full 及额外 sources 检查均记录 exit 0。 |
| 边界 | ✗ | main/HEAD=`8b05603`、父提交正确；受保护路径无 diff，账本仍 174 条且验证通过。但多出 `session_send.py`，见 P0。 |