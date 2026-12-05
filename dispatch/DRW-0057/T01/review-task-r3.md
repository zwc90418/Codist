角色：独立只读评审者（DRW-0057 / T01 返工验收，第 2 轮）。对象：工作树里 T01 r3 的实际改动。**不运行测试套件**、不改文件、不写账本。

上一轮你（同角色）判 `fail`：`dispatch/DRW-0057/T01/astra-r2.md`，`P0=0 P1=3 P2=3`。本轮 worker 按那六条返工，回执在 `dispatch/DRW-0057/T01/report-r3.md`。

请逐条判**是否关闭**，每问给文件与行号，不要复述回执：

1. **P1-1 分类器**：`src/codist/channel_adapter.py` 现在是否把真实日志那行 `error: failed to start conversation: backend returned an empty conversation id`（见 `run/workers/f6112ca2c01349189e556a61b905d570/stream.log`）纳入 `channel_startup_transient`；是否不再要求 stdout 完全为空；是否补了"真实那行"与"进程退出后的非目标错误零重试"两条用例。若仍靠单条特判而不是错误族归类，请指出。
2. **P1-2 恢复路径的 E_LEDGER_BUSY**：`src/codist/supervisor_loop.py` 的启动恢复是否用上有界重试（不再另建无配置的默认 `Ledger`）；是否有用例证明"恢复路径争锁也重试、非争锁错误不重试"。
3. **P1-3 归档竞争**：归档是否在**发布锁内**判断"是不是启动时读到的旧包"；新包是否可能被误归档；是否有竞争窗口用例且新包能被 `supervisor_wake` 消费。
4. **P2-1 锁内重验**：c1 的用例现在能否区分"取锁前查一次"与"锁内再查"（例如断言第二次判断时锁已持有）。
5. **P2-2 机械重算完整性**：c3 是否断言任务级 pin 被修到正确值、`PROGRESS.md` 正文与生成器一致（不是只核"变了"）。
6. **P2-3 只读语义**：`tests/test_ledger_busy_real.py` 是否已把"持锁时写入口退 4"的断言移到 `register`，并有"持锁时 `drawing check` 仍可读、不写账本"的用例。

另外两点兜底：
- 这六条之外，有没有引入新的 P0/P1（尤其：放宽断言、`skip`/`expectedFailure`、被改文件净增长、越权写 `prd/arch/drawings/ledger/reviews`）？
- 行数：被改的既有 `src/codist/*.py` 是否仍净 ≤0（请自己量）。

输出格式（严格）：
- `VERDICT: pass|pass-with-notes|fail`
- `COUNTS: P0=<n> P1=<n> P2=<n> P3=<n>`
- `FINDINGS:` 每条 `- [P1] <位置> | <问题> | <依据>`；没有写 `-（无）`
- `COVERAGE: <写明是否逐条判过上述六条 + 兜底两项>`

只读、不执行测试、不修改文件。
