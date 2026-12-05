## P2-1 `drawing_codes.py` 实测 808 行，未达到本轮 761 行的验收值

按门禁使用的 `splitlines()` 计数，当前文件为 **808 行**，比 768 行基线多 40 行。r9 回执记录的也是 808 行。仓库恰好批准增长到 808 行，因此 `arch check` 把该文件的 `E_ARCH_RATCHET_GROWTH` 改报为 `W_ARCH_RATCHET_APPROVED`。这满足 r9 派工单的上限，但未达到本轮复审给出的 761 行。[r9 回执](F:/codist/dispatch/C8-A/report-r9.md:3) · [棘轮基线与审批](F:/codist/arch/ratchet.json:68)

**最小改法**：只整理码表中重复的声明，将文件压到 761 行。用现有投影测试锁定语义，再确认 `arch check` 中 `/ratchet/src/codist/drawing_codes.py` 的告警消失。

**其余复核结果**

- **r7 P1-1 在 `arch check` 入口已关闭。** Python 3.12.9 冷导入 `codist.arch` 后，`codist.clock` 和 `codist.arch_register` 均未载入。缺文件用真实 `--root docs` 验证，语法坏和合法源码字节漂移用只读故障注入验证。三种情况均退出 `2`，stdout JSON 只有一条 `E_ARCH_CLOCK_STRUCTURE`，路径为 `src/codist/clock.py`，`warnings=[]`，stderr 为 0 字节。直接入口和 `python -m codist arch check` 都按 `--root/src/codist/clock.py` 验封。验封成功后的 Python 导入仍来自启动 CLI 的包。[入口](F:/codist/src/codist/arch.py:75) · [路径拼接](F:/codist/src/codist/arch_clock.py:64)
- **验封前置只覆盖 `arch check`。** `arch register`、`arch rebuild` 会先导入 `arch_register → ledger_store → clock`。`prd`、`milestones`、`drawing` 三个模块也都实测在冷导入时载入 `clock`。因此启动包自身的 `clock.py` 缺失或语法坏时，这些入口可能在导入期退出，不能指望它们返回结构码。`register` 后续执行的 `@4` 架构检查仍包含封印门。[注册与重建](F:/codist/src/codist/arch.py:60) · [架构检查](F:/codist/src/codist/arch_register.py:215) · [账本依赖](F:/codist/src/codist/ledger_store.py:14)
- **延迟导入未发现功能回归。** `from __future__ import annotations`、类型注解和模块级依赖完整，三个子命令分支互斥，没有新增循环导入或重复加载。实测 `check` 返回架构诊断，`register README.md` 正常返回 `E_ARCH_BLOCK_MISSING`，`rebuild --dry-run` 返回 `0`、`written=false`。有效 `@4` 的 `check` 成功通过预检后，完整检查会再验一次封印。[子命令实现](F:/codist/src/codist/arch.py:40) · [完整检查](F:/codist/src/codist/arch_clock.py:81)
- **码表语义和 r7 P3-1 均通过。** 实测 `terminal_rows()` 的键集恰等于 `DRAWING_CODES ∪ OTHER_CODES ∪ {E_ARCH_RATCHET_OVERDUE}`，历史码仍排除在 `KNOWN_REJECT_CODES` 外。单模块 `tests.test_drawing_codes_have_fix` **13/13 通过**，含文档逐码核对 `group/fix/owner`。CPython 默认文件加载器的模块后缀不含空串，普通文件 `clock` 可与 `clock.py` 共存，目录和链接仍被拒绝。[码表投影](F:/codist/src/codist/drawing_codes.py:773) · [文档断言](F:/codist/tests/test_drawing_codes_have_fix.py:78) · [遮蔽判定](F:/codist/src/codist/arch_clock.py:69)
- **回归差异已逐项核对。** `arch.py` **110 行**，`arch_clock.py` **121 行**。当前 `arch check` 退出 `2`，共 **5 条阻断、6 条告警**。与 r7 JSON 收据相比，唯一差异是上述码表阻断转为告警。5 条阻断包括 4 条已知 clock 临时红，以及既有的 `E_ARCH_PRD_NOT_LATEST`。8 条限期例外在 rev20 全部放行，在 rev21 按原路径和行号全部报 `E_ARCH_CLOCK_READ`。[r7 门禁收据](F:/codist/run/02-seal-after.out:47) · [限期边界断言](F:/codist/tests/test_arch_clock_shape.py:247)

REVIEW: blocked