# DRW-0057 / T01 第四次（只补一条反例）：启动恢复遇非争锁错误必须零重试

独立评审 `dispatch/DRW-0057/T01/astra-r3.md` 判 `fail`，`P0=0 P1=0 P2=1`，**只差一条反例**：

> `tests/test_m10_rituals.py:255`：原 P1-2 的实现已修（`supervisor_loop.py:332` 用启用有界重试的 `Ledger`、`:348` 用同一实例取锁），但缺少“启动恢复遇到**非争锁错误**时零重试”的反例。现有用例只在真实争锁的第三次延时释放锁，并断言恰好追加一条事件（`:275`）。若误把 `EIO` 也纳入重试，该用例仍会通过。

本班职责：**只加这一条用例**。实现若已正确，不要改实现；若加用例时发现实现真会把非争锁错误也重试，先修实现再补用例，并在回执里写明。

## 要加的用例（放 `tests/test_m10_rituals.py`，命名自取但语义要清）

在同一恢复入口注入一个**非争锁错误**（例如让 `ledger_store` 的取锁/追加抛 `OSError("EIO")` 或等价的非 `LedgerBusy` 异常），断言四件事：

1. 取锁/追加只被尝试 **一次**；
2. **零延时**——没有 sleep/退避（可用注入时钟或记录 sleep 调用）；
3. 原错误原样传出（不吞、不改写成别的错误类）；
4. 账本字节与文件集不变（没有半条事件）。

## 硬约束

- 写集不变：`tests/test_m10_rituals.py`（必要时 `src/codist/supervisor_loop.py`）。禁写 `prd/arch/drawings/ledger/reviews`。
- 既有文件净变化 ≤0（`supervisor_loop.py` 现在 400 行）。
- 不许用 `skip`/`expectedFailure`/放宽既有断言。

## 自证与回执

- `py -X utf8 -m unittest tests.test_m10_rituals` 全绿，贴命令与退出码。
- `py -X utf8 -m codist.arch check arch/ARCH-0001.md` exit 0。
- 回执 `dispatch/DRW-0057/T01/report-r4.md`：新用例名、它证明的四件事各由哪几行断言、命令与退出码、行数前后。
