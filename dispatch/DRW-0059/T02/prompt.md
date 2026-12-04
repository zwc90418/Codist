# DRW-0059/T02 施工合同（禁止写集口径，无允许写集）

本班职责：按图纸 `drawings/DRW-0059.md` 的 **T02 段**逐条落地。`C-04 / C-05 / C-06` 是验收命令，`AC-230/c1..c3` 是判据原文。
只做这一段。

前置：`T01` 已受理；`DRW-0059` 已激活 `T02`；PRD 钉 `rev52`。开工先跑 `{python} -m codist.next`、`git log -1`、`git status --porcelain`。

## 0. 环境

```powershell
cd F:\codist
$env:TEMP='F:\codist\.tmp'; $env:TMP='F:\codist\.tmp'
$env:PYTHONPATH='F:\codist\src'
E:\python\python.exe -X utf8 -m unittest <模块>
```

解释器一律 `E:\python\python.exe -X utf8`（本机无 `py` 启动器，裸 `python` 不保证同一解释器）。

## 1. 写权口径（REQ-161 / AC-187：**只给禁止写集**）

**允许**：除禁止写集之外的任何路径。`declarations` 只用于影响面评审，不作允许写集拦截。

**禁止写集（硬）**：`ledger/**`、`arch/**`、`drawings/*.md|*.json`、`reviews/**`、`OWNERS.json`、`.codist/agents.json`、
`docs/plan.milestones.json`、`docs/PROGRESS.md`，以及本图 `must_not` 点名的
`src/codist/review*.py`、`src/codist/closure*.py`、`src/codist/drawing*.py`、`src/codist/worker.py`、
`src/codist/channel_adapter.py`、`src/codist/process_tree.py`、`src/codist/supervisor_judge.py`、`src/codist/supervisor_loop.py`。

## 2. 交付物（照图纸）

| # | 路径 | 形状 |
|---|---|---|
| D-04 | `src/codist/supervisor_resume.py`（新建） | **domain 层纯模块**，160～240 行（硬顶 400）：六维终态坐标（`dispatch_id`/`run_id`/`ended_seq`/`drawing_id`/`revision`/`task_id`）的提案标识、只读折叠 `fold_terminal_disposition`、fail-closed 恢复判定、既有 `proposal.decided` 载荷构造 |
| D-05 | `src/codist/supervisor_wake.py` | **400 → ≤400（全文件净增 ≤0）**：在 `_settle` / `_terminal` 消费新模块的只读折叠，**直接退役**旧「无条件重放旧 `dispatch.ended` 重复停机」分支，**不留回退开关** |
| D-06 | `tests/test_supervisor_resume.py`（新建） | 离线测试，覆盖 AC-230 三条 case |

## 3. 语义（AC-230 原文）

- **c1 无裁决继续停**：没有匹配六维坐标的合法裁决时，冷启动与重复 tick 都必须**保持暂停**（fail-closed），**不得默认放行**。`tests.test_supervisor_resume.Resume.test_no_decision_keeps_paused`
- **c2 拒绝不派**：匹配裁决为拒绝时保持暂停、零新派工；非法或错配坐标的裁决输入被拒（`E_FIELD_OUT_OF_RANGE`）；旧派工不被受理且旧 `dispatch.ended` 不被改写。`...test_denied_does_not_dispatch`
- **c3 获准只续一次**：获准后经只读折叠跳过旧终态重复停机并走下一合法动作；冷启动重启两次、且含重复请求与别任务裁决干扰时，**至多产生 1 个新派工**；新派工使用新 `dispatch_id`。`...test_granted_resumes_once_and_is_idempotent`

`must_not`（照抄）：不新增事件类型、不改队列 schema、不新增任务状态；不保留可放行旧行为的开关；不把当前红的整套件当永久负例。

## 4. 判据（测试名写死，三条都必须 exit 0）

```powershell
E:\python\python.exe -X utf8 -m unittest tests.test_supervisor_resume.Resume.test_no_decision_keeps_paused
E:\python\python.exe -X utf8 -m unittest tests.test_supervisor_resume.Resume.test_denied_does_not_dispatch
E:\python\python.exe -X utf8 -m unittest tests.test_supervisor_resume.Resume.test_granted_resumes_once_and_is_idempotent
```

## 5. 反例与变异证据（每条都要能变红）

- 把「无匹配裁决 → 保持暂停」改成默认放行 → c1 必须红；
- 把六维坐标匹配改成只比 `dispatch_id` → c2 的错配坐标用例必须红；
- 把「至多一次」改成每 tick 都派 → c3 的两次重启用例必须红。

报告里给命令与红名。

## 6. 纪律

- 不许 git `commit/add/stash`；Git 只读。
- 不许削弱既有断言（禁 `skipTest`/`expectedFailure`/删断言/精确比对改 `assertTrue`）。
- 行数：`supervisor_resume.py` ≤400（建议 160–240）；`supervisor_wake.py` 全文件 **≤400 且净增 ≤0**；其它文件不得因本任务增长。
- 收尾自检：`E:\python\python.exe -X utf8 -m codist.drawing check drawings/DRW-0059.md --stage full --root .` 必须 `pass`；`git diff --check` 必须 0。
- supervisor 那八套是**既有红**（26F+2E，与 HEAD 基线逐条同名），不是你引入的；但**不许让它变得更红**，报告里给出前后失败名集合。
- 报告写 `dispatch/DRW-0059/T02/report.md`（**不要**写 `-o` 指定的路径）。结尾 `STATUS: done | blocked`。
