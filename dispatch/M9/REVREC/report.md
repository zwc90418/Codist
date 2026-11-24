STATUS: blocked

# M9-REVREC 报告：将真实 astra 评审转成仓内评审记录（rev39 fail / rev42 pass）

## 1. 结论先行

已完成 2 个仓内 `codist/review@2` 评审记录文件落盘，两条 `codist.review check` 均退出 **`0`**，且 `rev42` 通过 `review_record_gate` 零 finding、`rev39` 被 `review_debt` 消费为 `verified`（`unconsumed=0`）。但本任务范围外的两处既有仓态导致后两条验收命令退出 **`2`**（遵守禁区未代改 `prd/`、`reviews/REVIEW-DEBT.json` 或 `drawings/`）：

| 验收命令 | 退出码 | 结果摘要 | 原始输出 |
|---|---:|---|---|
| `py -X utf8 -m codist.review check reviews/PRD-0001.rev42.review.json` | **0** | `review check: type=prd root=. records=ok`（且 `review_record_gate` 返回 `[]`） | `run/01-review-check-rev42.out` |
| `py -X utf8 -m codist.review check reviews/PRD-0001.rev39.review.json` | **0** | `review check: type=prd root=. records=ok`（22 条 findings 原样转录） | `run/02-review-check-rev39.out` |
| `py -X utf8 -m codist.prd check prd/PRD-0001.md` | **2** | 仅 1 条 block：`E_REVISION_NOT_MONOTONIC` `/revision`（`revision 必须是 40（已知最大版本 39）`）；160 条 warn | `run/03-prd-check.out` |
| `py -X utf8 -m codist.review_debt check` | **2** | 仅 1 条 block：`E_REVIEW_DEBT_COVERAGE` `/items`（`已注册图纸 DRW-0025 不在债务清单里`）；`补审绑定：verified 2 条、superseded 12 条、unconsumed 0 条` | `run/04-review-debt-check.out` |

## 2. 落盘文件（`reviews/` 内仅 2 个）

1. **`reviews/PRD-0001.rev42.review.json`**（SHA-256 `d69fed229eddc2a7e7b5daaaa6531b5b2dd2bd377c943e1e62370e653e6d3ccc`）
   - `schema`: `codist/review@2`，`conclusion`: `pass`，`findings`: `[]`。
   - `input.artifact`: `kind=prd, id=PRD-0001, rev=42, path=prd/PRD-0001.md, bytes_len=298955, sha256=edf929fded11da941cee9f95ec4a8a29702c92f7a020bfeb974c4a0adfc8f8e6`；`label` 与 `brief` 显式记录 `prd_hash=c9e6b72dfb38c62dd02ffebf986246454f7eddc727ff123a2e065520ff374d8d`。
   - `reviewer`: `by="codex gpt-6.2-astra / high / 只读"`，`role="independent-reviewer"`，`independence_declared=true`。
   - `at`: `2026-11-25T04:22:42+08:00`（`dispatch/M9/REVIEW-PRD39/astra-r4-rev42.md` 真实时间）。
   - `exits[]` 与 `brief` 逐轮记录 r1–r4 结论、四个原文路径（`dispatch/M9/REVIEW-PRD39/astra-r1.md`、`astra-r2-rev40.md`、`astra-r3-rev41.md`、`astra-r4-rev42.md`）与「r1 原 22 条 findings 已修 / P0 归零」处置摘要，且明确限定为只读静态评审（未宣称测试已运行或通过全部产品判据）。
   - `coverage`: 覆盖全部 13 个 M9 锚点、181 条 REQ、207 条 AC。

2. **`reviews/PRD-0001.rev39.review.json`**（SHA-256 `dae8733aa92cc0734dd36459903d8a418411bba5301e4921d032d26aaef2aafb`）
   - `schema`: `codist/review@2`，`conclusion`: `fail`。
   - `input.artifact`: `kind=prd, id=PRD-0001, rev=39, path=prd/PRD-0001.rev39.json, bytes_len=219618, sha256=961a7395ff7a72dee6e2ecf9e785c57e35a7e9a5dc5e2ac44167496aafd00364`（与 `review_debt` 的 PRD 注册快照字节绑定口径一致）；`label`、`brief` 与 `exits[0]` 显式记录 `prd_hash=35fdee149a2f34a0ed4dcf5a24304a11c84e0f8be1a88ea739973743eb84f1b5` 与 `superseded_by: "PRD-0001 rev42"`。
   - `reviewer`: `by="codex gpt-6.2-astra / high / 只读"`，`role="independent-reviewer"`，`independence_declared=true`。
   - `at`: `2026-11-25T03:48:30+08:00`（`dispatch/M9/REVIEW-PRD39/astra-r1.md` 真实时间）。
   - `findings[]`: 原样转录 `astra-r1.md` 全部 22 条（`P0=5`、`P1=16`、`P2=1`，`severity`/`path`/`message`/`fix` 零改写）。

## 3. 阻塞点与可执行下一步（督导处理）

1. **`prd/PRD-0001.md` 卡在 `E_REVISION_NOT_MONOTONIC`（`/revision`）**
   - 规则：`codist.prd_registration.check_registry` 要求下一注册版本严格等于 `已知最大版本 + 1`（当前账本/注册表最大为 `39`，期望 `40`，而正文为 `42`；中间 rev40/rev41 未注册）。
   - 下一步：由督导按仓内单调版本规则处理（将定稿版本改号为 `rev40` 并同步重签、重冻 `docs/prd-contract-baseline.json` 与对应评审记录版本号；或按既有流程登记中间版本）。
2. **`reviews/REVIEW-DEBT.json` 卡在 `E_REVIEW_DEBT_COVERAGE`（`/items`）**
   - 规则：`codist.review_debt.validate` 扫描 `drawings/*.md`，发现 `drawings/DRW-0025.md` 不在 `reviews/REVIEW-DEBT.json` 条目中。
   - 下一步：由督导在 `reviews/REVIEW-DEBT.json` 补登 `DRW-0025`（或将其移出 `drawings/` 直至就绪），同时可顺手把 `PRD-0001 rev39` 条目的 `status` 从 `placeholder` 更新为 `reviewed`（已验证 `reviews/PRD-0001.rev39.review.json` 在 `review_debt` 中为 `verified` 绑定、`unconsumed=0`）。

## 4. 禁区核对

- 仅写 2 个文件到 `reviews/`；产物落在 `dispatch/M9/REVREC/{receipt.md, report.md, gates.log, run/*}`。
- 未碰 `prd/`、`src/`、`ledger/`、`reqdiscuss/`、`docs/`、`arch/`、`drawings/`，未改 `reviews/REVIEW-DEBT.json`，未执行 Git 操作，未跑全量套件。
- 详细哈希与命令流水见 `dispatch/M9/REVREC/receipt.md` 与 `dispatch/M9/REVREC/gates.log`。
