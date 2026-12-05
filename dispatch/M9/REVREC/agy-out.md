已完成两份 `codist/review@2` 仓内评审记录及本轮收据/报告落盘（`reviews/` 内仅写 2 个文件，未碰其它目录、未写 Git、未跑全量套件）。

### 结论摘要

- **两条 `codist.review check` 均退出 `0`**（形状合法）；`rev42` 额外通过 `review_record_gate`（0 findings），`rev39` 在 `review_debt` 中被消费为 **`verified`（`unconsumed 0 条`）**。
- **`prd check` 与 `review_debt check` 各有 1 条本任务禁区外的既有阻断（退出 `2`）**，已按要求原样贴出，未代改 `prd/`、`reviews/REVIEW-DEBT.json` 或 `drawings/`。

### 产物清单

- [PRD-0001.rev42.review.json](file:///F:/codist/reviews/PRD-0001.rev42.review.json) — `codist/review@2`，`conclusion="pass"`，`findings=[]`，`reviewer.by="codex gpt-6.2-astra / high / 只读"`，`at="2026-11-25T04:22:42+08:00"`，绑定 `prd/PRD-0001.md` 字节（`298955` B / `sha256=edf929fd...`，`prd_hash=c9e6b72d...`），`exits[]` 与 `brief` 逐轮列出 r1–r4 四个原文路径与「22 条 findings 已修 / P0 归零」摘要，明确限定为只读静态复核。
- [PRD-0001.rev39.review.json](file:///F:/codist/reviews/PRD-0001.rev39.review.json) — `codist/review@2`，`conclusion="fail"`，`at="2026-11-25T03:48:30+08:00"`，绑定 `prd/PRD-0001.rev39.json` 注册快照字节（`219618` B / `sha256=961a7395...`，`prd_hash=35fdee14...`），原样转录 [astra-r1.md](file:///F:/codist/dispatch/M9/REVIEW-PRD39/astra-r1.md) 全部 22 条 findings（`P0=5, P1=16, P2=1`），并在 `brief`、`input.artifact.label` 与 `exits[0].superseded_by` 写入 `superseded_by: "PRD-0001 rev42"`。
- 交付收据与报告：[receipt.md](file:///F:/codist/dispatch/M9/REVREC/receipt.md)、[report.md](file:///F:/codist/dispatch/M9/REVREC/report.md)、[gates.log](file:///F:/codist/dispatch/M9/REVREC/gates.log)。

### 验收真实输出

| 命令 | 退出码 | 真实输出 / 阻断明细 |
|---|---:|---|
| `py -X utf8 -m codist.review check reviews/PRD-0001.rev42.review.json` | **0** | `review check: type=prd root=. records=ok` |
| `py -X utf8 -m codist.review check reviews/PRD-0001.rev39.review.json` | **0** | `review check: type=prd root=. records=ok` |
| `py -X utf8 -m codist.prd check prd/PRD-0001.md` | **2** | 仅 1 条 block：`E_REVISION_NOT_MONOTONIC` `/revision`：`revision 必须是 40（已知最大版本 39）`（另 160 条 warn：`E_PRD_CONTRACT_DEBT×109`、`E_AC_UNREACHABLE×51`） |
| `py -X utf8 -m codist.review_debt check` | **2** | `E_REVIEW_DEBT_COVERAGE /items: 已注册图纸 DRW-0025 不在债务清单里：要么登记债务，要么写明已评审`<br>`补审绑定：verified 2 条、superseded 12 条、unconsumed 0 条` |

### 阻塞点与下一步（供督导处理）

1. **`prd/PRD-0001.md` 卡在 `E_REVISION_NOT_MONOTONIC`（`/revision`）**：账本/注册表最大版本为 `39`，正文版本号为 `42`（rev40/rev41 未注册）。需督导按单调版本规则决定改号为 `rev40`（并同步重签、基线与评审记录）或按流程登记中间版本。
2. **`reviews/REVIEW-DEBT.json` 卡在 `E_REVIEW_DEBT_COVERAGE`（`/items`）**：`drawings/DRW-0025.md` 尚未登记在债务清单中；督导补登 `DRW-0025` 时可一并将 `PRD-0001 rev39` 的状态从 `placeholder` 改为 `reviewed`。
