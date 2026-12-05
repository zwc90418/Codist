# DRAW-M9B 共用规则：出 M9 余下五张图纸草稿（DRW-0026…DRW-0030，未注册）

你是本仓施工 worker。本轮**只写图纸草稿**：不注册、不 `--stage full`、不干跑、不 Git、不跑全量套件、不碰 `src/`+`tests/`。
每张图一份 `drawings/DRW-00NN.md`，写到 `codist.drawing check --stage list` 只剩 `E_DRY_RUN_MISSING` 的干净状态（干跑由督导随后补）。

## 0. 先读这四份，别凭记忆开工

| 文件 | 为什么要读 |
|---|---|
| `drawings/DRW-0025.md` | **结构照抄对象**（1829 行，`codist/drawing@7`，6 任务、12 个 case）。键名、粒度、`steps[].run` 形状、`done_when`/`expected`/`must_not`/`traces`/`touches`/`declarations` 的写法全部照它 |
| `prd/PRD-0001.md` 机器块 | 你的 REQ 与 AC 原文（`requirements[].req_id`、`acceptance[].ac_id`）。**逐字引用，不许改写判据语义** |
| `arch/ARCH-0001.md`（rev40，`codist-arch` 块） | 150 个模块的 `id`/`layer`/`path_prefix`/`responsibility`。**`modules[]` 只能从这里面挑，路径必须与 `path_prefix` 一致** |
| `dispatch/M9/SUPERVISOR-STATE.md` §十 | 五张图的分工与关键验收（权威分工表，比任何更早的文字优先） |

**编号冲突提醒**：`drawings/DRW-0025.md` 开头写「余下 6 条能力归 M9b（`DRW-0026`）」，那是 2026-11-25 早先的编号设想。
现在按 §十 的编号来：M9b 能力已拆成 `DRW-0026…DRW-0030` 五张图。**以你这份 prompt 的分工为准**。

## 1. 钉值（必须逐字写进 `prd`/`architecture.arch`）

- `prd`: `{"id": "PRD-0001", "rev": 40, "hash": "54fae0aff72f32e36cdd1bfa88491ec106980b3c5c6408368ec4cfddf70284cd"}`
- `architecture.arch`: **按 `arch/REGISTRY.json` 里 `revision` 最大的那一条**取 `arch_id` / `revision` / `arch_hash`
  （本轮会走到 rev41/rev42 以上，**别抄本文里的旧值**）：

  ```powershell
  py -X utf8 -c "import json;r=json.load(open('arch/REGISTRY.json',encoding='utf-8'))['archs'];a=max(r,key=lambda x:x['revision']);print(a['revision'],a['arch_hash'])"
  ```

  钉错的典型报错是 `E_ARCH_PIN_HASH` 或 `E_DRAWING_ARCH_STALE`。
- `milestone`: `"M9"`；`revision`: `1`；`schema`: `"codist/drawing@7"`
- `confirmation`：**先不写**（注册时由督导代签落 `drawing_hash`）。若 `drawing check` 报它的缺省是 block 级，按报错给出的最小占位写，并在 `report.md` 里记一笔。

## 2. ARCH 模块现状（决定你能声明什么）

`existing`（145 个）里已含：`ledger`、`ledger_core`、`ledger_store`、`ledger_view`、`ledger_shapes`、`ledger_codes`、
`dispatch`、`dry_run`、`drawing_archive`、`review*` 一整套、`worker*` 一整套、`agents_config`、
`supervisor`、`supervisor_config`、`supervisor_loop`、`supervisor_reconcile`、`supervisor_queue`、`supervisor_wake`、`supervisor_budget`。

`planned`（只剩 5 个）：`supervisor_brief`、`supervisor_lease`、`supervisor_handover`、`supervisor_preview`、`supervisor_adhoc`。

**规矩**：`modules[]` 里出现的 id 必须在上面这张清单里（`existing` 或 `planned` 都可以，DRW-0025 当年就声明了当时仍是 `planned` 的模块）。
**不许自创模块 id**——新模块要督导单开一次 ARCH 修订，你在 `report.md` 里列成「待 ARCH 裁定」，图纸里先用最接近的既有模块并在 `must_not` 里写明「模块边界不得因此扩大」。

## 3. 每张图必须齐的六段（照 DRW-0025 的章节顺序）

1. 标题 + 前言（一句话说清这张图吃什么能力、不吃什么）
2. `## 1. 范围` 表：里程碑 / 需求 / 验收 / PRD / ARCH 五行
3. `## 2. 模块与任务` 表：任务 × 模块 × 层 × 需求·AC × 主要交付与行为变化
4. `## 3. 验收用例` 段：逐条 `AC-xxx` 的 `case` 编号（c1/c2/…）与判据，**必须能对上 PRD 里该 AC 的 `cases` 定义**
5. `## 4. 禁写与不变式` 段：这张图引入的 `must_not` 清单（编号 + 一句话）
6. `## 5. 机器块`：```codist-drawing 围栏，顶层键顺序照 DRW-0025：
   `schema, drawing_id, revision, milestone, confirmation?, title, prd, architecture{arch,layers,modules,forbidden_edges,ceilings,entrypoints,wiring}, entry, scope, forbidden, tasks[]`

`tasks[]` 每项键：`task_id, title, kind, depends_on, order_reason, prerequisite, steps[], done_when, expected, must_not, deliverables[], traces[], touches[], declarations[]`。
`steps[]` 每步键：`n, do, intent(red|green|fix|evidence), expect, run{id, cmd, expect_exit}` 或 `evidence`。
**红探针在前**：每任务的第 1 步必须是能让新测试先红的可执行命令，`cmd` 里用 `{python}` 占位，别写死解释器路径。

## 4. 任务数、行数、测试

- 每张图 **3–5 个任务**，任务粒度照 DRW-0025（一个任务 = 一个能独立验收的行为切片）。
- 新建模块文件 ≤ 400 行；被改的既有文件必须在 `order_reason` 里写清「等量替换或先腾再增」，不得靠折叠语法绕过（见 OPS-LOG §50 的 D-CH21 教训）。
- 每任务 `deliverables[]` 里至少一个 `tests/test_*.py`（离线、假通道、假 worker，不连真实 DSH/网络）。
- 禁写集 `forbidden` 至少含 `prd/`、`arch/`、`ledger/`、`reviews/`、`reqdiscuss/`、`docs/plan.milestones.json`；`dispatch/*/dry-run.md` 与 `reviews/*.placeholder.json` 写到哪张图的禁写集，按 REQ-171 的口径判。

## 5. 验收（你自己跑，贴真实输出）

```powershell
cd F:\codist; $env:PYTHONPATH="F:\codist\src"; $env:PYTHONIOENCODING="utf-8"
py -X utf8 -m codist.drawing check --stage list drawings/DRW-00NN.md --json
```

- 期望：**唯一的 block 级 finding 是 `E_DRY_RUN_MISSING`**，其余最多 warn。
- 出现别的 block（schema/键名/REQ 引用/AC 绑定/模块映射/禁写集/任务图/行数上限）必须修到只剩 `E_DRY_RUN_MISSING`。
- **不要**手工造 `dispatch/DRW-00NN/dry-run.md` 消警告（那是督导签名绑定的产物）。

## 6. 不许

`prd/`、`arch/`、`ledger/`、`reviews/`、`reqdiscuss/`、`docs/plan.milestones.json`、`src/`、`tests/`、`.git`、
别的图纸文件（`drawings/DRW-00xx.md` 只写你自己那一份）。不跑全量套件。不 `codex exec`。不 `--stage full`。

## 7. 产物

- **草稿一律写 `dispatch/M9/DRAW-M9B/DRW-00NN.draft.md`，不要写进 `drawings/`**：
  `drawings/*.md` 一旦出现未注册的图纸，`09-closure` 与 `12-review-debt` 会立刻把它当成「已注册图纸缺评审债」而变红。
  注册（含干跑与 `--stage full`）由督导做，把草稿移进 `drawings/` 也是督导的一步。
- `dispatch/M9/DRAW-M9B/report-DRW-00NN.md`：首行 `STATUS: done`，含任务数、每个任务的 REQ/AC 绑定、
  `--stage list` 的 exit code 与 finding 代码计数、`git status --porcelain` 里你改的文件、
  以及「待 ARCH 裁定」清单（若空写 none）。
