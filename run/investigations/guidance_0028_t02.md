# DRW-0028 T02（非常规派工：督导直写提示词）：四条门跑绿就放行

## 0. 起点（先读完再动手）

- T01 已验收（`task.accepted`），本图进入 T02：**非常规派工的提示词由督导直写**，
  机器只校验三轴合法性与完整禁改清单（非法三轴、削弱禁改清单一律拒派），并把实际提示词路径与内容哈希记进派发事实。
- 本任务写集：`src/codist/supervisor_preview.py`（现 392 行，硬上限 400）与 `tests/test_supervisor_preview.py`。
- 上一轮的教训（写在这里避免重犯）：受审 diff 现在只剩本图自己的文件，**若评审指向不在本任务写集里的文件，
  不要 `propose(repair)`、不许去改**，在报告里写明「该路径不在本任务写集」并按 P2 交督导落账，然后照常收尾。

## 1. 本轮要做的事

1. 重跑四条门并如实记录退出码：`C-01` 保留历史红证（退出 `1`），`C-02`–`C-04` 应全为 `0`。
2. 红步骤证据行写成严格六列，照这一行的形状抄（列序不许变、不许加列）：

   `| C-01 | red | <命令原文> | 1 | run/01-C-01.out | <64 位 sha256> |`

   证据格只写 `run/01-C-01.out`，不写裸文件名、不写带 `dispatch/` 前缀的整条路径；
   同一行只许出现一个整数格（退出码），不许加步骤序号等第二个整数。
3. 跑**一轮 baseline 评审**，**命令必须带当时的时刻**：`--at <带时区 ISO-8601>`；不带会被字段越界拒绝（缺 `at`）。
4. 结论不是 `fail`（P0 与 P1 为零）就直接发 `READY_TO_ACCEPT`；报告里把开放 P2 逐条列出交督导落账。
5. 若评审开出落在本任务写集内的 P1：修掉、重跑四门、再起下一轮 delta 复审；复审被工具拒收就 `propose(continue)` 停手。

## 2. 本轮不许做

- 不许改 `review_lenses.py`、`review_debt.py`、`review.py`、`review_schema.py`、`submit.py`、
  `supervisor_wake.py`、`worker_prompt.py`、`supervisor_brief.py`、图纸、账本、注册表、评审记录。
- 不许把「开放 P2 才算过」写回判据，不许伪造评审结论，不许改既有用例断言。
- 不许让 `supervisor_preview.py` 超过 400 行。
- 不许执行任何 Git 写操作——提交由督导做。

## 3. 必报

- 四条门各自的退出码与证据文件名；`supervisor_preview.py` 的实测行数。
- 本轮评审记录路径、`mode`、P0 与 P1 与开放 P2 的计数、结论。
- 开放 P2 逐条清单（编号、文件与行、一句话现象）。
- 若评审指向写集外文件：写明是哪条、为什么不属于本任务。
- 收尾状态（`READY_TO_ACCEPT` 或仍有阻断）与阻断的具体断言。

## 只读引用

- drawings/DRW-0028.md
- reviews/P2-DEBT.json
- src/codist/supervisor_preview.py
- tests/test_supervisor_preview.py
