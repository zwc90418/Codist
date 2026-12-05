结论：P0=0 P1=0 P2=1 ACCEPT

## P0

- 无。

## P1

- 无。

## P2

- [dispatch/M4/A5/logs/c14-repro-env.txt:47](/F:/codist/dispatch/M4/A5/logs/c14-repro-env.txt:47)：耗时记为 `189.436s`，但对应原始捕获 `c14-fresh-8b4ce6d-stderr.txt:10` 为 `198.241s`，差异分析文件也为后者。建议按原始捕获修正。测试数、OK 和重算 hash 均一致，不影响差异闭合结论。

## 逐项核对

| 检查项 | 结果 | 依据 |
|---|---|---|
| 42 条覆盖 | ✓ | 独立核对及 `check_receipts.py` 均通过；分布为 5/4/4/3/4/5/2/15，无漏项、重复或额外项；命令逐字匹配允许的替换。 |
| exit 一致 | ✓ | 42 条 expect、closure actual、复跑及收据 exit 全为 0。 |
| hash 一致 | ✓ | 收据与 summary 42/42 一致；与 closure 41/42 一致，C-14 正确标注不一致。 |
| 真跑证据 | ✓ | 42 条日志字段齐全、逐条与 summary 对应，`mutated=false`；20 条 unittest 原始 stderr hash 各异，耗时与输出合理。CLI 重复 hash 可由空输出、固定 `pass` 或相同命令解释。 |
| C-14 差异闭合 | ✓ | 独立重算两类 hash 均吻合；归一化函数及辅助函数与旧提交相同。当前两次输出完全一致；旧/新仅 3 行点串增加 26/23/20，消息尾巴相同；新增测试文件恰有 26/23/20 个用例。旧克隆 HEAD 正确、当前状态干净。 |
| 亲自抽跑 | ✓ | 使用日志所指 Python 3.12.9，`arch check`、`review_debt check`、`ledger verify --full` 均 exit 0；前后 status 不变。ARCH 重建另以 `dry_run=True` 验证，生成内容与注册表逐字节相同。未重跑全量，已查验 `2104 tests / OK`。 |
| REVIEW-DEBT | ✓ | 15→16，原 15 条未动；新增字段、日期、授权 note 均符合要求。`artifact.hash` 四处一致，快照文件 hash 正确写入 reason。 |
| TODO 三处 | ✓ | 恰好 5 行替换；指定文件、符号、快照、提交和 seq171 均存在。221 行保持原文，不算施工遗漏。 |
| G-2 未误标 | ✓ | 仍为 `[ ]`；明确已接/未接范围，到期为 M5 / ARCH rev5。 |
| 门禁日志 | ✓ | 13 张图 list、本图 full、额外 sources 检查均记录 exit 0。 |
| 边界 | ✓ | `main` / `8b05603`；受保护路径无 diff，账本 174 条且完整校验通过。本评审未修改文件。评审期间另出现 `dispatch/M4/dispatch.md` 的 4 行结果补记，需督导核定归属，未计作 A5b 越界。 |