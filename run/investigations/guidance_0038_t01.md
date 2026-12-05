# DRW-0038 T01：让自检提示词只要求一份 JSON 回执

## 0. 起点（先读完再动手）

- 这是独立 repair 图，压栈在最前：**评审通道现在整条不可用**，全仓所有图的评审都停了。
  `DRW-0028/T02` 第 3 轮代码与 47 个用例全绿、`arch check` 零发现，却发不出 baseline 评审，只能 `propose(repair)` 停手。
- 已实测复现的根因：自检提示词要求「只回 OK」，而同一次调用又会追加「以一段 JSON 回执收尾」；
  codex 两个都照做，把 `OK` 换行再跟回执写进输出文件；适配器整份严格 `json.loads` 必然失败，
  判 `receipt_unverifiable`（`terminal=succeeded`、`exit=0`、回执哈希为空）。
- 本任务写集：`src/codist/channel_adapter.py` 与 `tests/test_channel_adapter.py`。只改一句提示词，判定路径一行不动。

## 1. 本轮要做的事

1. 先在 `tests/test_channel_adapter.py` 的 `ChannelAdapter` 用例类里加一个用例，方法名**必须**叫
   `test_probe_prompt_matches_receipt_contract`（图纸门禁命令按这个名字点名）：
   ① 断言下发给模型的自检提示词只要求一份 JSON 回执，不得再要裸文本 OK；
   ② 用假 runner 模拟两种输出文件——干净回执判通过、裸文本后跟回执判失败。
   先不改实现，实跑一次捕获失败（红证），输出存到 `run/` 下。
2. 再把自检提示词改成只要求一份 JSON 回执，与派发时追加的回执契约一致；重跑该用例应退出 `0`（绿证）。
3. 原样跑图纸登记的 `C-03`、`C-04`、`C-05` 三条 `AC-196` case 与 `C-06` 相邻模块回归，退出码如实记录。
4. 跑 `codist.arch check`，记录 `findings` 与 `src/codist/channel_adapter.py` 实测行数。
5. 跑一轮 baseline 评审（新派发），`--at` 带当时的时区；P0 与 P1 清零即发 `READY_TO_ACCEPT`。
   **注意**：评审通道正是本任务要修的东西——若评审仍失败，先确认自检是否已恢复，把探针日志与失败分类写进报告，
   再按协议停手，不要伪造评审记录。

## 2. 本轮不许做

- 不许放宽回执判定：输出文件里除回执外还有别的文字，仍须判失败；不许改成容错截取、按行取最后一段、或剥掉前缀 JSON。
- 不许改 `review.py`、`review_schema.py`、`review_report.py`、`review_debt.py`、`review_channel.py`、
  `channel_probe.py`、`supervisor_wake.py`、`.codist` 下的通道配置、图纸、账本、评审记录。
- 不许改既有用例断言（只许新增）。
- 不许绕过 30000 字符与 65534 字节两个上限，也不许超限时截断提示词硬跑。
- 不许做任何 Git 写操作——提交由督导做。

## 3. 必报

- 红证与绿证的命令、退出码、证据文件名；`C-03`–`C-06` 的退出码与证据文件名。
- `codist.arch check` 的 `findings` 与 `src/codist/channel_adapter.py` 实测行数。
- 新用例断言了哪两件事（提示词形态、两种回执形态的判定）。
- 本轮评审记录路径、`mode`、P0/P1/开放 P2 计数、结论；若评审仍失败，给出失败的通道、分类与探针日志位置。
- 开放 P2 逐条清单（编号、文件与行、一句话现象）。

## 只读引用

- drawings/DRW-0038.md
- src/codist/channel_adapter.py
- tests/test_channel_adapter.py
- run/channel-probes.jsonl
- reviews/P2-DEBT.json
