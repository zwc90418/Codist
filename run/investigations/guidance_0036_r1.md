# DRW-0036 T01（第 1 轮）：把 delta 复审的契约说清、把拒收说具体

## 0. 起点（先读完再动手）

- `DRW-0031/T01` 第 6 轮修完评审开出的 P1 之后，要跑第 2 轮 **delta 复审**：主通道连续 5 次产出完整结构化 JSON，
  每次都被 `review_lenses._delta` 拒收，原因一律是「旧未结 finding 被替换而不是核对：F-01」；
  备通道固定 `E_FIELD_OUT_OF_RANGE`。于是「评审开发现 → 修 → 复审」这条收敛路径断掉，每轮修复只能重开新派发走 baseline。
- 校验本身是对的：旧未结 finding 被模型改写才拒收。错在两处：**提示词没写「七个字段必须逐字保留」**，
  和**拒收信息不点名哪个字段变了**。
- 本任务只改镜头模块这两处，七字段逐字比对的强度一点不放宽；文件硬上限 400 行（现在 398）。

## 1. 本轮要做的事

1. 先在既有镜头用例文件里加两条用例并跑出红灯：
   - 改旧未结 finding 的 `message` 一个字段（其余六个逐字不变）→ 必须被拒收，且拒收信息里出现 `message`；
   - 七个字段逐字不变、只填 `recheck` 与 `status:resolved` → 必须通过。
2. 再改实现两处：先算失配字段列表再拒收并点名；delta 提示词补一句「lens、path、line、end_line、code、message、rule
   七字段逐字保留，只许加 recheck 并按实情改 status（resolved 还要写核销依据）」。优先原地替换，不新增整块代码。
3. 重跑七条门并如实记录退出码：`C-01` 红证（退出 `1`）保留，`C-02`–`C-07` 应全为 `0`。
4. 红步骤证据行写成严格六列，照这一行的形状抄（列序不许变、不许加列）：

   `| C-01 | red | <命令原文> | 1 | run/01-C-01.out | <64 位 sha256> |`

   证据格只写 `run/01-C-01.out`，不写裸文件名、不写带 `dispatch/` 前缀的整条路径；
   同一行只许出现一个整数格（退出码），不许加步骤序号等第二个整数。
5. 跑一轮 baseline 评审（`--at` 必须带时区），评审记录落盘在本轮派发名下；结论不是 `fail` 就直接发
   `READY_TO_ACCEPT` 收尾。不要为清 P2 开第二轮——开放 P2 由督导验收时落账。

## 2. 本轮不许做

- 不许放宽七字段逐字比对；不许把 `_delta` 的校验删掉或改成只比对 id。
- 不许改 `review.py`、`review_schema.py`、`review_report.py`、`review_debt.py`、`submit.py`、
  `supervisor_wake.py`、`channel_adapter.py`，也不许改通道配置；不许动图纸、账本、注册表。
- 不许改既有用例断言（只许新增）；不许做纯格式化压缩。

## 3. 行数

- `review_lenses.py` 不得超过 400 行（现在 398），改动要小、优先原地替换。

## 4. 必报

- 七条门各自的退出码与证据文件名；`review_lenses.py` 与用例文件的实测行数。
- 本轮评审记录路径、`mode`、P0 与 P1 与开放 P2 的计数、结论。
- 两处改动各改在哪几行：拒收信息现在怎么点名、提示词补了哪一句。
- 收尾状态（`READY_TO_ACCEPT` 或仍有阻断）与阻断的具体断言。

## 只读引用

- drawings/DRW-0036.md
- src/codist/review_lenses.py
- tests/test_review_lenses.py
- src/codist/review.py
