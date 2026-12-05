# DRW-0056/T03 · R41 施工合同（入口接线、注册证据复核、旧路径退役）

本班职责：按图纸 `DRW-0056` rev4 的 **T03** 完成“接通正式入口、复核注册证据并退役旧路径”，
让 8 条验收用例 C-01…C-08 在**真实入口**上全绿，且不越任何预算。仓库根：`F:\codist`。

**先读**：`drawings/DRW-0056.md` 第 17–25 段（T03 三项要求 + 回填与退役计划）、
第 543–645 行（T03 的 8 个 step 与验证点）、第 646–700 行（D-01/D-02 交付形状与预算）。

## 0. 环境（照抄）

```powershell
cd F:\codist
New-Item -ItemType Directory -Force -Path F:\codist\.tmp | Out-Null
$env:TEMP='F:\codist\.tmp'; $env:TMP='F:\codist\.tmp'
$env:PYTHONPATH='src'
E:\python\python.exe -X utf8 -m unittest tests.test_doc_review_run
```

不设 `TEMP`/`TMP` 会看到成片 `PermissionError [WinError 5]`（沙箱拒绝 `os.link`/`os.replace`），
**不是产品缺陷**，不要去修；这类红由督导在真实 shell 复跑判定。

## 1. 第一步必须是“缺口审计”，不许直接改代码

T02 的重构已经把一部分 T03 能力顺带做出来了。开工先交出这张表（`report-r41.md` §1），
每一行都要 `file:line` 证据：

| T03 要求（图纸出处） | 现状：已满足 / 部分 / 未做 | 证据 | 缺口 |
|---|---|---|---|

至少要覆盖这 6 条：

1. `review run --type <非 code>` 改走 T02 的文档服务，沿用原安全发布边界（第 19 段）。
2. 启动失败 / 超时 / 非零退出 / 答卷不合格，**逐次**写独立可回读的 fail 尝试报告；耗尽则命令非零（第 19 段）。
3. 回退成功仍保留前次失败，reviewer 指实际成功组（C-03）。
4. 失败**既不占用也不覆盖**正式注册报告路径（C-08）。
5. 共享注册门按受信时点与候选对象重放核对，**不信报告自报**：宿主证明新起外部会话、实际生效只读策略、
   与绑定制品作者/worker 的身份比较；仅探针、无答卷、作者不明、同 worker、只读自报、生产 fake 一律不得声明独立（第 19 段、C-05/C-06）。
6. **退役**旧「只探针」生产路径：探针只保留诊断，`review run --type <非 code>` 不再产出「只探针」的
   可放行报告，**不留可回退开关**；无历史回填（第 25 段、C-07）。

审计结论若为“T03 已全部满足”：**不许为了交差改代码**，直接写报告（含逐条证据 + 8 条用例实测输出）收工。

## 2. 只补缺口，且必须守预算

| 文件 | 现状 | 上限 | 备注 |
|---|---|---|---|
| `src/codist/review.py` | 2090 | **2090** | 图纸 D-01 要求“全程净增 ≤0”（T01 不写、T03 替换旧分支）——改它只能**净减或持平** |
| `src/codist/review_checks.py` | 1808 | 1817 | 只剩 9 行余量；D-02 要求净增 ≤0 |
| `src/codist/doc_delta.py` | 390 | 400 | 只剩 10 行 |
| `doc_facts` 391 / `doc_materials` 399 / `doc_review` 367 / `doc_snapshot` 372 | | 400 | 最紧的是 `doc_materials` 1 行、`doc_facts` 9 行 |
| `review_store.py` | 1163 | 1202 | |
| `review_model.py` 616 / `milestones.py` 874 | | 616 / 948 | |

**不许**：压行（一行多语句）、删注释/docstring、抬高上限、改 `arch/ratchet.json`、改预算断言。
余量不够就把旧分支的**删除量**拿来抵（退役本来就该净减），别往紧模块里塞新代码。

## 3. 硬规矩

1. 不动账本、图纸、ARCH、`reviews/`、`arch/REGISTRY.json`；不 commit；不跑 `codist.arch register`。
2. **不碰 DRW-0058 的在途文件**：`src/codist/cross_dispatch_prior.py`、`src/codist/dispatch.py`、
   `src/codist/submit.py`、`tests/test_m10_cross_dispatch.py`（那是另一张图的 WIP，动了会互相踩）。
3. 不改测试断言。若审计认为某条断言与图纸不符，**停手写 `blocked-r41.md`**（指出哪条断言、与图纸哪一段冲突、建议怎么改），由督导裁定。
4. 不许把测试跳过 / 标记 expected-failure / 加特判来“转绿”。
5. 真实只读验收若需要授权：C-01…C-08 都是**离线**用例（原生适配器 runner 接缝替换外部进程），
   不得为此发起真实外部评审调用；不得因为“想验证得更真”去花钱。
6. 每项最多试 2 次；不成就写 `blocked-r41.md`。
7. 不开宿主 Goal / Stop-Hook。

## 4. 收口判据（全绿才算收工）

| 判据 | 要求 |
|---|---|
| 8 条验收 | `tests.test_doc_review_run.DocReviewRun.test_four_document_types_execute_then_register` 等 C-01…C-08 全 OK |
| 全量 | `tests.test_doc_review_run` → `Ran 38 tests … OK` |
| m6 | `tests.test_m6_review` → 66 项 OK |
| 5 组回归 | `tests.test_review_channel tests.test_review_run_path tests.test_milestones tests.test_review_model tests.test_milestones_confirm` → 93 项 OK |
| 预算 | 上表逐项复量，且 `review.py` 净增 ≤0 |
| 分层 | `E:\python\python.exe -X utf8 -m codist.arch check arch/ARCH-0001.md --root .` 通过 |
| 空白 | `git diff --check -- src/codist tests` → exit 0 |

## 5. 本轮自评审（全绿之后做，不许跳过）

```powershell
E:\python\python.exe -X utf8 scripts/review.py --prompt-file dispatch\DRW-0056\T03\review-task-r41.md --out dispatch\DRW-0056\T03\astra-r41.md --model gpt-6.2-astra --effort high --repo .
```

自评审提示词由你写 `dispatch/DRW-0056/T03/review-task-r41.md`：说明改动范围（`git diff` 文件清单）、
要审的点（旧路径是否真的退役、有无可回退开关、独立性判定是否可被报告自报绕过、失败落点是否会覆盖正式报告、
预算是否靠压行达成）、“只读、不要跑测试套件”。
**P0/P1 必须修到 0**；P2 逐条说明“已修/不修及理由”。评审结论落盘后才写报告。

## 6. 报告（`dispatch/DRW-0056/T03/report-r41.md`，首行写 `STATUS: done`）

1. 结论一行：8 条验收是否全绿；审计结论是“缺 X 补 X”还是“已满足未改代码”；评审 P0/P1/P2 计数。
2. §1 的缺口审计表（逐条 `file:line`）。
3. 补了什么、删了什么：退役了哪条旧分支（贴删除前后 `git diff` 片段），为什么这等于“不留可回退开关”。
4. 预算复量：`review.py` 改前/改后行数，其余 7 个模块行数。
5. 证据：收口判据每条的命令尾部输出；评审输出路径与 P0/P1 处理结果。
6. 明确：未改断言、未改上限、未 commit、未碰 DRW-0058 在途文件。
