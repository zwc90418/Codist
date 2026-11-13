# RUN8 回执（阶段 4：M1 第一张图纸）

工作区：`E:\codist_run8`。以下路径都相对它。

## 逐条证据（10 次门禁调用 / 1 次非零）

| # | 命令 | 退出码 | 摘要 |
|---|---|---|---|
| 1 | `drawing check drawings/DRW-0001.md --stage list`（rev1） | 2 | `E_DELIVERABLE_INDEX` ×2（`ledger_store#append_locked` / `read_window` 未进 authority_of）；`E_TRIGGER_UNKNOWN` ×1（`determinism` 不是触发器）；warning `W_E2E_COVERS_DECLARED` ×7、`W_ORDER_DECLARED_ONLY` ×3 |
| 2 | 同上（rev1，修正后） | 0 | 仅 7 条 `W_E2E_COVERS_DECLARED` |
| 3 | `drawing check drawings/DRW-0001.md`（rev1 full） | 0 | 注册 rev1（13:09:52Z，`hash=51c42be7…`） |
| 4 | `--stage list`（rev2） | 0 | 仅 7 条 covers warning |
| 5 | `drawing check`（rev2 full） | 0 | 注册 rev2（13:17:23Z，`hash=4d7532e3…`，seq 6） |
| 6 | `--stage list`（rev2，占位 `at` 修正后） | 0 | 仅 7 条 covers warning |
| 7 | `--stage list`（rev3） | 0 | 仅 7 条 covers warning |
| 8 | `drawing check`（rev3 full） | 0 | 注册 rev3（13:24:20Z，`hash=7715a7e1…`，seq 7） |
| 9 | `--stage list`（rev4） | 0 | 仅 7 条 covers warning |
| 10 | `drawing check`（rev4 full） | 0 | 注册 rev4（13:31:29Z，`hash=e121dbe6…`，seq 8） |

`run/gates.log` 追加 10 条调用与一段「更正说明」：rev1 的 3 条时刻是当轮手工补记、不是墙钟；
真实顺序见更正段与 `drawings/REGISTRY.json`（rev1 13:09:52Z、rev2 13:17:23Z、rev3 13:24:20Z、rev4 13:31:29Z）。

`drawings/REGISTRY.json`：rev1 `51c42be7…`、rev2 `4d7532e3…`、rev3 `7715a7e1…`、rev4 `e121dbe6…`；
四版 PRD hash 都是 `3c7c986fa938cfdf24d1c4851f981ef0fa876458c247a948362b0deba75758c1`。
`ledger/current.jsonl`：seq 1–8，四条 `drawing.validated`。

## 改动清单

**手写**

- `drawings/DRW-0001.md`（rev4 正文 + 唯一 `codist-drawing` 机器块）
- `docs/progress.md`（阶段 4 一节 + r1/r2/r3 三次更正，未改旧内容）
- `run/gates.log`（追加 10 条调用 + 更正说明；未改历史行）
- `dispatch/DRW-0001/dry-run.md`（改写为 rev4 作者只读核对记录；原文件绑定上一轮 rev1/hash，留用即假证据）
- `reviews/DRW-0001.rev1–4.placeholder.json`（由 `codist.review_placeholder.make_placeholder/write_placeholder` 生成；`at` 用真实生成时刻）

**工具落盘**（不是手改）

- `drawings/DRW-0001.rev1.json` … `.rev4.json`
- `drawings/REGISTRY.json`
- `ledger/current.jsonl`、`ledger/HEAD.json`（seq 5–8 四条 `drawing.validated`）

**未改**：`prd/**`、`arch/**`、`tool/**`、`plugins/**`、`docs/DRAWING-CODES.md`、`docs/plan.milestones.json`、`ledger` 历史事件。
（运行期在 `tool/src/codist/` 生成的 `__pycache__` 已删除，工具源文件字节未改。）

## 图纸规模

7 任务 / 58 步 / 22 交付物 / 7 入口 / 14 wiring / 10 REQ / 13 AC / 26 case。
T01 唯一无依赖（含 CLI 骨架与 append）；T02–T06 逐级依赖并用 `modified` 增加各子命令；
T07 是唯一 integration，直接依赖其余 6 个任务，跑遍 7 个入口的 e2e 与 7 条 invoke（只验收）。

## 自评审与修正

- **r1**（`codex-r1.md`）：P0=0 / P1=4 / P2=4。修时间线、CLI 承载、T07 越权、输入夹具 → rev2。
- **r2**（`codex-r2.md`）：P0=0 / P1=3 / P2=4。补 T03/T04 `modified`、W-01 夹具与独立负例、T07 去红 → rev3。
- **r3**（`codex-r3.md`）：P0=0 / P1=1 / P2=4。补 T02/T06 `modified`、T07 首步文案、正文限定 build 先红 → rev4。
- **r4**（`codex-r4.md`）：**PASS-WITH-NOTES，P0=0 / P1=0 / P2=3 / P3=2**。P2 全部是 skill 教学缺口
  （只记录，未改 skill）；P3-1 的 worker-report 文案已按评审改写，P3-2 的自动流水留作后续改进。
- skill 教学缺口（`prerequisites` 字段名、生产/消费闭包、`resolution_by` 顺序、created“不晚于”与 AST 复核、green token/touches/tech 子集）只记录，**未改 skill**。
- P3：后续保留每次门禁的输入 hash、原始 stdout/stderr 与自动时间戳。

## 未能证明的事项

1. 沙箱没有 `src/`、`tests/`：26 个 case、7 个 invoke 与全部 e2e 都**没有执行**；`full`
   只做静态校验并注册（`drawing_selfproof.check_cases_static` 明确“绝不执行 case”）。
2. 没有独立语义评审：`placeholder` 是债务，不是评审通过；`dry-run.md` 是作者只读核对，
   不是无出图上下文的独立干跑。
3. confirmation 是 supervisor 代签（`capability_ref` 引用 RUN8 派工），不是 operator 亲签；
   不声称已具备开工条件。
4. 自评审用 codex 只读评审（r1–r4），评审者未运行测试套件；结论与 P0/P1/P2 计数见
   `codex-r*.md` 与 `worker-report.md`。
