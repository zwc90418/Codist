# DRW-0028 T02（第 4 轮，只补评审）：代码已定稿，跑一轮 baseline 评审收口

## 0. 起点（先读完再动手）

- **本任务代码侧已经达标，不要重做**：上一轮把声明提取层换成单语法白名单后，`src/codist/supervisor_preview.py`
  实测 392 行（硬上限 400）、四门全绿、`codist.arch check` 零发现、全模块回归全绿，并顺手收口了 P2 的 `F-02`、
  按构造消灭了 `F-08`、`F-12`、`F-13`，5 处历史非标准正对照已迁成拒例。
- 上一轮唯一没成的事是**评审发不出来**：评审通道的自检提示词要「只回 OK」、同一次调用又要求「以一段 JSON 回执收尾」，
  两个要求互斥，codex 把两者都写进输出文件 → 回执解析失败。这已由独立图 `DRW-0038` 修好并验收关闭
  （探针第 1 次即通过、该图评审 P0/P1/P2 全零）。所以本轮**不是修代码，是补那一轮评审**。
- 行数纪律不变：`src/codist/supervisor_preview.py` 不许超过 400 行；本任务写集仍然只有它与 `tests/test_supervisor_preview.py`。

## 1. 本轮要做的事

1. 重跑图纸登记的四条门 `C-01`–`C-04`，退出码如实记录。
   `C-01` 是历史红证：**保留 `run/01-C-01.out` 原样**（字节与修改时间都别动，收据里按它现有的 SHA-256 记录），
   不许重跑覆盖——一覆盖，修改时间就晚于实现改动，红证语义就没了。
2. 跑 `codist.arch check` 与 `tests.test_supervisor_preview` 全模块回归，记录退出码与实测行数。
3. 跑**一轮 baseline 评审**（本轮是新派发），`--at` 必须带当时的带时区时刻；P0 与 P1 清零即发 `READY_TO_ACCEPT`。
4. 报告里把开放 P2 逐条列出（编号、文件与行、一句话现象）交督导落账。
5. 红证据行按契约写：严格六列、不许加列；证据格只写 `run/<文件名>.out`（并把该文件放在**本任务目录下的 `run/`**，
   不能写仓库根的 `run/workers/...`，也不能写裸文件名）；同一行只许一个整数格（退出码）与一个 64 位哈希格。

## 2. 本轮不许做

- 不许再改 `src/codist/supervisor_preview.py` 的判据或正则（代码已定稿）。**唯一例外**：评审若开出落在本任务写集内的 P1，
  才许修——修完重跑四门再起下一轮复审。
- 不许碰分句切分那套正则（两条 P2 交债）、`supervisor_wake.py`、`worker_prompt.py`、`review*.py`、
  `channel_adapter.py`、`channel_probe.py`、图纸、账本、派发事实、评审记录。
- 不许为了过用例放宽拒派判据：宁可误拒，绝不许误放。
- 不许伪造评审记录、不许重复发旧评审记录。评审命令失败就把通道、失败分类与探针日志位置写进报告后按协议停手。
- 不许执行任何 Git 写操作——提交由督导做。

## 3. 必报

- `C-01`–`C-04` 各自的退出码与证据文件名；`codist.arch check` 的 `findings`；`src/codist/supervisor_preview.py` 实测行数。
- 本轮评审记录路径、`mode`、P0 与 P1 与开放 P2 的计数、结论。
- 开放 P2 逐条清单（编号、文件与行、一句话现象）。
- 收尾状态（`READY_TO_ACCEPT` 或仍有阻断）与阻断的具体断言。

## 只读引用

- dispatch/DRW-0028/T02/report.md
- drawings/DRW-0028.md
- reviews/P2-DEBT.json
- src/codist/supervisor_preview.py
- tests/test_supervisor_preview.py
