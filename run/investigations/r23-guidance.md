# R23：只修 R22 评审新报的 2 条 P2 与 1 条 P3，已验收部分一条不回退

## 0. 起点

R21 报的 3 条 P2 在 R22 已修完并全绿（`ledger_view` 的图纸归属过滤、整图预览共享一次欠账快照、`supervisor_loop` 的失败出口关描述符，五个门禁与回归都过）。本轮清单只追加 R22 评审记录的 3 条（记录号见文末只读引用）：2 条 P2 必须清零，1 条 P3 一并修掉。上一轮改过的文件、断言强度、用例数量一律保留。

## 1. 两条 P2 与改法要求

1. **F-01（P2）`src/codist/ledger_view.py` 第 181 行**：评审请求的事件形状里，受审工件路径是随包带上的（形如 `dispatch/DRW-0001/T01/code-bundle.json`），但事件不带 task_id；上一轮的归属过滤只看了事件对象、派工映射与图纸标识，没看这条路径，于是"缺 task_id 但路径明确指着别的图"的条目仍会把本图的自评轮数打成未知。
   - 要求：把受审工件路径也算作**可证的图纸归属**——从中取出图纸与任务，只要能唯一落在一张图上就按该图归属，不属于本图的条目不计入歧义、不影响本图轮数；只有路径缺失或指向不明时才保留任务歧义。
   - 新增用例（`tests/test_ledger_view.py`）：让另一张图的评审请求只带受审工件路径、不带 task_id，投影本图一个从未评审过的任务时，自评轮数必须是 0、歧义计数必须是 0；再用路径缺失的条目反向证明歧义分支仍生效。

2. **F-02（P2）`src/codist/supervisor.py` 第 231–234 行与 `src/codist/supervisor_loop.py` 第 42 行、第 86 行**：预览子命令先打开项目根句柄，再构造预览服务；根句柄打开失败时，非缺失的故障被包成"参数越界"（默认错误码），子命令只把内部故障映射成退出码 3，于是权限或介质类故障被报成参数错误（退出 2），与打开图纸时的同类故障不一致。
   - 要求：在**根句柄边界**把两类失败分开——路径不存在、不是目录这类无效输入仍按输入错误（退出 2）；其余 `OSError`（权限、介质、句柄耗尽等）一律按系统故障（退出 3）。子命令侧只做映射，不许把分类逻辑复制一份到 CLI。
   - 新增用例：注入"合法根路径但打开句柄抛 `EIO`"的夹具，断言退出码为 3 且错误码为内部故障；再补一条"根路径不存在"的用例，断言仍是退出码 2。

## 2. 一条 P3 与改法要求

3. **F-03（P3）`src/codist/review_lenses.py` 第 252 行与第 256 行**：作答提示写的是"verified 行不得出现 defect 键""not-applicable 绝不能带 test 字段"，但机器判据按"值是否为空"验收，于是显式写 `null` 也能过——提示与判据对不上。
   - 要求：按**提示写的契约**收紧判据（键必须整键缺席，不算值），并同步把提示补一句"写 null 也算带了"；两条分支各补一条反例用例，证明显式 `null` 与空串都被拒。只许收紧、不许放宽；若既有夹具里出现显式 `null`，改夹具的写法，不许改断言强度。
   - 该文件必须保持不超过 400 行（现在正好 400），等量替换。

## 3. 收尾

- 重跑五个注册门与既有回归；`C-01` 那条红证据仍用实现之前的历史记录原样保留、按字节复制成本轮副本。
- 按当前工作树重建任务 diff 与受审束，证据路径指向本轮 run 目录并绑定本轮 run 号。
- 回执重写成本轮版本；红证据行保持 `| C-01 | red | 1 | run/01-C-01.out | <历史原件 sha> | 说明 |` 形状。
- 评审：每次评审前在本轮 run 目录下新建一个空目录，把 `TEMP` 与 `TMP` 都指向它；最多 5 次，每次换新目录。
- 行数：`src/codist/ledger_view.py`、`src/codist/supervisor_loop.py`、`src/codist/supervisor.py`、`src/codist/review_lenses.py`、`src/codist/supervisor_preview.py`、`src/codist/worker_prompt.py` 一律不超过 400 行。

## 4. 不许做的

- 不许改上一轮已验收的 `src/codist/supervisor_preview.py` 与 `src/codist/worker_prompt.py` 的既有判据，也不许改它们的既有用例。
- 不许改唤醒模块与通道模块，不许动冷却窗口，不许改 `tests/test_supervisor_wake.py`。
- 不许改图纸、账本、注册表、注册确认。
- 不许为了让用例通过而放宽任何校验；不许伪造评审记录或结论；不许启用宿主长程目标或自循环；回执写完就收尾。

## 5. 必报

- 三条发现各自的修复点（文件、行号、改法一句话）与新增用例名。
- 五个门的退出码与输出文件名；`codist.arch check` 输出原文（`findings` 必须为空）。
- 受审束与 diff 的 sha、预检输出原文（含本轮 run 号）。
- 评审记录路径、结论、逐条发现计数、独立性那一行原文。

## 只读引用

- reviews/D-5036cdf796e04961bc8b57cb8f372102.json
- src/codist/ledger_view.py
- src/codist/supervisor.py
- src/codist/supervisor_loop.py
- src/codist/review_lenses.py
- tests/test_ledger_view.py
- tests/test_supervisor_preview.py
- tests/test_review_lenses.py
