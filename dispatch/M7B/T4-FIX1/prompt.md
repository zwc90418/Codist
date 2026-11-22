# M7B T4-FIX1：关闭 astra r2 的 7 P1 / 4 P2，自审到 pass 并提交

仓库 `F:\codist`。上一轮 agy 已把 T4 代码写在**工作树**（未提交），`HEAD=e672b80`。先读：

- `dispatch/M7B/T4/review/codex-r2.md`（本轮唯一评审依据，P0=0 / P1=7 / P2=4 / fail）
- `docs/M7B-IMPACT-ALIGNMENT-DESIGN.md` §3 任务 `T4`（189–212 行）
- 工作树里 T4 的改动：`src/codist/alignment.py`（新增）、`tests/test_alignment_flow.py`（新增）、`src/codist/{impact_points,arch_impact,closure,drawing_prd,drawing,drawing_schema,declarations}.py`、`docs/DRAWING-CODES.md`

## 写集与禁区

写集：上面这些 T4 文件 + `tests/**`（只改 T4 相关夹具/断言）+ `dispatch/M7B/T4/**`、`dispatch/M7B/T4-FIX1/**`。

禁区：`prd/**`、`arch/**`、`drawings/**`、`ledger/**`、`reviews/**`、`docs/TODO.md`、其他 `dispatch/` 目录。

## 要做的事

逐条修 r2 的 7 个 P1 与 4 个 P2。每条都要有**能复现的回归**（真实对象或最小夹具），修法取改动面最小的一种。要点（以 r2 原文为准）：

P1：

1. `alignment.pending` 不能用"钉当前 PRD 且无 repair 理由"当 align 证据——受理普通 build 会误清整图；同一图新增 align+build 时也不应互相解冻。按"任务自己的 kind/认领"判定，不靠 `drawing.py:811` 的落账内容猜。
2. `pending` 必须核对 align 任务**覆盖哪项变化**：只认领锥外 REQ/AC 的 align 不得清掉锥内未对齐项。
3. `impact_points` 对"不强制 @2 的版本对"上的 `complete` 记录，校验不过（如缺 `rationale` 的 `E_IMPACT_SHAPE`）也必须全冻结 `E_ALIGNMENT_REQUIRED`，不能因为码不在 `CONE_BLOCK_CODES` 就放行。
4. `complete` 分支的 grant 放行必须晚于 pending 交集判定：命中普通 build 的授权不能跳过对齐。
5. `drawing_closed=True` 不能绕过"记录缺失/校验不过/非 complete"的全冻结。
6. 收敛动作要包含 `milestone_confirm`（有 PRD 改动但无记录时，确认本身必须放行，走既有 hold 语义而不是 `E_IMPACT_HOLD`）。
7. `absent_symbol` 必须覆盖 `if True:` 等嵌套作用域里的定义（用 `ast.walk` 而不是只看模块顶层）。

P2：

1. 全锥 modules 在"只剩某图 pending"时应只保留该图相关模块，不要把已对齐图的模块继续冻结。
2. 既有图升版检查只针对**本次新增/修改**的 REQ/AC，不因历史认领报错。
3. `retires=[{"kind":[]}]` 必须返回 `E_ALIGN_RETIRE_REQUIRED`，不能抛 `TypeError`。
4. `absent_file` 的 `is_symlink()` 必须检查原路径（先判链接再 resolve），悬空链接也算"仍存在"。

若某条经复核确属过度工程或不成立，写进回执的 `rejected-overengineering` 并给真实反例；不要静默跳过。

## 自审（本轮由你自己拉评审）

- 写 `dispatch/M7B/T4-FIX1/review-task-r1.md`（紧凑：只列改动文件 + T4 五条设计 + 要求 P0..P3 与 CONCLUSION，不要让评审读全仓）。
- 运行：`$env:HTTP_PROXY='http://127.0.0.1:7897'; $env:HTTPS_PROXY='http://127.0.0.1:7897'; $p=Get-Content <task> -Raw -Encoding UTF8; $p | codex exec --skip-git-repo-check -m gpt-6.2-astra -c model_reasoning_effort="high" -s read-only -C F:\codist -o dispatch/M7B/T4-FIX1/review/codex-r1.md -`
- **超时保护**：单轮评审若 15 分钟没有写出非空结果，杀掉 codex 进程重开一次；连续两次失败改用 `-m gpt-6.2-sol`，并在回执注明。
- 有 P0/P1/P2 就修→复审（r2、r3…），最多 4 轮；P3 只记录。
- 评审原文必须落盘 `dispatch/M7B/T4-FIX1/review/codex-rN.md`，回执逐轮引用。

## 验收（必须实跑）

Python 用 `C:\Users\cui\AppData\Local\Programs\Python\Python312\python.exe`，`$env:PYTHONPATH='src'`：

- `python -m unittest tests.test_alignment_flow tests.test_arch_impact_gate tests.test_milestone_hold tests.test_drawing_amend tests.test_layers` → 0
- `python -m codist.arch check arch/ARCH-0001.md` → 0（`alignment.py` ≤ 340 行；`closure.py` ≤ 1440）
- `python -m codist.impact_cone check` → 0
- 全量一次：`python -m unittest discover -s tests -t .` → 0 failures / 0 errors

## 提交

评审 P0/P1/P2=0 后，自己 `git add` 精确路径并提交（不要把 `docs/TODO.md`、`drawings/DRW-0016.md`、其他 `dispatch/` 带上；不要 `git add -A`）。提交信息：

`M7B T4：对齐流、kind:align 与 retires 谓词（astra r? pass）`

报告里写提交哈希。

## 回执

`dispatch/M7B/T4-FIX1/report.md`：`STATUS: done|partial`；每条 P 的修法与回归用例；每轮评审的 `P0=n P1=n P2=n P3=n` 与 `CONCLUSION:`；实跑命令+退出码；全量汇总行；提交哈希；`rejected-overengineering` 与未决项。
