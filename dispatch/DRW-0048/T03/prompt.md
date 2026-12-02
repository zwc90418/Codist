# DRW-0048/T03：显式重派（`BLOCK_CODE_TABLE@2` 第九码 + `supervisor_judge` 裁决 + 重派清单）

你是本仓施工 worker（codex，`gpt-6.2-sol`，effort high，`-s workspace-write`）。本班职责：只做 **T03**，范围 **REQ-190 / AC-216**；不碰其它任务、不改图纸/账本/PRD/ARCH/评审、不 Git、不自评审。

## 事实（开工先复核）

- 图纸 `drawings/DRW-0048.md` 机器块 rev4（`drawing.validated` seq 1321），`milestone=M10A`；T03 `depends_on=["T01","T04"]`。
- `PRD-0001 rev51`（seq 1304）、`ARCH-0001 rev52`（seq 1306）。
- `REQ-190` 正文在 `prd/PRD-0001.md` 的 REQ-190 条（`grep -n '"req_id": "REQ-190"'`）；`AC-216` 的六条 case 在 `prd/PRD-0001.md` 的 `"ac_id": "AC-216"` 条。T03 的 `steps`/`deliverables` 见图纸 T03 段（`task_id: T03`）。
- T01 已受理（`task.completed` 1329 / `task.accepted` 1330）：`src/codist/grant.py` 与 `src/codist/ledger_shapes.py` 就位。T02 已受理（1357/1358）：`drawing.py` 三类 basis、`closure.py` 三类核数就位。T04 已交候选（`dispatch/DRW-0048/T04/`，评审中）：`doctor.preflight` 与 `worker.py` 的 `--dispatch-target` 已实现。
- **T04 的清单消费契约（你必须在 D-04 里对上，别自创）**：`src/codist/worker.py` 的 `_dispatch_route` 读 `dispatch/M9/redispatch-list.json`，要求：
  - 顶层是 **JSON 数组**，每个元素是对象；
  - 必含 `drawing_id`（字符串）、`task_id`（字符串）、`revision`（整数）；
  - 按 `(drawing_id, task_id)` **恰好一条**命中；`revision` 必须等于督导当前激活的图纸版本与 current 任务版本，否则拒；
  - 清单**不授予 current 写权**，不能与 `--target` 并用（互斥已在 worker 里实现，你只测）。
  - 清单路径本身会被校验为仓内固定路径且拒绝符号链接/junction 重定向（T04 已做）；你只要**按该路径写**，不要另造路径。
- **T04 已落地、现役的口径（供你对齐，不要改它）**：`worker run` 在选组/探通道**之前**会跑 `doctor.preflight`，失败即拒（`E_FIELD_OUT_OF_RANGE`）、不起通道、不写 `dispatch.*`；`write-set-margin` 只治理 `src/codist/<module>.py`，测试文件不参与行限判定——所以你的新测试文件不会被行数门禁自锁。

## 要做的事（严格按图）

1. **`src/codist/flow_model.py`**：`BLOCK_CODE_TABLE@1` 保持八码；新增 `@2` 增任务级 `BLOCK_NO_ROUTE`（第九码，仅 task scope 容许）；未知版本/缺版本的第九码一律拒（`E_FIELD_OUT_OF_RANGE`），历史 @1 原样可读。档四覆盖要逐码成组变更。
2. **`src/codist/supervisor_judge.py`**：消费显式版本；裁决「重派守卫」——只准具有**现行 current 写权**的确切任务重派，历史激活不代替授权；提供同源简报数据（清单 + 简报 + 事件一致）；**不写 current**（督导按既有能力入口写）。
3. **新建 `dispatch/M9/redispatch-list.json`**（D-04，数据交付）：按图号、任务号排序；逐项列 `drawing_id`/`task_id`/`revision`、写集摘要、阻塞码与码表版本、以及**拒绝理由或建议动作**。字段名按上面契约的三个必含键 + 你自己在图纸散文范围内定的其余键（在 `draft.md` 里逐字段列出并说明理由，T04 消费端只读三个必含键）。这份清单是**判据与简报的同源数据**，不得授予 current 写权。
4. **新建 `tests/test_m10_redispatch.py`**（离线、固定时钟），方法名**逐字**按 AC-216 / 图纸：
   - `test_explicit_redispatch`（c1）：从 `worker run --dispatch-target <DRW>/<T>` 消费清单 → `supervisor_judge` 裁决 → 只有现行 current 写权的确切任务可重派；历史激活不代替授权。
   - `test_redispatch_guards`（c2）：已关图 / 已受理 / 写集漂移 三项各自拒，逐项断言 `E_FIELD_OUT_OF_RANGE`；REQ-56 冻结与既有里程碑收口事实不改。
   - `test_block_no_route`（c3）：`@2` 正例接收第九码（task scope），任务子集与每码档四覆盖正确，清单/简报/事件一致。
   - `test_flags_mutually_exclusive`（c4）：真实 `worker run` 同时给 `--dispatch-target` 与 `--target` → `E_FIELD_OUT_OF_RANGE`，文案明确二选一。
   - `test_v1_readable_and_unversioned_ninth_code_rejected`（c5）：回放无扩展的历史八码原样可读；缺版本/@1 附第九码/未知版本三个负例只断言 `E_FIELD_OUT_OF_RANGE`。
   - `test_` 整包 `tests.test_m10_redispatch` 退出 0（c6）。

## 硬规矩（违反任何一条本轮作废）

1. **只写四个路径**：`src/codist/flow_model.py`、`src/codist/supervisor_judge.py`、`tests/test_m10_redispatch.py`、`dispatch/M9/redispatch-list.json`（外加你自己的 `draft.md`/`blocked.md` 与 `run/`）。`drawings/`、`ledger/`、`prd/`、`arch/`、`reviews/`、`run/supervisor/`、`src/codist/worker.py`、`src/codist/doctor.py` 一律不碰；不 Git。
2. 不伪造证据；不手改账本/REGISTRY/图纸机器块；没跑的测试不许写成已跑。
3. **两段式**：本轮只写 `dispatch/DRW-0048/T03/draft.md`（首行 `STATUS: draft`），**不许创建 `report.md`**；评审 `astra-r1.md` 落盘后由督导另派。
4. 不建宿主 Goal；写完 draft 立即 idle。
5. 不跑全量 `unittest discover`。
6. 证据落盘 `dispatch/DRW-0048/T03/run/NN-*.out`（`2>&1`），draft 里给命令/退出码/路径。
7. **越界即停**：若某条判据必须改写集外文件才能实现（例如 `worker.py` 的清单消费行为要改），写 `blocked.md` 说清缺哪个 seam，不要改。

## 证据命令（全跑，退出码写进 draft.md）

本机 `py -X utf8` 可用；若返回 112 `No installed Python found!`，改用 `%LOCALAPPDATA%\Programs\Python\Python312\python.exe`（T04 用的就是它），并在 draft 里注明。

```bat
<py> -X utf8 -m unittest tests.test_m10_redispatch.Redispatch.test_explicit_redispatch -v
<py> -X utf8 -m unittest tests.test_m10_redispatch.Redispatch.test_redispatch_guards -v
<py> -X utf8 -m unittest tests.test_m10_redispatch.Redispatch.test_block_no_route -v
<py> -X utf8 -m unittest tests.test_m10_redispatch.Redispatch.test_flags_mutually_exclusive -v
<py> -X utf8 -m unittest tests.test_m10_redispatch.Redispatch.test_v1_readable_and_unversioned_ninth_code_rejected -v
<py> -X utf8 -m unittest tests.test_m10_redispatch -v
<py> -X utf8 -m codist drawing check --stage list drawings/DRW-0048.md
git status --porcelain -- src/codist/flow_model.py src/codist/supervisor_judge.py tests/test_m10_redispatch.py dispatch/M9/redispatch-list.json
```

开工前先确认自己在图内：`<py> -X utf8 -m codist drawing check --stage list drawings/DRW-0048.md` 退出 0 才动代码。

## draft.md 格式

```
STATUS: draft

## 改动
## BLOCK_CODE_TABLE@2 的第九码与 scope
## 重派清单形状（逐字段；含三个必含键与其余键的理由）
## 证据（表格：Case / 命令 / 退出码 / 输出文件）
## 写集（git status 原始输出 + 没碰什么）
## 还没做（评审由督导另派）
```

## 禁区提醒

- 不改 `worker.py`/`doctor.py`（T04 写权）、`drawing.py`/`closure.py`（T02）、`grant.py`/`ledger_shapes.py`（T01）；不改 `flow_model` 既有八码语义（@1 必须原样可读）。
- 不写 `current_task`、不改计划、不改里程碑。
- 已知存量：`arch check` 仍红（棘轮），与本班无关；不许为变绿改基线/删代码。
