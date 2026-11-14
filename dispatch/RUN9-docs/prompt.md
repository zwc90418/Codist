# RUN9-docs：把 RUN9 暴露的四处教学缺口补进 skill 与码表（不改任何判定代码）

你是本仓施工 worker。工作区 `F:\codist`（Windows，Python 3.12，只用标准库）。

RUN9（冷启动沙箱 `E:\codist_run9`，工具=当前 HEAD）在本轮**没能把图画进注册**：`drawing check`
终态 6 条 finding（`E_MODULE_UNREACHABLE×1`、`E_WIRING_UNREACHABLE×1`、`E_STEP_INTENT×4`），
另有 4 条 `covers` warning；`review check` 只回 `records=ok`，冷启动 agent 拿不到任何语义评审结论。
我（督导）已判定：**六条 finding 里没有一条是"检查器错了"**，四条都是**文档没教会**。本轮只补文档，
**不许改判定代码、不许放宽任何门**。

## 一、四处要补的（逐条给验收口径）

### 1 `docs/DRAWING-CODES.md`：`E_STEP_INTENT`（第 362 行那条）补"怎么让 run.cmd 走到点名的边"

判定事实（我读的源码 `drawing_checks.py::_step_runs_edge`）：

- **入口边**（`entrypoints[].id` / `entrypoint:EP-xx`）：`run.cmd` 去掉 shell 注释后，
  必须与 `invoke` 或 `e2e.cmd` **命令前缀一致**（`{python} -m codist.…` 那一段）；
- **wiring 节点**（`module#symbol`）：去注释后的命令必须**同时出现模块名与符号名**；
- **反例**（必须写进去）：`{python} -m unittest tests.test_ledger_main` **不算**走到 `ledger#main`——
  命令里没有 `ledger` 与 `main` 两个 token；`'{python} -c "…" # codist.demo run'` 也不算，
  注释不执行。
- 给出**两条可直接照抄的样板**：一条 red 打入口边、一条 red 打 `module#symbol` 边。

### 2 `docs/DRAWING-CODES.md`：`E_MODULE_UNREACHABLE` / `E_WIRING_UNREACHABLE` 补"包初始化不是模块"

判定事实：`architecture.modules[].id` 必须是**能被 wiring 的 `module#attr` 端点触达**的模块；
`__init__` 是包初始化、没有 `module#attr` 端点，**声明它必然同时触发**
`E_MODULE_UNREACHABLE` 与 `E_WIRING_UNREACHABLE`（RUN9 就是这样丢的两条）。
写清：包的实际能力要按**文件级模块 id** 声明（如 `ledger`、`review_checks`），
包初始化只在 `modules[].path_prefix` 里体现，不要单独占一条 `id=__init__`。

### 3 `skills/codist-review/SKILL.md`：补 M6 评审的"能做什么 / 不能做什么"

判定事实（RUN9 实测）：

- `codist.review check --type drawing` **只核已有评审记录**，不生成报告——RUN9 里它只回
  `records=ok`，冷启动 agent 误以为"评审过了"；
- 要**生成** `codist/review@2` 报告得走 `review run`（需要 reviewer 通道；离线沙箱没有通道 →
  必然走不通），所以离线场景下报告是**评审者本人写**的，工具只负责校验与门禁；
- 报告必须带 `input`（制品字节哈希 + 上游 pin + rubric 版本）、`coverage`（锚点/REQ/AC/task）、
  `findings[]`、`conclusion`、`brief`，且 `ac_verdicts` 要覆盖**全部 AC**；`weak`/`unverifiable`
  必须给替代验证（命令或文件）。
- 写清"**别把 `check` 的 `records=ok` 当成放行**"——这是 RUN9 里真实发生的误解。

### 4 `skills/codist-drawing/SKILL.md`：第 40 行「entrypoints / wiring」那一句补一个指路

只加 2–4 行：red 步骤怎么表达才过 `E_STEP_INTENT`，以及包初始化不要单列模块，**指向**
`docs/DRAWING-CODES.md` 的对应小节（不要在 skill 里复制判定细节——skill 只给入口与指路）。

## 二、硬规矩

1. 只写：`docs/DRAWING-CODES.md`、`skills/codist-review/SKILL.md`、`skills/codist-drawing/SKILL.md`、
   `dispatch/RUN9-docs/`。
2. **不许改** `src/`、`tests/`、`prd/`、`arch/`、`drawings/`、`ledger/`、`reviews/`、`skills/` 里其它文件。
3. **不许放宽判定**：不许为了让 RUN9 的图过门去改检查器或改码表语义；本轮是**教人怎么写对**，
   不是**让门变松**。
4. 行数预算：`skills/*/SKILL.md` 每片 ≤200 行（现最大 93 行），`skills/codist-router/SKILL.md` ≤50 行；
   改完 `py -m codist.doctor --skills` 必须仍 exit 0、无 `SKILL_DRIFT`。
5. 不 Git；不伪造证据；中文 UTF-8；机器字段/文件名 ASCII。
6. 报告只能在评审产物落盘后写；`report.md` 首行 `STATUS: done`。

## 三、证据（`dispatch/RUN9-docs/run/`）

```bat
set PYTHONPATH=src
set PYTHONIOENCODING=utf-8

py -m codist.doctor --skills                                  > run/01-doctor-skills.out 2>&1
py -m unittest tests.test_skills_line_budget -v                > run/02-line-budget.out 2>&1   :: 若该模块名不同，改用它实际的名字并写明
py -m unittest discover -s tests -p "test_doctor*.py" -t .     > run/03-doctor-tests.out 2>&1
py -m unittest discover -s tests -t .                          > run/90-unittest-all.out 2>&1
py -m codist.plan --check                                      > run/91-plan.out 2>&1
py -m codist.claims check                                      > run/92-claims.out 2>&1
py -m codist.drawing registry rebuild --check                   > run/93-registry.out 2>&1
py -m codist.prd check prd/PRD-0001.md                         > run/94-prd.out 2>&1
```

口径：全 exit 0；全量基线 **2884**（写实际数字）。
另在收据里贴：三处改动的前后行数、新增小节的行号范围、以及**逐字**引用你补进去的"反例"与"样板"。

## 四、自评审

`review-task-r1.md`：让评审者只读审查——①补的内容与 `drawing_checks.py` 的真实判定是否**逐条一致**
（尤其"命令前缀一致"与"同时出现模块名与符号名"）；②有没有把判定细节复制进 skill（应只在码表里）；
③有没有顺手放宽任何门或改代码；④`E_MODULE_UNREACHABLE` 那段是否说清了"包初始化不占 module id"。
**评审者只读、不跑测试套件。**

```bat
Get-Content dispatch/RUN9-docs/review-task-r1.md -Raw -Encoding UTF8 | codex exec --skip-git-repo-check -m gpt-6.1-sol -c model_reasoning_effort="high" -s read-only -C F:\codist -o dispatch/RUN9-docs/codex-r1.md -
```

P0/P1/P2 修完再复审，直到 0/0/0。

## 五、回执

`dispatch/RUN9-docs/report.md`（首行 `STATUS: done`）：四处改动的前后对照、逐字引用的新增片段、
行数与 doctor 结果、评审计数、已知边界（哪些内容故意没写进 skill）。写完发：

```bat
py scripts/send_session.py --session-id session-5e9d7bf4-5488-4182-b7fd-4454d82028e6 --text "RUN9-docs done: dispatch/RUN9-docs/report.md"
```
