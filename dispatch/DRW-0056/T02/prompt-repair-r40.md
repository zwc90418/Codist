# DRW-0056/T02 · R40 施工合同（收尾：把 review_checks.py 搬回 1817 行以内）

本班职责：**只做一件事**——让 `src/codist/review_checks.py` 回到硬锚 1817 行以内（现状 1849），
且**不许靠压行、不许删注释**。其余一切保持 R39 结束时的状态。仓库根：`F:\codist`，图纸 `DRW-0056` rev4。

## 0. 背景（先读，别自己重新设计）

R39 的四项修复（#6 夹具重绑、#7 材料预检、#8 断言修订、#3 随之转绿）已完成，
`tests.test_doc_review_run` 只剩**一条**红：

```
AssertionError: 1849 not less than or equal to 1817 : review_checks.py 行数 1849 超过上限 1817
```

这条红**不是**实现缺陷，是预算溢出。R35–R39 为了守住上限已经把代码压成“一行多语句”
并删掉了解释性注释（见 `dispatch/M10/defect-log.md` C3）。**本班禁止继续这个方向**：

- 不许把多行语句继续并成一行；
- 不许删除任何注释或 docstring；
- 不许把 `if …: return …` 写得更紧凑；
- 不许抬高上限（改测试里的 1817 或改图纸）。
- 已存在的历史压行**不要回填**（回填会把文件撑到 2000+ 行，本班不做那件事）。

## 1. 环境（照抄）

```powershell
cd F:\codist
New-Item -ItemType Directory -Force -Path F:\codist\.tmp | Out-Null
$env:TEMP='F:\codist\.tmp'; $env:TMP='F:\codist\.tmp'
$env:PYTHONPATH='src'
E:\python\python.exe -X utf8 -m unittest tests.test_doc_review_run
```

不设 `TEMP`/`TMP` 会看到成片 `PermissionError [WinError 5]` 假错误，不是产品缺陷。

## 2. 唯一允许的手法：搬移（不是压缩）

`review_checks.py` 现在是“门禁 + 编排 + 兼容层”三重角色（defect-log C2）。
本轮只做**把一整块职责搬到已有模块**，纯搬移、零行为变化：

1. 候选块（按优先级，自己判断哪个能干净搬走）：
   - `_preflight_exec_materials`（约 1458–1494，37 行）——文档收据/材料预检，属于 `doc_*` 的职责；
   - `_verify_prior_node`（约 1630–1717，88 行）——前驱节点核验；
   - `document_receipt_inputs`（约 1759–1849，91 行）——收据输入装配。
2. 目标模块的余量（**硬性**，不得超过）：

   | 模块 | 现状 | 上限 | 余量 |
   |---|---|---|---|
   | `doc_delta.py` | 336 | 400 | **64** |
   | `doc_review.py` | 367 | 400 | 33 |
   | `doc_snapshot.py` | 372 | 400 | 28 |
   | `doc_facts.py` | 391 | 400 | 9 |
   | `doc_materials.py` | 399 | 400 | 1 |

   `doc_delta.py` 余量最大，优先它。
3. **`review_checks.py` 必须净减 ≥ 32 行**（1849 → ≤1817），目标 ≤1815 留 2 行余量。
4. 反向依赖禁令：`review_checks` 是 `doc_delta` 的上层，搬过去的代码**不许**再 import `review_checks`
   （会成环）。若该块依赖 `review_checks` 内部的 `_stale`/`_finding` 之类，用**注入**处理：
   把这两个小函数作为参数传进去，或让被搬的函数直接返回 `findings` 列表交给调用点合并。
   **不许**为了省事在 `doc_delta` 里复制一份 `_stale`/`_finding`。
5. 若某个候选块搬起来必然成环或必然改行为，**换下一个候选**，别硬搬；在报告里说明为什么放弃。
6. 兼容：若测试/其它模块按旧位置引用被搬走的符号，在 `review_checks.py` 留一行委托
   （`xyz = doc_delta.xyz`），并在报告里列明保留了哪些旧名（R12：已发布契约不得原地删语义）。

## 3. 硬规矩

1. 不动账本、图纸、ARCH、`reviews/`、`arch/REGISTRY.json`；不 commit；不跑 `codist.arch register`。
2. 不碰 0058/T03 在途文件：`cross_dispatch_prior.py`、`dispatch.py`、`submit.py`、`tests/test_m10_cross_dispatch.py`。
3. **不改任何断言、不改任何测试**（本班唯一例外：无）。若发现必须改测试才能过，停手写 `blocked-r40.md`。
4. 不许把失败测试跳过/标记 expected-failure 来“转绿”。
5. 每项最多试 2 次；不成写 `blocked-r40.md`（试过哪些块、卡在哪个环/哪条规则、下一步）。
6. 不开宿主 Goal / Stop-Hook。
7. 除搬移涉及的 import、被搬函数本体、以及一行委托外，**不许动 `review_checks.py` 的其它行**——
   `git diff` 只应看到“删掉一块 + 加一行 import/委托”。

## 4. 收口判据（全绿才算收工）

| 判据 | 要求 |
|---|---|
| `tests.test_doc_review_run` | `Ran 38 tests … OK`（含那条预算测试） |
| `tests.test_m6_review` | 66 项 OK |
| 5 组关联回归（`tests.test_review_channel tests.test_review_run_path tests.test_milestones tests.test_review_model tests.test_milestones_confirm`） | 93 项 OK |
| 行数 | `review_checks.py` ≤ 1817；被搬入的模块 ≤ 各自上限 |
| `git diff --check -- src/codist tests` | exit 0 |

## 5. 本轮自评审（全绿之后做，不许跳过）

```powershell
E:\python\python.exe -X utf8 scripts/review.py --prompt-file dispatch\DRW-0056\T02\review-task-r40.md --out dispatch\DRW-0056\T02\astra-r40.md --model gpt-6.2-astra --effort high
```

自评审提示词由你写：说明本轮只做搬移、要审的点（是否零行为变化、是否有隐藏成环、
是否靠改测试或加特判过线、旧符号兼容是否完整）、“只读、不要跑测试套件”。
**P0/P1 必须修到 0**；P2 逐条说明“已修/不修及理由”。评审结论落盘后才写报告。

## 6. 报告（`dispatch/DRW-0056/T02/report-r40.md`，首行写 `STATUS: done`）

1. 结论一行：38 项是否全绿、评审 P0/P1/P2 计数、`review_checks.py` 搬后行数。
2. 搬了什么：源行号 → 目标模块与函数名；为什么选它；怎么证明**零行为变化**（哪些测试覆盖它）。
3. 依赖方向证据：`doc_delta` 没有 import `review_checks`（贴 `grep` 结果）。
4. 保留的旧符号/委托清单。
5. 证据：五条判据的命令尾部输出；自评审输出路径与 P0/P1 处理结果。
6. 明确：未改测试断言、未改上限、未 commit、未碰 0058/0059、未删注释。
