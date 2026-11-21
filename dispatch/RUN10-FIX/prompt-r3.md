# RUN10-FIX r3：允许调用行尾随 `| codes=...`（对齐真实 gates.log 格式）

你是本仓施工 worker。r2 已把计数改成从绑定的 `gates.log` 复算；但当前解析器要求 `exit=N`
是行尾，而 RUN9/真实冷启动的日志形如：

```text
RUN9 | .\plugins\codist\bin\codist.cmd drawing check drawings/DRW-0001.md | exit=2 | codes=E_DRY_RUN_OPEN
```

按现在的 `_gate_log_counts`，这种真实行会被判“不是有效的门禁调用行”，RUN10 跑完也过不了门。
本轮只修这一点 + 夹具/测试，不动其它规则。

## 要改的

1. `src/codist/teaching.py::_gate_log_counts`：
   - 仍只认 `<run_id> |` 开头、含 `ANNOTATION` 的忽略、`RUN9 |` 忽略。
   - `exit=` 之后允许任意尾随字段，典型是 ` | codes=E_...`；即把 `exit=([0-9]+)` 从
     “必须到行尾”改为“后面可以是行尾或 ` | ...`”。
   - `exit=` 之前仍必须有命令；空命令拒绝。
   - 计数与非零判断不变。
2. 夹具 `tests/fixtures/worker/teaching/dispatch/RUN10/run/gates.log`：
   - 至少给一条非零行和一条零行加 `| codes=...` 尾缀；
   - 保持 10 次调用 / 3 次非零；
   - 重新计算 `run.json` 的 evidence sha256 与材料 `record.sha256`（用实际字节），
     并更新 `receipt.md`/`receipt-r2.md` 里列出的旧值（或在新收据里写新值）。
3. `Teaching.test_c5`：
   - 增加“带 `| codes=...` 的调用行被计入”的正例；
   - 保留“`RUN10 | xxx` 无 `exit=` 拒绝”的反例；
   - 不删旧断言。

## 边界

- 只改：`src/codist/teaching.py`、`tests/test_worker_contract.py`、
  `tests/fixtures/worker/teaching/**`、`dispatch/RUN10-FIX/**`。
- 不改 docs（r2 的口径已经对）、不改正式材料、不写 Git、不跑全量、不嵌套 codex。

## 证据与报告

- `py -m unittest tests.test_worker_contract.Teaching -v` -> `dispatch/RUN10-FIX/run/07-teaching-r3.out`
- `py -m unittest tests.test_worker_contract -v` -> `dispatch/RUN10-FIX/run/08-worker-contract-r3.out`
- 写 `dispatch/RUN10-FIX/report-r3.md`（首行 `STATUS: done`，≤半屏）与 `receipt-r3.md`；
  写清“带 codes 的行现在被计入”的测试名与夹具 sha256。写完就停。
