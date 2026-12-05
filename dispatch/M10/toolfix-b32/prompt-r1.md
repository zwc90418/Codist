# B32 r1：修复派工身份绑定、门禁输入绑定与快照导入隔离

你是本仓施工 worker。本班只修 astra r1 的 3 项 P1，允许写：

- `src/codist/supervisor_bundle.py`
- `tests/test_supervisor_bundle.py`
- 证据与说明只写 `dispatch/M10/toolfix-b32/`

不碰其它源码、`prd/ arch/ drawings/ ledger/ reviews/ .codist/`，不写 Git，不跑全仓套件，不起督导进程，不调用 codex/agy 自评审。

## 必读

- `dispatch/M10/toolfix-b32/astra-r1.md`
- `dispatch/M10/toolfix-b32/design.md`（r1 修订版，取代原两记录设计）
- 当前 `src/codist/supervisor_bundle.py` 与 `tests/test_supervisor_bundle.py`

## 要做的事

### F-01：删除 `cu-*`，授权时直接绑定 dispatch/run

1. 将 `authorize_cumulative_bundle` 改为必须显式接收 `dispatch_id`、`run_id`。
2. 加载该派工已存在的 `bl-*`，校验身份，读取真实 gates 与 baseline files，重算 baseline digest。
3. `ca-*` 的键与载荷都绑定 `(task,bundle_sha256,dispatch_id,run_id)`，并增加 `baseline_digest` 与 `gate_inputs_digest`。
4. `_snapshot` 按当前 producer 身份定位授权，并核对上述全部字段；无授权仍是原零改动错误。
5. 删除 `cu-*` 的创建、读取、pin 与相关测试断言。另一派工不得借用 A 的授权；把 A 的签名记录复制到 B 的键也必须拒绝。

### F-02：首次准入前绑定门禁输入

1. 签署 ca 时用该派工真实 gates 计算并绑定 `gate_inputs_digest`。
2. 采纳时核对当前 gate inputs；授权后、首次 admission 前修改 `.codist/agents.json` 或 gates，即使门禁仍返回 0，也必须拒绝。
3. 补对应反例，不能只覆盖准入后的漂移。

### F-03：门禁从快照内导入

1. `_run_gate_isolated` 显式移除继承的模块搜索路径，把子进程 `PYTHONPATH` 设为只读快照的 `src/`（存在时）或快照根。
2. 增加模块型门禁测试：宿主预设绝对 `PYTHONPATH` 指向外部同名实现，门禁仍必须导入快照内模块，并用 `__file__` 断言。
3. 不得扩大只读快照权限或绕过真实门禁执行。

### P3

如行数允许，恢复 `_cold_recover_host` 的局部变量/显式循环可读性；不为此改动语义。`supervisor_bundle.py` 必须 ≤400 行。

## 测试与证据

更新现有 B32 用例，至少覆盖：

- 本派工授权正例与冷重放；评审仍只调用 1 次。
- 无授权、跨 dispatch/run、复制 ca 到其它身份均拒绝且评审 0 次。
- A 已完成后删除 ca，B 仍不能采纳；B 只有显式签署自己的 ca 才能继续。
- ca 缺失/篡改、baseline/workspace/diff/bundle/declared/drawing pin 漂移拒绝。
- 首次准入前配置或 gates 漂移但门禁仍绿也拒绝。
- 宿主绝对 `PYTHONPATH` 不能导致快照外导入。

执行并保留原始输出：

```bat
set PYTHONPATH=src
python -m unittest tests.test_supervisor_bundle -v > dispatch/M10/toolfix-b32/run/20-r1-unittest-bundle.out 2>&1
python -m unittest tests.test_supervisor_bundle_state -v > dispatch/M10/toolfix-b32/run/21-r1-unittest-bundle-state.out 2>&1
python -c "from pathlib import Path; print(len(Path('src/codist/supervisor_bundle.py').read_text(encoding='utf-8').splitlines()))" > dispatch/M10/toolfix-b32/run/22-r1-line-count.out 2>&1
python -m codist.arch check arch/ARCH-0001.md > dispatch/M10/toolfix-b32/run/23-r1-arch-check.out 2>&1
```

## 交付

写 `dispatch/M10/toolfix-b32/implementation-r1.md`：首行 `STATUS: done/blocked`，列三项 P1 的 file:line 修法、测试/命令退出码、为什么 F-01 不再有消费凭据丢失窗口、为什么 F-02/F-03 成立、没碰的目录与没写 Git。

**不要创建 `report.md`，不要自评审。**
