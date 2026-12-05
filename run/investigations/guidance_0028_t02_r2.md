# DRW-0028 T02（第 2 轮）：只修一条 P1，其余交债

## 0. 起点（先读完再动手）

- 本任务是同一任务的重派轮。上一轮（另一次派发，已结束）四门全绿、写集零越界，三轮自审修掉 8 条问题；
  第 3 轮仍开 1 条 P1 与 2 条 P2，worker 按自审轮数上限收尾，所以本轮是**接着修**，不是重写。
- 唯一阻断项：`src/codist/supervisor_preview.py` 里那条以冒号结尾、后面跟一组路径的 YAML 声明
  （现由 `_YAML_BLOCK_DENY` 识别），若冒号后只有注释或空行、下一行才用方括号写列表，
  逐项完整性核对会被整段跳过。
- 本轮只准修它：**凡识别到该类声明却解析不出任何条目，一律按不合格拒收**（fail-closed），
  不要去支持那种方括号写法、也不许降级成提示。
- 另外 2 条 P2 **本轮不修**，在收据里逐条列进交督导落账的清单：
  ① `src/codist/supervisor_preview.py:22,300-302` 同一分句里的并列只读动词没拆开，`read` 后面的受保护路径仍会误拒派；
  ② `src/codist/supervisor_preview.py:22` 逗号分句前瞻会把首段与 `read`、`check` 同名的路径切断而漏拒。
- 行数几乎顶死：`src/codist/supervisor_preview.py` 实测 399 行，硬上限 400。最省改法是
  **去掉「没解析出条目就跳过」这个分支**、让核对无条件执行，通常净增 0 行；要加行就先在同文件里等量压缩，
  绝不许超 400 行。

## 1. 本轮要做的事

1. 先在 `tests/test_supervisor_preview.py` 加一条回归用例：构造「冒号后只有注释、下一行才是方括号列表」
   的督导直写提示词，断言派发被硬拒（`BLOCK_WORKER_DENYLIST`）且零派发事实落账。
   **此时不改实现**，先实跑一次捕获失败，输出存到 `run/` 下（形如 `07-C-05.red.out`），作为这条新用例的红证。
2. 再改实现让该形态 fail-closed，重跑同一条用例，应退出 `0`，输出另存一份（形如 `08-C-05.out`）。
3. 重跑图纸登记的 `C-01`–`C-04` 四条门，退出码如实记录。`C-01` 仍是历史红证（退出 `1`、
   证据文件修改时间必须早于本轮实现改动、内容不得改写）。
4. 跑 `codist.arch check` 与 `tests.test_supervisor_preview` 全模块回归，记录退出码与实测行数。
5. 跑**一轮 baseline 评审**（本轮是新的派发，不是增量复审），`--at` 必须带当时的带时区 ISO-8601 时刻；
   不带会被字段越界拒收。
6. P0 与 P1 清零就发 `READY_TO_ACCEPT`；报告里把 2 条 P2 逐条列出（编号、文件与行、一句话现象）交督导落账。

## 2. 本轮不许做

- 不许动那 2 条 P2 之外的任何行为改动；不许改既有用例的断言。
- 不许改 `supervisor_wake.py`、`worker_prompt.py`、`review_lenses.py`、`review_debt.py`、`review.py`、
  `submit.py`、图纸、账本、派发事实、评审记录。
- 不许让 `src/codist/supervisor_preview.py` 超过 400 行。
- 不许执行任何 Git 写操作——提交由督导做。
- 评审若指向不在本任务写集里的文件：不要改、也不要 `propose(repair)`，在报告里写明「该路径不在本任务写集」，
  按 P2 交督导落账，然后照常收尾。

## 3. 必报

- 两条新用例（红/绿）的命令、退出码、证据文件名；四条门的退出码与证据文件名；实测行数。
- 本轮评审记录路径、`mode`、P0 与 P1 与开放 P2 的计数、结论。
- 开放 P2 逐条清单（编号、文件与行、一句话现象）。
- 收尾状态（`READY_TO_ACCEPT` 或仍有阻断）与阻断的具体断言。

## 只读引用

- dispatch/DRW-0028/T02/report.md
- drawings/DRW-0028.md
- reviews/P2-DEBT.json
- src/codist/supervisor_preview.py
- tests/test_supervisor_preview.py
