# RUN10-FIX r2：计数必须从绑定的 gates.log 复算（关闭 astra P1）+ 补 P3 反例

你是本仓施工 worker。r1 已把 `record{path,sha256}` 绑定做进教学门；astra r1 判
**P1=1 / P3=1**：`gate_calls` / `gate_nonzero` 仍是记录自报，没有从 evidence 里的
`gates.log` 复算；另外根外链接缺直接反例。本轮只修这两条，不跑实验、不改正式材料、不写 Git。

## 事实

- `src/codist/teaching.py:188` 只判 `gate_nonzero <= gate_calls` 与 `wall_hits == gate_nonzero`。
- `src/codist/teaching.py:221` 只校验 evidence 路径与哈希，不要求 `gates.log`，也不解析。
- 现有夹具用 `dispatch/RUN10/run/gate-exits.txt`，不是真实调用流水。
- astra 原文：`dispatch/RUN10-FIX/codex-r1.md`。

## 要修的两条

### P1：计数从绑定的 `gates.log` 复算

1. 记录 `evidence` 中**必须恰好有一条** `path` 的 basename 为 `gates.log`（大小写不敏感）；
   缺它 / 多条都拒（路径 `/rerun/record/evidence`）。
2. 该文件已经过 `_bound_file` 的路径规则与 sha256 校验；解析时**复用同一份字节**，不要二次读盘。
3. 按记录自己的 `run_id` 过滤调用行，逐行匹配：

   ```text
   <run_id> | <命令> | exit=<非负整数>
   ```

   - 行首必须是 `<run_id> + " |"`；`RUN9 | ...`、`RUN9_DIAGNOSTIC ...` 一律忽略。
   - 含 `ANNOTATION` 的行忽略，不算调用。
   - 缺 `| exit=N` 的 `<run_id> |` 行：拒绝（路径指向该 gates.log，`E_FIELD_OUT_OF_RANGE`）。
   - 统计 `calls` 与 `nonzero`（exit != 0）。
4. `calls` 必须 ≥1；与记录 `gate_calls` 不等 -> `/rerun/record/gate_calls`；
   与 `gate_nonzero` 不等 -> `/rerun/record/gate_nonzero`。
5. `wall_hits` 仍必须等于 `gate_nonzero`（材料侧），保持 r1 行为。
6. 文件编码：先 `utf-8-sig`，失败再 `gbk`（`errors="replace"`）；不能用 `utf-8` 硬解。
7. 如果 `gates.log` 存在但没有一条匹配行 -> `/rerun/record/gate_calls` 报“没有可复算的调用行”。

实现提示：给 `_bound_file(..., load=True)` 对 evidence 也返回字节（或在 evidence 循环里
把已读字节传出来），保证“校验的字节 = 解析的字节”。不要重新 `open()`。

### P3：根外链接反例

在 `Teaching.test_c5` 补一条：在临时 root 内建一个合法路径的符号链接，指向 root 外的一个
真实文件；把 `record.path` 指到该链接，断言 `/rerun/record/path` + `E_FIELD_OUT_OF_RANGE`。
Windows 无权限建符号链接时 `self.skipTest("symlink unavailable")`，不要静默跳过整组。

## 夹具与测试

- 把 `tests/fixtures/worker/teaching/dispatch/RUN10/run/gate-exits.txt` 换成
  `.../run/gates.log`，内容至少 10 行 `<run_id> | ... | exit=N`（其中 3 行非零），
  另加：
  - 1 行 `ANNOTATION ... exit=9`（必须不计）；
  - 1 行 `RUN9 | ... | exit=9`（必须不计）；
  - 记录里的 `gate_calls=10`、`gate_nonzero=3` 与它对齐。
- 更新 `run.json` 的 evidence（路径改 `gates.log`）与材料的 `record.sha256`；
  更新 `receipt.md` 里的 sha256 值（用实际字节算）。
- `Teaching.test_c5` 增加反例：
  1. 把 `gate_calls` 改 11 -> `/rerun/record/gate_calls`；
  2. 把 `gate_nonzero` 改 2（同时把材料 `wall_hits` 改 2 以避开 `/rerun/wall_hits`）-> `/rerun/record/gate_nonzero`；
  3. 删掉 `gates.log` 这条 evidence（仍留 2 条其它证据）-> `/rerun/record/evidence`；
  4. gates.log 里加一行 `ANNOTATION` 和一行 `RUN9 |` -> 仍通过；
  5. gates.log 里加一行 `RUN10 | xxx`（无 exit=）-> 拒绝；
  6. 上面 P3 链接反例。
- 保留 r1 的所有正/反例，不许删断言。

## 文档

- `docs/WORKER.md` 的 Teaching 段：把“`wall_hits` 是非零门禁调用数”补成
  “从绑定的 `gates.log` 逐行复算（`<run_id> | ... | exit=N`；ANNOTATION 与其它 run 前缀忽略），
  记录自报值必须与复算一致”。
- `docs/DISPATCH-TEMPLATE.md` 的“里程碑收口”条同一口径。

## 边界

- 只改：`src/codist/teaching.py`、`tests/test_worker_contract.py`、
  `tests/fixtures/worker/teaching/**`、`docs/WORKER.md`、`docs/DISPATCH-TEMPLATE.md`、
  `dispatch/RUN10-FIX/**`。
- 不改：`docs/teaching/M7.json`、`dispatch/C10-M7/RUN10.json`、`prd/`、`arch/`、`drawings/`、
  `ledger/`、`reviews/`、`skills/`、`worker/`；不写 Git；不跑全量 discover；不嵌套 codex。
- 真实根 M7 仍会红（旧材料缺 `record`），这是预期。

## 证据与报告

- `py -m unittest tests.test_worker_contract.Teaching -v` -> `dispatch/RUN10-FIX/run/05-teaching-r2.out`
- `py -m unittest tests.test_worker_contract -v` -> `dispatch/RUN10-FIX/run/06-worker-contract-r2.out`
- 写 `dispatch/RUN10-FIX/report-r2.md`（首行 `STATUS: done`，≤1 屏，逐条对 P1/P3）与
  `receipt-r2.md`（命令+退出码+sha256）。写完就停，等督导复审。
