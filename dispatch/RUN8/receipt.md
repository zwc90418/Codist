# RUN8 回执（阶段 4：M1 第一张图纸）

工作区：`E:\codist_run8`。以下路径都相对它。

## 逐条证据

| # | 命令 | 退出码 | 摘要 |
|---|---|---|---|
| 1 | `.\plugins\codist\bin\codist.cmd drawing check drawings/DRW-0001.md --stage list` | 2 | `E_DELIVERABLE_INDEX` ×2（`ledger_store#append_locked` / `ledger_store#read_window` 只在 produces、不在 authority_of）；`E_TRIGGER_UNKNOWN` ×1（`determinism` 不是触发器闭集词）；warning `W_E2E_COVERS_DECLARED` ×7、`W_ORDER_DECLARED_ONLY` ×3 |
| 2 | 同上 | 0 | 仅 7 条 `W_E2E_COVERS_DECLARED`（covers 出口的预期 warning） |
| 3 | `.\plugins\codist\bin\codist.cmd drawing check drawings/DRW-0001.md` | 0 | 结构/语义/ARCH pin/占位/签名全过，工具落 `drawings/DRW-0001.rev1.json`、`drawings/REGISTRY.json` 与 `ledger` 的 `drawing.validated`（seq 5） |

`run/gates.log` 末尾追加了 3 行（时间、命令、退出码、错误码），未改写历史行。
`drawings/REGISTRY.json`：`DRW-0001` rev1，`drawing_hash=51c42be76b4774ff4540c38e4403635a340f23fdf80f15f8a3f58556dd385e3e`，
`prd_hash=3c7c986fa938cfdf24d1c4851f981ef0fa876458c247a948362b0deba75758c1`。
`ledger/current.jsonl`：seq 1–5，最后一条 `drawing.validated`（`DRW-0001`/rev1）。

## 改动清单

**手写**

- `drawings/DRW-0001.md`（新图纸正文 + 唯一 `codist-drawing` 机器块）
- `docs/progress.md`（追加「阶段 4：M1 第一张图纸（RUN8）」一节，未改旧内容）
- `run/gates.log`（追加 3 行门禁调用）
- `dispatch/DRW-0001/dry-run.md`（改写为本图 rev1 的作者只读核对记录；原文件绑定上一轮 rev1/hash 与旧任务切分，留用即假证据。已在本文件与 worker-report 披露）
- `reviews/DRW-0001.rev1.placeholder.json`（用 `codist.review_placeholder.make_placeholder/write_placeholder` 生成，绑定本版 hash；不是手写）

**工具落盘**（不是手改）

- `drawings/DRW-0001.rev1.json`
- `drawings/REGISTRY.json`
- `ledger/current.jsonl`、`ledger/HEAD.json`（`drawing.validated` 事件）

**未改**：`prd/**`、`arch/**`、`tool/**`、`plugins/**`、`docs/DRAWING-CODES.md`、`docs/plan.milestones.json`、`ledger` 历史事件。
（运行期在 `tool/src/codist/` 生成的 `__pycache__` 已删除，工具源文件字节未改。）

## 图纸规模

7 任务 / 58 步 / 21 交付物 / 7 入口 / 13 wiring / 10 REQ / 13 AC / 26 case。
任务：T01 规范字节与证据、T02 封套与签名时点、T03 授权与 fold、T04 轮转与 OS 锁、
T05 只读查询、T06 缓存恢复、T07 统一读取与全入口集成；T01 唯一无依赖，T07 为唯一 integration。

## 未能证明的事项

1. 沙箱没有 `src/`、`tests/`：26 个 case、7 个 invoke 与全部 e2e 都**没有执行**。`full`
   只做静态校验并注册；`drawing_selfproof.check_cases_static` 明确“绝不执行 case”。
2. 没有独立语义评审：`reviews/DRW-0001.rev1.placeholder.json` 是占位债务，不是评审通过；
   `dispatch/DRW-0001/dry-run.md` 是作者只读核对，不是无出图上下文的独立干跑。
3. confirmation 是 supervisor 代签（`capability_ref` 引用 RUN8 派工），不是 operator 亲签；
   不声称已具备开工条件。
4. 自评审用 codex 只读评审（r1/r2），评审者未运行测试套件；其结论与 P0/P1/P2 计数见
   `codex-r1.md` / `codex-r2.md` 与 `worker-report.md`。
