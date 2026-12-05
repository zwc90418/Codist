# M10 首图修复 B2：按督导裁决重画 `DRW-0048` rev2 的写集（解除同图写权冲突）

你是本仓施工 worker（codex，`gpt-6.2-sol`，effort high，`-s workspace-write`）。上一轮 B 已正确停下并留了 `dispatch/DRW-0048/repair-blocked.md`：单图里同一模块只能有一个属主，`depends_on` 不转移写权。**本轮由督导给出写权裁决**，你按裁决改图纸机器块，不写实现、不注册、不 Git、不自评审。

## 事实

- `prd.registered` rev50 = seq 1299、`arch.registered` rev51 = 1301、`milestones.confirmed` plan rev34 = 1302（`prd/arch/milestones check` 均 0）。
- 图纸仍 rev1，钉 PRD rev48；`drawing check --stage list` 只剩 `E_DECISION_MISSING /prd`。
- 需关闭的评审项：`dispatch/M10/DRW0048-FIX/prompt.md` 的 1–5 条（T01/T02/T03/T04 写集、W-05 正负例、干跑重签），加上上一轮 B 报告的四个阻塞。

## 督导裁决（照此落，别自选别的方案）

1. **`src/codist/ledger_shapes.py` 唯一属主 = T01**。T01 一次登记三处可选字段并深验：`grant.recorded.scope`（四必填 `object/reason/expires_at/authorization` 不变）、`drawing.closed.basis`（七必填不变）、`block_code_table` 版本字段。T02/T03 只读消费并在各自 case 里断言这些字段存在，**不再声明该模块写权**。
2. **`src/codist/worker.py` 唯一属主 = T04**（预检调用点 + 配置读侧 + 消费 T03 产出的重派清单）。T03 的写集只留 `src/codist/flow_model.py` 与 `src/codist/supervisor_judge.py`；T03 的"重派清单"以数据产物 `dispatch/M9/redispatch-list.json` 交付，由 T04 的 `worker.py` 读取。
3. **放开 `supervisor_judge.py`**：把 `forbidden` 里的 `src/codist/supervisor*.py` 换成逐个点名，只排除其余督导文件（至少 `src/codist/supervisor.py`、`supervisor_adhoc.py`、`supervisor_authority.py`、`supervisor_preview.py`、`supervisor_home.py`、`supervisor_lock.py`、`supervisor_queue.py`、`supervisor_watch.py`，按仓库实际文件补全），**不放行 `supervisor_judge.py` 之外的新文件**。
4. **T02 写集 = `src/codist/drawing.py` + `src/codist/closure.py`**；并新增数据交付物 `dispatch/M9/historical-close/manifest.json`（21 个 drawing_id + 各自依据），由 T02 的步骤生成并逐个执行 `drawing close --basis`，收口报告核数一致；授权必须是一次操作员 `historical_close@1` 授权（在步骤里以参数体现，不伪造事件）。
5. **删掉 `AC-227/c2` 里"REQ-184 的分配重新变红"那条验收**：REQ-184 不在本图 scope，本图不得顺手验收；换成 REQ-201 自己的反例（缺 capability_ref 拒 / 非 supervisor 拒 / 未知 scope.kind 拒 / `grant_id` 指向不存在的 recorded 拒）。`list` 显示"过期"不能替代分配失效判定。
6. 其余照 `dispatch/M10/DRW0048-FIX/prompt.md` 的 1–5 条执行：重钉 PRD rev50 / plan rev34、`revision` 1→2、码名统一 `BLOCK_NO_ROUTE`、`W-05.negative` 只验 `E_FIELD_OUT_OF_RANGE`、正例另立一条、按新机器块重算 `drawing_hash` 并重写 `dispatch/DRW-0048/dry-run.md`（`at` 取当前真实时刻，早于注册；本轮仍不注册）、用 `review_placeholder.make_placeholder` 生成 `reviews/DRW-0048.rev2.placeholder.json`。

## 目标（自检到只剩评审门）

```powershell
$env:PYTHONPATH='F:\codist\src'; $env:PYTHONIOENCODING='utf-8'
py -X utf8 -m codist drawing check --stage list drawings/DRW-0048.md
```

允许只剩 `E_DECISION_MISSING /prd`（全版评审记录由督导随后写）；其它 `E_OWNER_DUPLICATE`/`E_WIRING_*`/`E_SCOPE_*`/`E_AUTHORITY_*`/`E_AC_*`/`E_DRY_RUN_*` 必须为 0。`wiring.to` 只能指向某任务 `authority_of` 里真实声明的符号；`entry` 必须由步骤走到。

## 收尾

写 `dispatch/DRW-0048/repair-report.md`：6 条裁决逐条落到哪个字段、`drawing check` 输出（命令 + exit code）、`drawing_hash` 值、`git status` 仅 4 个允许路径（`drawings/DRW-0048.md`、`dispatch/DRW-0048/dry-run.md`、`dispatch/DRW-0048/repair-report.md`、`reviews/DRW-0048.rev2.placeholder.json`）。做不到写 `dispatch/DRW-0048/repair-blocked.md` 并停。
