# M9A-DRAW 施工收据（Receipt）

- 任务：`M9A-DRAW`（出 M9a 图纸草稿 `drawings/DRW-0025.md`，6 个任务，未注册）
- 图纸标识：`DRW-0025` rev1（`codist/drawing@7`，未写 `confirmation`，未注册）
- `drawing_hash`：`25956827e21c98a181439002964e879ad30750c90ffa28306bf8abf8b272c4d0`
- 上游 pin：
  - `PRD-0001` rev39（`35fdee149a2f34a0ed4dcf5a24304a11c84e0f8be1a88ea739973743eb84f1b5`）
  - `ARCH-0001` rev33（`a9ee91d312f1e7609ed16d94ad9cba28e287dcbe7f42dac2fe3fa34fc75c11c1`）
- 文件编码与格式：UTF-8 无 BOM、LF、84839 字节、1758 行、零本机路径。

## 产物与改动清单（file:line）

| 文件 | 变更摘要 | 定位 |
|---|---|---|
| `drawings/DRW-0025.md` | 新建 M9a 图纸草稿：散文（范围、模块与任务、顺序理由、行数预算、硬边界、已知风险）+ `codist/drawing@7` 机器块（7 个 ARCH rev33 `planned` 模块、7 个入口 `EP-01..EP-07`、7 条接线 `W-01..W-07`、6 个任务 `T01..T06`） | L1–L1758（散文 L1–L64，机器块 L67–L1758） |
| `dispatch/M9/DRAW-M9A/run/01-drawing-check-list.out` | `codist.drawing check --stage list drawings/DRW-0025.md --json` 原始输出 | 全文（sha256=`a0a3111e1dc2d994a47d3b4f669dfe4edddbcbcff8c27ae6d1c9758736baad93`） |
| `dispatch/M9/DRAW-M9A/gates.log` | 工具脚本自动追加的门禁调用行 | L1 |
| `dispatch/M9/DRAW-M9A/receipt.md` | 本收据 | 全文 |
| `dispatch/M9/DRAW-M9A/report.md` | 施工报告（首行 `STATUS: done`） | 全文 |

## 门禁日志（`dispatch/M9/DRAW-M9A/gates.log`）

| 序号 | 命令 | Exit | 原始输出文件 | SHA-256 |
|---|---|---:|---|---|
| 01 | `py -X utf8 -m codist.drawing check --stage list drawings/DRW-0025.md --json` | 2 | `run/01-drawing-check-list.out` | `a0a3111e1dc2d994a47d3b4f669dfe4edddbcbcff8c27ae6d1c9758736baad93` |

## 禁区与纪律自检

- 未触碰：`prd/`、`arch/`、`ledger/`、`reviews/`、`reqdiscuss/`、`docs/plan.milestones.json`、`docs/MILESTONES.draft.md`、`src/`、`tests/`、`.git`、`dispatch/M9/DRAW-M9A/prompt.md`、`dispatch/DRW-0025/dry-run.md`。
- 未执行 `--stage full`（未注册）；未跑全量测试套件；未跑 `codex exec`；未执行任何 Git 写操作。
