# DRW-0048/T04 只读评审（gpt-6.2-astra）

你是独立只读评审。对象：`DRW-0048` rev4 / T04（REQ-192 / AC-218，开图前预检与派工器注入仓外 TEMP）。
**不跑测试套件、不改任何文件、不写 Git**；只读代码、账本与证据，输出 P0/P1/P2/P3 计数与逐条 finding。

## 事实

- 图纸：`drawings/DRW-0048.md` rev4，T04 机器块；`C-01..C-05` 见 `tasks[T04].steps`；`D-01 doctor.py`、`D-02 tests/test_m10_preflight.py`、`D-03 worker.py`。
- 候选实现：`dispatch/DRW-0048/T04/code.diff`（4 个文件，`diff_hash bdc4e432…`）+ `code-bundle.json`；正文即 `src/codist/doctor.py`、`src/codist/worker.py`、`tests/test_m10_preflight.py`（另含 T01 落的既有文件，见清单）。
- 督导实测：`tests.test_m10_preflight` **7/7 OK**；`codist drawing check --stage list drawings/DRW-0048.md` 退出 0；`git status` 只出现 `src/codist/doctor.py`、`src/codist/worker.py`、`tests/test_m10_preflight.py`。
- 两轮施工：run1 在 C-03 处**正确阻塞**（`blocked.md`：`agents_config` 拒未知段 `arch`，真实派工入口必然重解析配置）；督导裁定「生效行限取 arch 棘轮基线 allowance，无行回落 400」，run2 据此改取数面并交 `draft.md`。
- **已知未完成**（别当缺陷报，但请核是否被隐瞒）：`.codist/agents.json` 的 `arch.line_limit` 配置面属 REQ-184，**未实现**；实仓 `doctor --preflight` 仍退出 2（遗留唤醒包 + `doctor.py`/`worker.py` 超 rev52 基线），清理排序在 T04 收口后（rev53 基线登记 + 归档唤醒包）。
- 已知存量：`arch check` 因 R1 棘轮超限仍失败；请只核 T04 是否越权处理它（改基线/审批/放宽判据）。

## 必答问题

1. **八项判据**：`doctor.preflight` 的八项是否逐项对得上 REQ-192 的枚举（解释器与 tzdata、仓外可写 TEMP、Git 工作树、评审模型、遗留唤醒包、图纸漂移与活动 pin、未来时间事件、写集余量）？每项失败是否给出**可执行** fix，而不是「请检查」？失败码是否统一 `E_FIELD_OUT_OF_RANGE` 且 detail 说得清对象与阈值？
2. **预检位置与拒绝语义**：`worker._prepare` 里预检是否严格在**选组与探通道之前**？失败时是否真的零通道调用、零子进程、零 `dispatch.*` 事件（=不扣次数）？有没有「先探通道再预检」或「预检失败但继续跑」的路径？
3. **子进程环境**：`TEMP`/`TMP`/`TMPDIR` 是否只对子进程生效、父进程 `os.environ` 是否在所有路径（含异常、异常通道、超时）都恢复？目录是否在仓外？有没有可能把仓内路径写进子进程 env 或泄漏到父进程？
4. **生效行限**：取数面（读 `arch/ratchet.json` 的 `allowance=max(lines, approval.lines)`，无行回落 `arch_ratchet.LINE_LIMIT`）是否满足 AC-218/c3 的「用运行时生效值、非写死 400、非只测 doctor.py」？`--dispatch-target` 是否与 `--target` 互斥、要求唯一精确匹配、且**不授予 current 写权**？对路径穿越、重复项、缺字段、未知字段是否有防御？
5. **测试诚实性**：五个规定方法名是否逐字保留？C-03 是否真的走**真实派工入口 + fake 通道**（而不是只调 `doctor`）？既有 `ProtectedScan` 两条断言是否被改弱？有没有为变绿删断言、把 red 改 green、或把「预计红」写成绿？
6. **副作用**：有没有偷改 `arch/ratchet.json`、`.codist/agents.json`、`agents_config.py`、`ledger_view.py`、账本、图纸、评审记录？预检是否只读？
7. **死锁风险**：把「写集余量」挂进真实派工路径后，一旦基线落后于代码，是否会导致**所有派工永久被拒**？这是 fail-closed 的正当设计还是不可恢复的死锁？fix 是否可执行、是否由督导/操作员可达？
8. **实仓现状披露**：实仓预检仍红的两项，是否在 `draft.md` 里如实写清、且没有被「降级成警告」或悄悄跳过？

## 输出格式

```
P0: n
P1: n
P2: n
P3: n

## 八问裁定
1. 八项判据：
2. 预检位置与拒绝语义：
3. 子进程环境：
4. 生效行限：
5. 测试诚实性：
6. 副作用：
7. 死锁风险：
8. 实仓现状披露：

## Findings
- [P?] `file:line` — 问题、证据、建议修法

## 结论
pass / fail
```

P0=不可复现/假绿；P1=真缺陷或验收不成立；P2=漂移/缺证据；P3=文字。只读，不跑套件。
