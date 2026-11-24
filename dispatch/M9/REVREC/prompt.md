# M9-REVREC：把真实 astra 评审转成仓内评审记录（rev39 fail / rev42 pass）

你只写 2 个文件到 `reviews/`。不 Git、不跑全量套件、不碰别的目录。

## 背景（这不是"补一个占位"，是把**已经发生的**真评审如实落成仓内记录）

`dispatch/M9/REVIEW-PRD39/` 里有四轮独立评审（`codex exec -m gpt-6.2-astra -s read-only` 只读执行）：

| 文件 | 对象 | 结论 |
|---|---|---|
| `astra-r1.md` | PRD rev39 | `fail P0=5 P1=16 P2=1` |
| `astra-r2-rev40.md` | PRD rev40 | `fail P0=2 P1=4 P2=1` |
| `astra-r3-rev41.md` | PRD rev41 | `fail P0=0 P1=1 P2=1` |
| `astra-r4-rev42.md` | PRD rev42 | **`pass P0=0 P1=0 P2=0`** |

PRD 当前 = **rev42**，`prd_hash=c9e6b72dfb38c62dd02ffebf986246454f7eddc727ff123a2e065520ff374d8d`。

## 要做的事

1. **先读一个既有样例**，照抄它的键与值类型（不要自创字段）：
   `reviews/PRD-0001.rev32.review.json`（legacy 记录）与 `reviews/PRD-0001.rev38.placeholder.json`（占位，仅作对照）。
   再读 `src/codist/review_placeholder.py` 的 `validate_review_record` / `validate_placeholder`
   与 `src/codist/review_schema.py`，确认合法形状。
2. 写 **`reviews/PRD-0001.rev42.review.json`**：`verdict=pass`、`artifact={kind:prd,id:PRD-0001,rev:42,hash:<上面的 prd_hash>}`、
   reviewer 写**实际执行者**（`codex gpt-6.2-astra / high / 只读`），`at` 用 r4 的真实时间（看 `astra-r4-rev42.md` 文件时间或报告内文），
   并在记录里逐条列出 r1–r4 的结论与"22 条 findings 已修 / P0 归零"的处置摘要（引用四个文件路径）。
   **不许**写成"通过全部判据"之类没发生的结论。
3. 写 **`reviews/PRD-0001.rev39.review.json`**：`verdict=fail`、`artifact={kind:prd,id:PRD-0001,rev:39,hash:35fdee149a2f34a0ed4dcf5a24304a11c84e0f8be1a88ea739973743eb84f1b5}`，
   findings 用 `astra-r1.md` 的 22 条（severity/path/message 原样转录，不许改写严重度），
   加一句 `superseded_by: "PRD-0001 rev42"`（或样例里等价的字段；没有等价字段就写进 note/reason）。

## 验收（贴真实输出）

```powershell
cd F:\codist; $env:PYTHONPATH="F:\codist\src"; $env:PYTHONIOENCODING="utf-8"
py -X utf8 -m codist.review check reviews/PRD-0001.rev42.review.json
py -X utf8 -m codist.review check reviews/PRD-0001.rev39.review.json
py -X utf8 -m codist.prd check prd/PRD-0001.md
py -X utf8 -m codist.review_debt check
```

- 前两条必须 exit 0（形状合法）。
- `prd check`：目标是 **exit 0**（若仍有 block，把 block 码与 path 全贴出来，**不要**为了过门改 PRD 或改记录结论）。
- `review_debt check` exit 0。

## 不许

改 `prd/`、`src/`、`ledger/`、`reqdiscuss/`、`docs/`、`arch/`、`drawings/`；改评审结论的严重度或结论；
把 fail 写成 pass。

产物：`dispatch/M9/REVREC/{receipt.md, report.md, gates.log}`。
