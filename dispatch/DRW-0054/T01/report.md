STATUS: done

## 结论

DRW-0054 rev1 / T01 已完成。常驻督导在旧唤醒包和普通阶段分流之前识别显式目标，仍遵守原暂停边界；匹配时把同一目标、同一行交给真实 `worker.prepare`，由原 `judge_redispatch` 和收敛守卫裁决。不匹配或被拒绝时，不派后继里程碑的普通任务。C-01 至 C-12 全通过；广泛回归有三处已复现的既有夹具/环境问题。

## 交付与行数

| 交付物 | 改动位置与职责 | 实测 / 上限 |
|---|---|---|
| D-01 | `src/codist/supervisor_wake.py:126` 前置安全读取与阶段选择；`src/codist/supervisor_wake.py:187` 转发目标和行，保留未决信号、在飞、终态、熔断及原启动链 | 400 / 400（398 → 400，净增 2） |
| D-02 | `src/codist/supervisor_preview.py:385` 显式目标须匹配绑定任务；保留前后图钉、guidance 和共享提示词校验 | 400 / 400（净增 1） |
| D-03 | `src/codist/worker.py:199` 常驻入口接收目标和行；`src/codist/worker.py:213` 与 CLI 共用路由及两个守卫，常驻不重读清单 | 452 / 477（净减 5） |
| D-04 | `tests/test_m10_dispatch_wiring.py:20` 隔离真实账本接缝，两个阶段各只启动一次；覆盖无匹配、版漂移、畸形、重复、链接、越界、不可读及超限 | 109 / 110 |
| D-05–D-08 | 只读复用既有显式重派、预检、常驻发射和预览夹具 | 未改 |
| D-09 | `src/codist/supervisor_judge.py:271` 整表校验和纯选择，核对活动 pin 的 ID、revision、hash 和当前任务；原 judge 判据未改 | 546 / 706（净增 40） |

## 证据退出码

按图纸逐条运行，只将 `{python}` 解析为本机真实 CPython 3.12.9，并加 `-X utf8`；`py` 代启动器未枚举到解释器。

- C-01=0（常驻接线与拒绝）；C-02=0（CLI 显式授权）；C-03=0（原重派守卫）；C-04=0（@2 第九码）。
- C-05=0（旗标互斥）；C-06=0（@1 兼容）；C-07=0（CLI 链接拒绝）；C-08=0（普通首次派工及收据）。
- C-09=0（无绑定完成包）；C-10=0（预览提示词一致）；C-11=0（提示词漂移拒绝）；C-12=0（常驻清单拒绝）。
- `tests.test_m10_dispatch_wiring` → 0（3 项）；`tests.test_m10_redispatch` → 0（13 项）；`tests.test_m10_preflight` → 0（28 项）。
- `tests.test_supervisor_wake tests.test_supervisor_preview` → 1（80 项，2 failures / 1 error）；`tests.test_supervisor_converge tests.test_supervisor_judge` → 0（19 项）。
- `git diff --check` → 0（工作区已有日志路径权限及 CRLF 警告）；任务涉及的跟踪文件限定路径复核 → 0，无警告。

## 剩余风险

- 以 `git show HEAD:` 在内存中恢复原 `supervisor_wake` / `supervisor_preview`，同环境定点复跑三处仍退出 1，未改夹具或生产门禁：`tests/test_supervisor_wake.py:253` 混用固定测试时间和真实事件时间，被 `future-event` 预检拒绝；`tests/test_supervisor_wake.py:527` 与 `tests/test_supervisor_wake.py:556` 的夹具没有可用评审组，被 `review-model` 预检拒绝。
- 只验证离线接缝，未启动真实通道或常驻实例。清单是输入，不消耗也不改写；保留原唤醒冻结、账本 HEAD 复核及生命周期行为。未写共享账本、评审、Git 或任务写集之外的源码。
