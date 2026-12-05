# DRW-0057 / T01 返工合同（r3）：按独立评审的 3×P1 + 3×P2 修

上一轮你交付的 T01 已落盘、五条用例在我这里通过，但**独立评审判 `fail`**：`dispatch/DRW-0057/T01/astra-r2.md`（`P0=0 P1=3 P2=3`）。本班职责：**只修这六条**，不扩范围、不动 T02–T04、不改图纸、不写账本。

## 0. 先读

1. `dispatch/DRW-0057/T01/astra-r2.md`（六条 finding，逐条给位置与依据）。
2. `dispatch/DRW-0057/T01/report.md`（你上一轮的回执）。
3. `drawings/DRW-0057.md` 的 T01 段（写集与行数约束不变）。

## 1. 必须修掉的六条

**P1-1（c5 分类器漏真实错误）**：`src/codist/channel_adapter.py:325` 的正则匹配不到真实日志
`run/workers/f6112ca2c01349189e556a61b905d570/stream.log` 里的
`error: failed to start conversation: backend returned an empty conversation id`；分类器还要求 stdout 完全为空。
要求：把真实那行纳入 `channel_startup_transient` 判据（不要只加一条特判，按"启动阶段 stderr/stdout 里出现通道启动已知错误族"归类）；补一条用**真实那行**作夹具的用例；再补一条"非目标错误（进程退出后分类）零重试"的用例——现在只测了启动抛 `PermissionError`。

**P1-2（E_LEDGER_BUSY 在督导启动恢复路径不生效）**：`src/codist/supervisor_loop.py:332`、`:348` 在恢复时另建默认 `Ledger(root)`，重试序列为空；有孤儿事件要落账时首次争锁即失败。要求：恢复路径用同一份有界重试配置（或同一个 Ledger 实例的配置入口），并补一条"恢复路径争锁也走有界重试"的用例。

**P1-3（归档会吞掉新发布的包）**：`src/codist/supervisor_loop.py:392` 先恢复、再按当时路径归档，不核对是否为启动时的旧包；独立发布者用 `src/codist/supervisor.py:114` 的发布锁。要求：归档必须在**发布锁内**判断"这是不是启动时读到的那个旧包"（比较字节/哈希或 inode 等价事实），只归档旧包；补一条竞争窗口用例（发布者在归档前写入新包 → 旧包归档、新包保留且可被 `supervisor_wake` 消费）。

**P2-1（c1 证明不了"锁内"重验）**：`tests/test_m10_rituals.py:66` 把授权判断依次替换 `True,False` 只证明查了两次。要求：让用例能区分"取锁前查一次"与"锁内再查"——例如第二次判断时断言锁已被持有（记录 `locked()` 进入事实），或在锁内注入一次"读到的账本已变"。

**P2-2（c3 没验全机械重算结果）**：`tests/test_m10_rituals.py:129` 把所有任务 pin 也置错，apply 后只核图级哈希；对 `PROGRESS.md` 只核"变了"。要求：断言任务级 pin 被修到正确值、`PROGRESS.md` 的正文内容与生成器一致（逐字或按生成函数复算对比）。

**P2-3（既有争锁测试与新只读语义冲突）**：`tests/test_ledger_busy_real.py:95`、`:103` 仍要求 `drawing check` 作为写入口退出 4，与 `src/codist/drawing.py:358` 的只读分支冲突。要求：把"持锁时写入口退出 4"的断言改到 `register`，另加一条"持锁时 `drawing check` 仍可读（不退出 4、不写账本）"。

## 2. 硬约束（与上一轮相同）

- 写集：`src/codist/rebind.py`、`src/codist/drawing_rituals.py`、`tests/test_m10_rituals.py`、`src/codist/drawing.py`、`src/codist/ledger_store.py`、`src/codist/ledger.py`、`src/codist/next_model.py`、`src/codist/supervisor.py`、`src/codist/channel_adapter.py`、`tests/test_supervisor_budget.py`；本轮**新增允许**：`src/codist/supervisor_loop.py`、`tests/test_ledger_busy_real.py`（P1-2/P1-3/P2-3 必须动它们）。
- 行数：被改的既有 `src/codist/*.py` **净变化 ≤0**（现在 `drawing.py` 1648、`ledger_store.py` 408、`ledger.py` 143、`next_model.py` 407、`supervisor.py` 400、`channel_adapter.py` 475、`supervisor_loop.py` 以实测为准）；新模块 ≤400。
- 禁写：`prd/**`、`arch/**`、`drawings/**`、`ledger/**`、`reviews/**`、`dispatch/**`（除 `report.md`）。
- **不许**靠放宽断言、`skip`、`expectedFailure` 或删测试过关。

## 3. 必须自证（命令与退出码贴进回执）

1. `tests.test_m10_rituals` 全绿（含新增用例）。
2. `tests.test_supervisor_budget`、`tests.test_ledger_busy_real`、`tests.test_ledger_store`、`tests.test_ledger_core`、`tests.test_next_model` 全绿。
3. `py -X utf8 -m codist.drawing check drawings/DRW-0057.md --root . --stage list` → pass。
4. `py -X utf8 -m codist.arch check arch/ARCH-0001.md` → exit 0。
5. 逐文件行数前后对比。

## 4. 回执

`dispatch/DRW-0057/T01/report-r3.md`：六条 finding 逐条写「怎么修 / 哪条用例证明 / 命令与退出码」；行数表；明确列出没做的事。
