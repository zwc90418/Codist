# DRW-0028 T01（收尾轮·第 2 次）：外来文件已从 diff 里清出去，本轮只审你自己的三个文件

## 0. 起点（先读完再动手）

- 上一轮 baseline 评审的唯一 P1 落在 `review_lenses.py:329`：它是**独立修复图 DRW-0036 的代码**，
  因为那些改动一直没提交、被卷进了本任务的受审 diff，评审就照着整棵工作树挑错。
  该文件不在本任务写集，上一轮的 worker 没有越权去改它——这是对的。
- 督导已处置：把 M9 修复链（DRW-0031 到 DRW-0036）的已验收代码与记录分三笔提交进 Git；
  现在工作区里只剩本任务自己的三个文件（`supervisor_preview.py`、`supervisor.py`、`test_supervisor_preview.py`），
  本轮的受审 diff 就是它们。
- 上一轮代码侧本来就达标：五条门全绿、`arch check` 零发现、两个模块 392 与 395 行（≤400）。

## 1. 本轮要做的事

1. 重跑五条门并如实记录退出码：`C-01` 保留历史红证（退出 `1`），`C-02`–`C-05` 应全为 `0`。
2. 红步骤证据行写成严格六列，照这一行的形状抄（列序不许变、不许加列）：

   `| C-01 | red | <命令原文> | 1 | run/01-C-01.out | <64 位 sha256> |`

   证据格只写 `run/01-C-01.out`，不写裸文件名、不写带 `dispatch/` 前缀的整条路径；
   同一行只许出现一个整数格（退出码），不许加步骤序号等第二个整数。
3. 跑**一轮 baseline 评审**，**命令必须带当时的时刻**：`--at <带时区 ISO-8601>`；不带会被字段越界拒绝（缺 `at`）。
4. 结论不是 `fail`（P0 与 P1 为零）就直接发 `READY_TO_ACCEPT`；报告里把开放 P2 逐条列出交督导落账。
5. **若评审又指出不在本任务写集里的文件**（例如 `review_lenses.py`、`review_debt.py` 之类）：
   不要 `propose(repair)`，也不许去改它们；直接在报告里写明「该路径不在本任务写集、属既有图的已验收代码」，
   并把它按 P2 交给督导落账，然后照常收尾。
6. 若评审开出落在本任务写集内的 P1：修掉、重跑五门、再起下一轮 delta 复审；复审被工具拒收就 `propose(continue)` 停手。

## 2. 本轮不许做

- 不许改 `review_lenses.py`、`review_debt.py`、`review.py`、`review_schema.py`、`submit.py`、
  `supervisor_wake.py`、`worker_prompt.py`、图纸、账本、注册表、评审记录。
- 不许把「开放 P2 才算过」写回判据，不许伪造评审结论，不许改既有用例断言。
- 不许让 `supervisor_preview.py` 或 `supervisor.py` 超过 400 行（现 392 与 395）。
- 不许执行任何 Git 写操作——提交由督导做。

## 3. 必报

- 五条门各自的退出码与证据文件名；两个模块的实测行数。
- 本轮评审记录路径、`mode`、P0 与 P1 与开放 P2 的计数、结论。
- 开放 P2 逐条清单（编号、文件与行、一句话现象）。
- 若评审指向写集外文件：写明是哪条、为什么不属于本任务。
- 收尾状态（`READY_TO_ACCEPT` 或仍有阻断）与阻断的具体断言。

## 只读引用

- drawings/DRW-0028.md
- reviews/P2-DEBT.json
- src/codist/supervisor_preview.py
- src/codist/supervisor.py
- tests/test_supervisor_preview.py
