# C8-A r8：关掉 r7 的 P1/P2/P3

先读 `dispatch/C8-A/codex-r7.md`。

## P1-1（真问题，要修）：封印坏了 CLI 起不来，报不了码

`python -m codist.arch check` 的导入链是 `arch → arch_register → ledger_store → clock`：`clock.py` 一旦缺失/语法坏，入口在导入期就抛异常，永远返回不了 `E_ARCH_CLOCK_STRUCTURE`。

改法（按这个做，别扩）：
- `src/codist/arch.py`：不要在模块顶层 import `arch_register`；改成在各子命令处理函数里**延迟导入**。
- `check` 子命令开头先做封印校验（`arch_clock` 不依赖 `clock`，可以安全导入）：封印失败 → 按现有 JSON/文本格式输出 finding、退出 2，**不要**再往下导入注册相关模块。
- 新增测试（不要求子进程）：断言「`import codist.arch` 之后 `sys.modules` 里没有 `codist.clock`」——这条不变量就是本轮的修复对象；再补一条：封印校验函数在 `clock.py` 缺失/字节不符/语法错误三种情况下都返回 `E_ARCH_CLOCK_STRUCTURE`（直接对 temp root 调，不经过 CLI）。

## P2-1：码表 `fix` 文案与 r7 合同相反

`src/codist/drawing_codes.py` 里 `E_ARCH_CLOCK_STRUCTURE` 的 `fix` 还写着"可带 docstring"。改成：恢复核准字节、文件名精确拼写、清掉同名遮蔽项；有意改动必须同步更新 `CLOCK_SEAL` 并走评审。`docs/DRAWING-CODES.md` 表格同步。行数不得增加（改文本即可）。

## P3-1：裸名普通文件 `clock` 被误判为遮蔽

遮蔽检查把普通文件 `clock` 也拒了；合同只拒**目录**与链接。改成：裸名条目只在它是目录/symlink/junction 时才算遮蔽；普通文件 `clock` 允许共存。补正例。

## 边界（写进 `arch_clock` docstring，不是只写报告）

封印只保证「被核准的 19 行 + 同目录无遮蔽」，**不**防：运行期 monkeypatch、`exec`、预置 `sys.modules`、`sitecustomize`、`__pycache__` 字节码替换。这些不属于静态门的能力范围，由评审兜底。

## 硬规矩

只改 `src/codist/arch.py`、`src/codist/arch_clock.py`、`src/codist/drawing_codes.py`、`docs/DRAWING-CODES.md`、相关测试；不碰 ARCH/ratchet/prd/ledger/reviews/milestones/drawings/PROGRESS；不写 Git；不跑全量 discover；不 nest codex。`arch_clock.py` ≤121 行，`arch.py` 不得增长超过 5 行。`arch check` 的 finding 集合除 4 条已知临时红外不得变化。

报告 `dispatch/C8-A/report-r8.md`，首行 `STATUS: done|blocked`；含三条的改法/证据/新增测试，以及「`import codist.arch` 不带 clock」的实测输出。
