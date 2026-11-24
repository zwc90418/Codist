**第 2 轮复审：不通过。** 首轮 4 条恢复完整性 P1 中，2 条已关闭，2 条仍在。写集内未发现 P0，仍有 **2 条 P1、1 条 P2**。`11 != 9` 是本轮日志中唯一失败的测试，但不是唯一验收阻塞。

| 条目 | 复审结论 | 依据 |
|---|---|---|
| `BLOCK_WORKER_CONTEXT` | **P1 未关闭** | 已区分计划、配置和快照，但 `verify` 仍只做 `milestones check` 和 `config validate`。合法配置即使把通道 `project` 指到别处，也能通过配置校验，随后仍被 worker 拒绝；L1 超过 1024 字节也不在这两项复验内。应按原报错核对有效通道根或 L1 大小，不能用通用校验成功判定恢复。见 `tests/gate_remedies.py:228`、`src/codist/worker.py:313`、`src/codist/worker.py:323`。 |
| `BLOCK_WORKER_DENYLIST` | **P1 未关闭** | 已改用全新非保护目录，但说明先承认派发前没有本轮收据，随后又统一要求从原目录读取两份收据。尤其是 `run_dir/inbox` 被重定向时，worker 在写审计收据前已拒绝，此时不能信任重定向后的路径。应拆开处置：派发前按报错修路径或快照；派发后从可信位置取得原基线，恢复并比对后再重派。见 `tests/gate_remedies.py:257`、`src/codist/worker.py:309`、`src/codist/worker.py:339`、`src/codist/worker.py:345`。 |
| `E_CONFIG_WRITE_CONFLICT` | **原 P1 已关闭；余 P2** | 已明确按 `scope` 找回经核对的完整 JSON 层，通过 stdin 重写，再 `validate/read`。剩余问题是全局路径说明只写了 `CODIST_HOME/agents.json`，未说明 `CODIST_HOME` 未设置时实际使用 `~/.codist/agents.json`。见 `tests/gate_remedies.py:771`、`src/codist/agents_config.py:83`。 |
| `E_LEDGER_VIEW` | **原 P1 已关闭** | 已要求先按异常定位并恢复损坏对象，不再把 `recover/rebuild` 当作修复坏图纸的替代；复验包含 `verify --full` 和两个 tier，覆盖原调用为 L2 的情形。见 `tests/gate_remedies.py:780`。 |

**范围与分类均通过。** 相对 `HEAD`，解除表仅增 78 行，夹具仅增 29 行；以 R03 完工态为基线，夹具从 396 条移出指定 4 条，余下 392 条严格升序、无重复，既有条目未改。`order.json` 全部禁写路径均无已跟踪差异或新增未跟踪文件；两个写集文件均为 LF。独立静态清点为 `33 STATE_GATES + 29 CORRUPT_ENV + 392 EDIT_CANDIDATE = 454`，三个两两交集均为空；第二轮 AST 扫描收据为 `454 True [] []`（`dispatch/M8/REPAIR-02/R03B/evidence.log:79`）。

**工单冲突另计 P1。** §0 要求新增两条人工门，实际为 11 条；`tests/test_gate_liveness.py:2186` 在执行 remedy 前即断言必须为 9，而 `dispatch/M8/REPAIR-02/R03B/order.json:20` 禁写该文件。第二轮日志记录 liveness **5/6**、12 道门禁均退出 0。worker 应在现有写集修正上述恢复说明，同时提交 `propose(repair)`，申请督导仅放开该人工门测试，核对预期成员并补两条新增 remedy 的可执行证据；不得自行改禁写文件，也不应只把 `9` 改成 `11`。

本次仅作只读复审，未修改文件，未运行 `unittest` 或测试套件。