# DRW-0057 / T02 施工合同：可复跑摘要、测试隔离与真实诊断

本班职责：**只做 `drawings/DRW-0057.md` 的 T02**（`REQ-196` / `AC-222`，4 条 case）。做完写 `dispatch/DRW-0057/T02/report.md`。不碰 T01/T03/T04，不改图纸，不写账本，不注册。

> **前置已满足**：T01 已受理（r4 复审通过后由督导写 `task.completed`/`task.accepted`）；图级 `drawing.activated`（seq 1521）与 ARCH 侧 `test_isolation`/`supervisor_close_packet` 的 planned 登记（rev59）都已就位。`arch check` 施工期对这两个新文件只会给 `W_ARCH_PLANNED_MATERIALIZED` 警告（exit 0），**不要**去改 ARCH 或申请 provisional。

## 0. 先读

1. `drawings/DRW-0057.md` 的 T02 段（steps C-06..C-09、deliverables D-04/D-05/D-06/D-16、`declarations.writes`、`modified.reason`）。
2. `prd/PRD-0001.md` 机器块里的 `REQ-196` 与 `AC-222` 原文。
3. `dispatch/DRW-0057/T01/report-r4.md` 与 `astra-r4.md`（上一任务的口径与踩过的坑）。

## 1. 写集（越界即废）

允许写：新建 `tests/test_m10_runtime.py`、`src/codist/test_isolation.py`、`src/codist/supervisor_close_packet.py`、`docs/M10A-runtime-disposition.md`；修改（净变化 ≤0）：`src/codist/closure.py`、`src/codist/supervisor_wake.py`、`src/codist/doctor.py`、`src/codist/supervisor_loop.py`、`src/codist/test_isolation.py`（若已建）。以 `drawings/DRW-0057.md` 的 `declarations.modified` 为准，逐条对照，不许自己加文件。

禁止写：`prd/**`、`arch/**`、`drawings/**`、`ledger/**`、`reviews/**`、`dispatch/**`（除你自己的 `report.md`）、`drawings/REGISTRY.json`。

新模块 ≤400 行；被改既有 `src/codist/*.py` 净变化 ≤0（逐文件给前/后行数）。

## 2. 要交付的行为（对应 AC-222/c1..c4）

- **c1 可复跑摘要**：收口摘要只用确定性事实，不含随机路径或输出哈希；同一棵树两次收口摘要**逐字相等**；原始输出哈希只留在取证投影；历史摘要按原口径回放，不重算成新格式。
- **c2 测试隔离门**：测试不得读真实 `ledger/` 与 `drawings/` 正本；直接读、间接经模块读、子进程读都要拒；夹具（临时根）允许；隔离门本身可被测试用例断言。
- **c3 close 包不硬编码**：`stage=close` 的唤醒包由本 tick 已验证事实导出真实目标、命令与缺口；**不得**再硬编码 `REQ-169`；不执行关图、不采异步结果。
- **c4 只诊不修 TLS**：`doctor` 能区分评审通道 `UnknownIssuer` 与其它 TLS 失败并给绕行路径；**不改**证书、信任链、验证开关或凭据。

## 3. 必须自证（命令与退出码贴进回执）

1. 四条单测：`tests.test_m10_runtime.RuntimeDefects.test_digest_reproducible` / `test_test_isolation_gate` / `test_close_packet_not_hardcoded` / `test_tls_diagnosed_not_fixed`。
2. 相关既有套件：`tests.test_closure`、`tests.test_supervisor_wake`、`tests.test_doctor`、`tests.test_supervisor_budget`（若模块名不符，跑实际存在的对应套件并说明）。
3. `py -X utf8 -m codist.drawing check drawings/DRW-0057.md --root . --stage list` → pass。
4. `py -X utf8 -m codist.arch check arch/ARCH-0001.md` → exit 0（允许 `W_ARCH_PLANNED_MATERIALIZED`）。
5. 逐文件行数前后。

## 4. 自评审

写 `report.md` 前跑一轮：

```
py -X utf8 scripts/review.py --prompt-file dispatch/DRW-0057/T02/review-task.md --out dispatch/DRW-0057/T02/astra.md --model gpt-6.2-astra --effort high --timeout 1800
```

结论 P0/P1/P2 修完再复审一次；`astra.md` 留在 `dispatch/DRW-0057/T02/`。**若你的环境跑不了外部评审（沙箱/TLS），照实写"未跑"，不要伪造结论**——督导会自己补一轮。

## 5. 回执

`dispatch/DRW-0057/T02/report.md`：结论先行 → 四条 case 各自的实现落点与证据命令/退出码 → 行数表 → 未做的事 → 中途停下就写清卡在哪条规则的哪个对象。
