# T04 派工提示（DRW-0001 rev21，主路径实现）

你是本任务的 worker。**直接在仓库根实现**，不要复制到隔离目录，不要另起 dry-run 副本。只做 T04，不要顺手做 T03/T05/T06/T07。

## 0. 开工前

1. `python -V` 3.12.x；`PYTHONPATH=src`；所有命令在仓库根执行。
2. 基线：`python -m unittest discover -s tests -t .` 应为 **323 条通过**、退出 0；`python -m codist.plan --check` 退出 0。
3. 合同以本提示为准；与 `drawings/DRW-0001.md` rev21 / `.rev21.json` 的 T04 段冲突时按第 9 节 `propose(repair)`。
4. 不跑 `git`、不 commit、不联网、不安装依赖。

## 1. 任务身份

- 图纸 `DRW-0001` **rev21**，`drawing_hash = 9b893d82…`；PRD `PRD-0001` **rev8**，`prd_hash = 38f4e15c…`
- 任务 `T04`「派生视图迁移到跨段读取面」，`kind = build`，`depends_on = [T01]`
- traces：REQ-04 / REQ-47 / REQ-54；AC-06 / AC-63 / AC-70
- 入口：`EP-04` `python -m codist.plan --check [--root PATH]`，超时 60s
- 接线：`W-08` `EP-04 → plan#main`（过期 → 2）；`W-09` `plan_model#load_events → ledger_store#events`（no-ledger → 3，不是 2）；`W-24` `plan#main → plan_model#load_events`（半账本 → 2 且首行带码，由 `test_plan_segments` 子进程断言）

## 2. 权限与边界

- `authority_of`：`plan_model#load_events`、`plan#main`。
- 可改：`src/codist/plan_model.py`（只改 `load_events` 的读取来源与必要的结果判断）、`src/codist/plan.py`（只补输入缺失 3 与带码拒绝 2 的出口，不改旗标/子命令/派生口径）、新增 `tests/test_plan_segments.py`、`tests/fixtures/stale-plan/`。
- **不改**：`src/codist/plan_render.py`、派生口径（`derive` 的规则/字段/排序）、`ledger_store.py`、`ledger_core.py`、`ledger.py`、`_ledger_recover.py`、`prd.py`、`drawing.py`、`milestones.py`、`scope_drift.py`、`dsh_bridge.py`。
- 不改 `drawings/`、`prd/`、`docs/PROGRESS.md` 的手写内容（只允许 `plan --write` 重新生成它，生成结果必须与派生一致）；不改真实账本。
- 不跑 `git`；不用 `|| true` / `; echo` 伪造退出码；不保留临时文件/`.lock`。

## 3. 交付物（rev21 原样）

| id | 路径 / 名称 | 要求 |
|---|---|---|
| `D-01` | `src/codist/plan_model.py` | `load_events` 从 `ledger_store` 的跨段读取面取事件，**不再自己打开 `current.jsonl`**，也不 import `codist.ledger`；切段前与切段后派生结果逐字相同。保留 `load_events(root)` 对外的既有签名/返回形状 |
| `D-02` | `tests/fixtures/stale-plan/` | 一个可解析的最小仓库根：`prd/PRD-9999.md` 带合法机器块、`docs/plan.milestones.json`、`drawings/`（`.gitkeep`）、`ledger/current.jsonl`（一条合法 `prd.registered` 事件，保证不撞缺输入），外加一份故意过期的 `docs/PROGRESS.md` |
| `D-03` | `tests/test_plan_segments.py` 里的全仓断言 | 除 `ledger_store` 外不得出现直读 `current.jsonl` 的代码（夹具与测试名录白名单）；切段前后派生结果逐字相同。**白名单至少包含 `src/codist/ledger_store.py`、`src/codist/_ledger_recover.py`（T02 的修复面）、测试文件自身**；`tests/fixtures/**` 不是 `.py` 代码，不计 |
| `D-04` | `plan` 的结构损坏出口 | `plan main` 补一条 `except`：把带码的账本拒绝转成退出 2 与首行 `{code}: {detail}`；`plan_model` 不再自己打开 `current.jsonl` 之后，结构损坏必须从这里出来，不许留 traceback |

## 4. 步骤（严格按顺序，逐条真跑，记录真实退出码）

| n | id | 动作 | 命令 | 期望退出 |
|---|---|---|---|---|
| 1 | `C-01` | 写切段前后派生一致的回归测试（先红） | `python -m unittest tests.test_plan_segments` | 1 |
| 2 | `C-02` | 把读取面切到 `ledger_store`，按新口径重新生成进度表 | `python -m codist.plan --write` | 0 |
| 3 | `C-03` | 复跑第 1 步那份测试，必须转绿 | `python -m unittest tests.test_plan_segments` | 0 |
| 4 | `C-04` | 确认生成物与派生结果一致 | `python -m codist.plan --check` | 0 |
| 5 | `C-05` | 拿过期夹具验拒绝路径 | `python -m codist.plan --check --root tests/fixtures/stale-plan` | 2 |
| 6 | `C-06` | 全量回归 | `python -m unittest discover -s tests -t .` | 0 |

补充：
- `C-01` 的红必须来自“切段后旧 `load_events` 只读 current、读不到归档事件”，不是测试语法错；回执贴失败原因。
- `C-02` 生成物应与改动前逐字一致（读取面切换不改派生口径）；若不一致，先确认是不是读取面漏/重事件，不要改 `plan_render`。
- `C-05` 的夹具必须能让 `plan --check` 真正走到“过期”（返回 2），不能因为缺输入返回 3。
- `W-09`：`plan --check --root tests/fixtures/no-ledger` 必须 3，**不是 2**；不要把“没有事件”当正常派生。
- `W-24`：半账本（`ledger/` 在、`HEAD.json` 在、`current.jsonl` 缺失）上 `-m codist.plan --check` 必须 2、首行 `E_SEGMENT_TAMPERED`、stderr 无 `Traceback`；干净根仍 0。此断言放在 `test_plan_segments` 的子进程用例里。

## 5. 机器断言

| id | 断言 | 由哪步证明 |
|---|---|---|
| `X-01` | 同一份账本切段前后，派生结果逐字相同 | `C-03` |
| `X-02` | 过期派生被拒，退出 2 | `C-05` |
| `X-03` | 全量测试 0 失败 | `C-06` |
| `X-04` | `test_plan_segments` 子进程：半账本上 `-m codist.plan --check` 退出 2 且首行 `E_SEGMENT_TAMPERED`、无 Traceback；干净根仍 0 | `C-03` |

## 6. 关键语义

1. **唯一读取面**：`plan_model.load_events` 只能调用 `ledger_store.events(root)`（或 `Ledger(root).events()`）；不得自己解析 `ledger/`、`archive/`、`current.jsonl`。`events()` 不校验哈希链；`plan` 的派生只需要事件。
2. **输入缺失 vs 结构损坏**：
   - `root/ledger` 整个不存在 / 没有事件 → `plan` 退出 **3**（W-09；输入缺失）；
   - `ledger/` 在、`HEAD.json` 在、`current.jsonl` 缺失（半账本），或段空洞/重名/链损坏 → `ledger_store.events` 抛带码 `E_SEGMENT_TAMPERED`，`plan main` 捕获后退出 **2**、首行 `{code}: {detail}`；
   - 过期生成物（fixture 有事件但 `PROGRESS.md` 与派生不同）→ **2**，不是 3。
3. **半账本不能碰 T02 的 recover**：`plan` 只读，不得调用 `recover`、不得补建 current。
4. **派生口径不变**：只换事件来源；`derive` / `plan_render` 不改，`docs/PROGRESS.md` 重新生成后应与改动前一致。
5. **D-03 全仓断言**：扫描 `src/**/*.py` 与 `tests/**/*.py`，凡出现 `current.jsonl` 的代码只允许白名单；白名单必须包含 `ledger_store.py` 与 `_ledger_recover.py`，以及测试自身。不要用“文件名包含 test”这种宽口径放行所有测试。

## 7. 测试要求

- 新增 `tests/test_plan_segments.py`，至少：
  - 同一份账本切段前后 `derive` 输出逐字相同；
  - 切段后仍能读到归档事件（旧实现只读 current 会失败）；
  - 半账本子进程：2、首行码、无 Traceback；
  - no-ledger 子进程：3；
  - 全仓 `current.jsonl` 直读扫描（白名单见 D-03）。
- 新增 `tests/fixtures/stale-plan/`：最小可解析根 + 过期 `PROGRESS.md`；`plan --check` 必须 2（过期），不是 3（缺输入）。
- 测试用 tempdir 或夹具；不要依赖真实仓库账本的可变状态；不要写 `.lock` 到夹具。
- 断言首行码/退出码/逐字内容；不要只断言“非零”。

## 8. 收尾

1. 删除测试产生的 `.lock` / 临时文件。
2. 跑并记录：
   - `python -m unittest discover -s tests -t .`（0，条数）
   - `python -m unittest tests.test_plan_segments`（0）
   - `python -m codist.plan --write`（0）
   - `python -m codist.plan --check`（0）
   - `python -m codist.plan --check --root tests/fixtures/stale-plan`（2）
   - `python -m codist.plan --check --root tests/fixtures/no-ledger`（3）
   - 半账本临时根 `python -m codist.plan --check --root <half>`（2，首行 `E_SEGMENT_TAMPERED`，无 Traceback）
3. 回执写到执行器 `-o` 指定文件：结论、步骤表、交付物、X-01..X-04、改动清单、测试条数、风险；最后一行 `T04 回执结束。`

## 9. 纪律

- 遇合同缺口/歧义：只写 `propose(repair | fix-only | continue)` + 证据，然后停；不要改图纸/PRD 绕过。
- 不确定就 propose；完成后不要自评 accepted。
