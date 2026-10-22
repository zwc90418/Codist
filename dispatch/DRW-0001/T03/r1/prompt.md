# T03 派工提示（DRW-0001 rev21，主路径实现）

你是本任务的 worker。**直接在仓库根实现**，不要复制到隔离目录，不要另起 dry-run 副本。只做 T03 收口。

## 0. 开工前

1. `python -V` 3.12.x；`PYTHONPATH=src`；所有命令在仓库根执行。
2. 基线：`python -m unittest discover -s tests -t .` 应为 **398 条通过**、退出 0。
3. 合同以本提示为准；与 `drawings/DRW-0001.md` rev21 / `.rev21.json` 的 T03 段冲突时按第 9 节 `propose(repair)`。
4. 不跑 `git`、不 commit、不联网、不安装依赖。

## 1. 任务身份

- 图纸 `DRW-0001` **rev21**，`drawing_hash = 9b893d82…`；PRD `PRD-0001` **rev8**，`prd_hash = 38f4e15c…`
- 任务 `T03`「端到端自检：切段、校验、恢复、派生与三条命令的出口」，`kind = integration`
- 依赖：T01/T02/T04/T05/T06/T07 均已 accepted
- traces：REQ-01 / REQ-04 / REQ-47 / REQ-54 / REQ-55；AC-01 / AC-06 / AC-07 / AC-63 / AC-70 / AC-71
- `authority_of` 为空：**只新增 `tests/test_ledger_e2e.py`，不改任何产品代码**。

## 2. 交付物

| id | 路径 | 要求 |
|---|---|---|
| `D-01` | `tests/test_ledger_e2e.py` | 在临时副本里按序跑四条命令：`rotate --force`、`verify --full`、`recover`、`plan --check`，并断言每次的退出码与拒绝码；篡改副本 `verify` 为 2 且带 `E_SEGMENT_TAMPERED`；全程事件数只增不减、`system.recovered` 条数不变 |

## 3. 步骤（严格按序真跑，记录真实退出码）

| n | id | 命令 | 期望 |
|---|---|---|---|
| 1 | `C-01` | `python -m codist.ledger rotate --force --root tests/fixtures/replay` | 0（current 为空时幂等，不要求新增段） |
| 2 | `C-02` | `python -m codist.ledger verify --full --root tests/fixtures/replay` | 0 |
| 3 | `C-03` | `python -m codist.ledger recover --root tests/fixtures/replay` | 0 |
| 4 | `C-04` | `python -m codist.plan --write` | 0 |
| 5 | `C-05` | `python -m codist.plan --check` | 0 |
| 6 | `C-06` | `python -m codist.ledger verify --full --root tests/fixtures/tampered` | 2，首行 `E_SEGMENT_TAMPERED` |
| 7 | `C-07` | `python -m unittest tests.test_ledger_e2e` | 0 |
| 8 | `C-08` | `python -m codist.scope_drift check --diff tests/fixtures/scope-drift/import-only.diff --drawing drawings/DRW-0001.md --task T01` | 0 |
| 9 | `C-09` | `python -m unittest tests.test_dsh_bridge` | 0（离线；不得碰真实 DSH） |
| 10 | `C-10` | `python -m unittest tests.test_cli_exit` | 0（四条命令全覆盖） |
| 11 | `C-11` | `python -m codist.prd check prd/PRD-0001.md` | 0（19 条 warning 可接受） |
| 12 | `C-12` | `python -m codist.drawing check drawings/DRW-0001.md` | 0，且**账本事件数不变**（already，不新记事件） |
| 13 | `C-13` | `python -m codist.milestones check docs/MILESTONES.draft.md` | 0（6 个里程碑覆盖 55 条需求） |

补充：
- `C-04` 可能在 `docs/PROGRESS.md` 写入；写入后 `git status` 若显示它变化，先确认派生口径没有变，再作为生成物保留；不要手改。
- `C-12` 跑前/跑后各记一次 `ledger` 事件数；若 `drawing check` 追加了事件，说明 `already` 失效，按第 9 节 propose，不要改 drawing 代码。
- 每一步都记录真实退出码与 stderr 首行（尤其 C-06/C-11/C-12/C-13）。

## 4. `tests/test_ledger_e2e.py` 要求

- 用 `tempfile` 复制最小仓库根（至少 `prd/`、`drawings/`、`docs/`、`ledger/`、`tests/fixtures/replay/`、`tests/fixtures/tampered/`），**不碰仓库真实账本**。
- 按序跑四条命令的子进程：
  - `rotate --force --root tests/fixtures/replay`（0）
  - `verify --full --root tests/fixtures/replay`（0）
  - `recover --root tests/fixtures/replay`（0）
  - `plan --check`（0；`--root` 指向临时根，如需先 `--write` 在临时根）
- 断言：
  - 四条退出码 0/0/0/0；
  - 篡改副本 `verify --full --root tests/fixtures/tampered` 为 2，首行 `E_SEGMENT_TAMPERED:`；
  - 全程事件数只增不减（rotate 不丢事件、recover 不删事件）；
  - `system.recovered` 条数不变（健康副本不应新增；若构造坏 HEAD 场景，必须最多 1 条且二次 +0——可只做健康副本，按 X-02“一条都不多”）；
  - 每条命令的 stdout/stderr 断言到“首行码/无 Traceback”，不只断退出码。
- 测试可复用 `tests.test_ledger_split` 的 `fixed_events/write_events`（只读引用），但不要依赖真实 `tests/fixtures/replay` 的可变状态。
- 若临时副本的 `docs/PROGRESS.md` 与派生不一致，先 `plan --write` 再 `--check`，不要修改 `docs/` 的手写内容。

## 5. 机器断言

| id | 断言 | 由哪步证明 |
|---|---|---|
| `X-01` | e2e 内部四条命令 0/0/0/0；篡改副本 2 且带 `E_SEGMENT_TAMPERED` | `C-07` |
| `X-02` | 全程账本只追加，`system.recovered` 一条都不多 | `C-07` |
| `X-03` | C-09 0：两次 POST 与 golden cookie 在假端点成立，无真实 DSH | `C-09` |
| `X-04` | C-10 0：四条命令半账本都 2 且首行带码，无一条 traceback | `C-10` |
| `X-05` | C-11 0：干净账本 `prd check` 通过；半账本拒绝由 `test_cli_exit` 断言 | `C-11` |
| `X-06` | C-12 0 且账本事件数不变：同哈希图纸 only already | `C-12` |
| `X-07` | C-13 0：里程碑提案与 PRD rev8 一致，6 个里程碑覆盖 55 条需求 | `C-13` |

## 6. 禁止

- 不改产品代码（`src/**`）、不改其他测试、不改图纸/PRD/docs/真实账本；只新增 `tests/test_ledger_e2e.py`。
- 不为了通过自检放宽校验、不跳过归档段、不把退出码当唯一证据。
- 不在真实 `ledger/` 上跑写命令；C-01/C-04 的真实仓库命令按步骤跑，但 C-01 在 current 为空时幂等、C-04 只写 `docs/PROGRESS.md`；不碰 `ledger/` 的真账本。
- 不跑 `git`、不 commit、不联网、不安装依赖；不用 `|| true` / `; echo` 伪造退出码。

## 7. 收尾

1. 清除临时文件/`.lock`。
2. 跑并记录 13 步；另外记录 `discover` 全量条数。
3. 回执写到执行器 `-o` 文件：结论、步骤表、D-01、X-01..X-07、改动清单（应只有新测试）、测试条数、风险；最后一行 `T03 回执结束。`

## 8. 出现下列即任务未完成

- 任一条命令退出码与期望不符。
- 同一 `last_hash` 出现第二条 `system.recovered`。
- C-07 通过但没断言事件数，只断言退出码。
- C-08 退出 2（T01 的 import 迁移没被 import_only 认下来）。
- C-10 通过但只覆盖四条命令里的三条。
- C-12 追加了新事件（`already` 失效）。

## 9. 纪律

遇合同缺口/歧义：只写 `propose(repair | fix-only | continue)` + 证据，然后停；不要改图纸/PRD/产品代码绕过。完成后不要自评 accepted。
