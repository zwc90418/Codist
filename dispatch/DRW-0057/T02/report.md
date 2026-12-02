# DRW-0057 / T02 施工回执（2026-12-01）

**结论：AC-222 四条通过，图纸与 ARCH 检查通过；尚不可受理。** 独立评审未跑，旧队列用例仍要求本合同废弃的硬编码字段，且不在 T02 写集。另有已复现的存量回归和待授权的测试迁移。

## 四条验收

本机 `py -X utf8` 返回 112（launcher 找不到解释器）。下列 `$Python` 为显式 Python 3.12.9；设置 `PYTHONPATH=src`、禁写字节码，均在仓根运行。

- **C-06 / c1**：`src/codist/closure.py:1041`、`src/codist/closure_model.py:875`。新摘要受输出/随机路径扰动仍逐字相等，判据变更会改摘要，输出哈希仅入取证投影。历史按冻结算法比对，匹配时不改旧事件或投影。命令 `& $Python -X utf8 -m unittest tests.test_m10_runtime.RuntimeDefects.test_digest_reproducible` → **0**。
- **C-07 / c2**：`src/codist/test_isolation.py:17`。真实 unittest 及收口复跑入口拒绝正本的直接、间接和子进程读取；也拒绝元数据探测及未验证的 shell，父子进程均可读临时夹具。迁移 `tests/test_next_stage.py:188` 的真状态用例。命令 `& $Python -X utf8 -m unittest tests.test_m10_runtime.RuntimeDefects.test_test_isolation_gate` → **0**。
- **C-08 / c3**：`src/codist/supervisor_wake.py:151`、`src/codist/supervisor_wake.py:399` 共用 `src/codist/supervisor_close_packet.py:16`。活动图给 `drawing close`，已覆盖里程碑给 `closure check/confirm`；目标和缺口由本 tick 事实决定。无目标拒绝 `E_SUPERVISOR_WAKE_INVALID`，不发布伪 close，也未执行关图或采异步结果。命令 `& $Python -X utf8 -m unittest tests.test_m10_runtime.RuntimeDefects.test_close_packet_not_hardcoded` → **0**。
- **C-09 / c4**：`src/codist/doctor.py:152`。消费脱敏探针收据，区分 `UnknownIssuer` 与其他 TLS 失败，建议使用已健康的评审组或可信宿主的只读评审。不改证书、信任链、开关或凭据。命令 `& $Python -X utf8 -m unittest tests.test_m10_runtime.RuntimeDefects.test_tls_diagnosed_not_fixed` → **0**。

## 回归与门禁

- `& $Python -X utf8 -m codist.test_isolation . -- -m unittest tests.test_m10_runtime tests.test_next_stage` → **0，19 条**；同入口单跑 `tests.test_arch_registry_complete` → **1（预期）**，打开账本前命中 `E_TEST_ISOLATION`。
- `& $Python -X utf8 -m unittest tests.test_milestone_close tests.test_closure_idempotent tests.test_closure_isolation tests.test_closure_clock tests.test_closure_replay_basis tests.test_m2_closure` → **0，85 条**。没有 `tests.test_closure`，实际使用上述分套件。
- `& $Python -X utf8 -m unittest tests.test_doctor` → **0，23 条**。
- `& $Python -X utf8 -m unittest tests.test_supervisor_wake` → **1，30 条中 28 过**；两个派工用例未产生预期 dispatch（`tests/test_supervisor_wake.py:534`、`tests/test_supervisor_wake.py:563`）。
- `& $Python -X utf8 -m unittest tests.test_supervisor_budget` → **1，15 条中 13 过**；两个配置回环报 `E_INTERNAL: /agents.json: cannot write configuration`。上述 wake/budget 四例在单独进程还原旧 close 路径、禁用新增 TLS 诊断后仍以相同症状失败（复验 exit 1，未写基线文件）。
- `& $Python -X utf8 -m unittest tests.test_supervisor_queue.QueueExhausted` → **1**；`tests/test_supervisor_queue.py:416` 仍断言 `missing_projection: REQ-169`。追加检查 `& $Python -X utf8 -m unittest tests.test_layers tests.test_arch_layers_declared` → **1**：两个既有测试 `tests/test_m10_close_basis.py`、`tests/test_m10_rituals.py` 导入 ledger CLI，未改这两文件。
- `& $Python -X utf8 -m codist.drawing check drawings/DRW-0057.md --root . --stage list` → **0，pass**。
- `& $Python -X utf8 -m codist.arch check arch/ARCH-0001.md` → **0**；两条 `W_ARCH_PLANNED_MATERIALIZED` 及既有 `W_ARCH_BUDGET_UNCALIBRATED`。限定写集 `git diff --check` → **0**。

## 行数

| 文件 | 前 → 后（净变化） |
|---|---:|
| `src/codist/closure.py` | 1476 → 1469 (-7) |
| `src/codist/closure_model.py` | 906 → 902 (-4) |
| `src/codist/supervisor_wake.py` | 400 → 400 (0) |
| `src/codist/doctor.py` | 1380 → 1380 (0) |
| `src/codist/test_isolation.py` | 0 → 144 (+144) |
| `src/codist/supervisor_close_packet.py` | 0 → 60 (+60) |
| `src/codist/supervisor_loop.py` | 400 → 400 (0) |
| `tests/test_next_stage.py` | 462 → 456 (-6) |
| `tests/test_m10_runtime.py` | 0 → 216 (+216) |
| `docs/M10A-runtime-disposition.md` | 0 → 49 (+49) |
| `dispatch/DRW-0057/T02/report.md` | 0 → 45 (+45) |

## 未做与下一步

- 自评审 **未跑**。合同命令 `py -X utf8 scripts/review.py --prompt-file dispatch/DRW-0057/T02/review-task.md --out dispatch/DRW-0057/T02/astra.md --model gpt-6.2-astra --effort high --timeout 1800` → **112**；换显式解释器 → **1**，`review-task.md` 不存在，当前沙箱亦禁网。无 `astra.md`、不伪造结论；请督导补只读独评。
- 不改 T01/T03/T04、图纸、PRD、ARCH、账本、注册或评审正本；不提交、不关图、不修 TLS。旧队列断言卡在 `declarations.modified`：请先授权 `tests/test_supervisor_queue.py`，保留原队列覆盖判据并改验真实包，不恢复假字段。
- D1–D12/G1–G18 承接及存量正本读取迁移候选见 `docs/M10A-runtime-disposition.md:1`。裸 unittest 不自动安装隔离门；收口复跑和显式隔离入口已接入。存量拒绝、未授权修复及未做独评不算 0.1.0 已收口。
