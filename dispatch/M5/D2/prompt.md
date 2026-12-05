# M5 D2 派工：按 DRW-0015 施工（冷启动入口 7 条需求）

> 你按已注册的图纸施工，不重新设计。图纸：`drawings/DRW-0015.md`（rev2，`drawing_hash=3a2117ba…`，
> `drawing.validated` seq188）。它覆盖 REQ-32 + REQ-102…107 / AC-49 + AC-126…131 / 8 个任务。
> 产物：`src/**`、`tests/**`、`pyproject.toml`、`dispatch/DRW-0015/T01..T08/receipt.md`、`dispatch/M5/D2/report.md`。

## 1 基线（开工前复跑确认）

- HEAD `8e8a6ed`；账本 **188**；`PRD-0001` rev22（`82003cb6…`）；`ARCH-0001` rev8（`07b8869f…`）；plan rev13。
- 全量离线 **2147 tests OK**；`prd check`/`arch check`/`milestones check`/`plan --check`/`sources check --prd`/
  `claims check --prd`/`prd_revision scan`/`impact check`/`portability check --all`/`ledger verify --full`/
  `review_debt check` 全 0。
- `drawing check --stage list drawings/DRW-0015.md` 现在是 **2**，唯一 finding 是
  `E_AC_UNREACHABLE: AC-49 的 -m codist.next 解析不到 src/codist/next.py`。这是**你要消掉的第一个红灯**：
  T01 交付 `src/codist/next.py` 后，该命令必须退 0（严格门，不加 `--no-strict`）。

## 2 逐任务交付（以图纸为准，不要增删任务/AC）

| 任务 | kind | AC | 关键点 |
|---|---|---|---|
| T01 | build | AC-49 | `{python} -m codist.next`：阶段、唯一建议动作、该加载的 skill、被什么挡住；只读账本与注册事实，不取墙钟；不写任何东西 |
| T02 | build | AC-126 | `--preflight --json`：一次列全该阶段缺的制品（评审记录/占位/干跑/上游 pin/影响面记录），输出确定性；不写盘 |
| T03 | build | AC-127 | `{python} -m codist init demo`：空目录骨架 + OWNERS.json；幂等、不改已有文件、不写账本事件 |
| T04 | build | AC-128 | `{python} -m codist --help`：统一入口与 `-m` 同语义同退出码；`pyproject.toml` 加 `[project.scripts]`；未知子命令退 2 |
| T05 | build | AC-129 | `{python} -m codist prd confirm prd/PRD-0001.md`：重算摘要写 confirmation、不改内容、幂等、不符退 2 |
| T06 | build | AC-130 | `{python} -m codist.claims init --write`：增量合并，既有 verdict/摘要原样保留；`--reset` 需操作员确认；幂等 |
| T07 | build | AC-131 | `{python} -m codist.impact prd-candidates prd/PRD-0001.md`：REQ/AC 确定性 diff → 图纸 scope 映射 → 候选集；无映射必须显式写「无图纸可映射」 |
| T08 | integration | 无独占 | 七条 e2e + 全量离线 + 全门禁 + `plan --write`/`--check` 一致性；写 T08 收据 |

**顺序**：T01 → T04 → T02 → T03 → T05 → T06 → T07 → T08（T04 是统一入口，T02 的 AC 命令走它；也可并行但必须保证依赖）。

## 3 施工硬要求

1. **每一步都要真跑**：图纸里每个 `steps[].run`（`C-xx`）在交付时实际执行，退出码与 `expect_exit` 一致；
   收据里逐条写命令、实际退出码、关键 stdout 摘要。不许"计划检查"代替运行。
2. `done_when.evidence` 列的 `C-xx` 必须有一条可重跑的命令与落盘证据（测试文件或收据）。
3. `deliverables.produces` 里点名的符号（`next#main`、`prd#confirm`、`claims#init_merge`、
   `impact#prd_candidates`、`bootstrap#init_skeleton`、`__main__#main`）必须真的存在且被测试引用。
4. **T06 对真实 `reqdiscuss/codist/claims.json` 是零字节改动**：`--write` 跑完必须 `git diff --exit-code -- reqdiscuss/codist/claims.json`
   干净；若变了字节，停，写 `dispatch/M5/D2/blocked.md` 说明（不许把"改成一样"当修复）。
5. **T04 的安装测试必须离线**：`tests/test_cli_install.py` 不得 `pip install` 联网；用 `importlib.metadata`/子进程或
   `sys.executable -m codist` 证明"不设 PYTHONPATH 也能跑"的可复核等价（在临时目录里按需设置 `PYTHONPATH` 的方式要写清）。
6. 每完成一个任务写 `dispatch/DRW-0015/T0x/receipt.md`（命令、退出码、证据路径、改动文件）。
7. 全量 `py -3 -m unittest discover -s tests -t .` 必须 OK；不得删/弱化既有测试来换绿。
8. 所有新模块只允许这五个：`next.py`、`next_model.py`、`bootstrap.py`、`impact_prd.py`、`__main__.py`
   （ARCH rev8 已登记）；不许另造模块名。层归属按图纸：`next`/`__main__` cli、`next_model`/`impact_prd` domain、
   `bootstrap` io。

## 4 codex 评审（只读，必须到 P0=0 / P1=0）

先写 `dispatch/M5/D2/codex-task.md`，要求判：①每条 AC 是否由对应 step 真跑并命中退出码；②实现是否只做了图纸要求的事
（没有顺手改 PRD/ARCH/图纸/账本）；③T06 的增量合并是否真幂等、有没有可能清空 verdict；④T04 的等价性/退出码是否真写死；
⑤T02 的预检是否一次列全、输出是否确定；⑥T07 的候选集是否可复算、无映射是否显式；⑦T08 的收据是否与实跑一致。

```powershell
Get-Content dispatch/M5/D2/codex-task.md -Raw -Encoding UTF8 |
  codex exec -m gpt-6-astra -c model_reasoning_effort="high" -s read-only -C F:\codist `
  -o dispatch/M5/D2/codex-r1.md -
```

最多 4 轮；每轮单独存 `codex-r<N>.md`；P2 在 report 里逐条处置。

## 5 硬边界

1. **不写账本**（`ledger/**` 一律不碰；`drawing check --stage full` 也不跑）；不 `git add/commit`。
2. 不改 `prd/**`、`arch/**`、`drawings/**`、`docs/**`、`reviews/**`、`reqdiscuss/**`、`arch/impacts/**`。
3. 只写：`src/**`、`tests/**`、`pyproject.toml`、`dispatch/DRW-0015/**`、`dispatch/M5/D2/**`。
4. 不碰 14 张已注册图与既有收据；不重跑 `closure check`。
5. 中文 UTF-8 + LF；机器字段 ASCII；不写机器路径进仓库内容。
6. 越界或判据自相矛盾时写 `dispatch/M5/D2/blocked.md` 并停，不自行扩权。

## 6 汇报（`dispatch/M5/D2/report.md`）

- 「AC → 任务 → step id → 实际退出码 → 证据」矩阵（7 行）与 8 个任务的完成状态。
- 全量测试数、全门禁输出（含 `drawing check --stage list drawings/DRW-0015.md` 必须 0）。
- `git diff --stat`（只列允许路径）；`claims.json` 字节不变的证明。
- codex 每轮：命令、P0/P1/P2、结论；P2 处置表。
- 待督导裁决项（没有写"无"）。最后写 `dispatch/M5/D2/DONE.md`。
