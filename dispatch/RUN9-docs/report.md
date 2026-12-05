STATUS: done

# RUN9-docs 回执：把 RUN9 暴露的四处教学缺口补进码表与 skill

## 结论

四处缺口已补进 `docs/DRAWING-CODES.md` 与两片 skill；未改 `src/`、`tests/`、`prd/`、`arch/`、
`drawings/`、`ledger/`、`reviews/` 或其它 skill，没有改检查器、没有放宽任何门。自评审 r1
有 **3 条 P2、0 条 P0/P1**，修完复审 r2 **P0=0 P1=0 P2=0**。`codist.doctor --skills` exit 0、
无 `SKILL_DRIFT`；全量 unittest **2884 条 OK**（466.220s）。

## 1. 四处改动对照

| # | RUN9 缺口 | 落点 | 改前 | 改后 |
|---|---|---|---|---|
| 1 | `E_STEP_INTENT`×4：red 的 `expect` 点了边，`run.cmd` 没走到 | `docs/DRAWING-CODES.md` §8.21（384–441） | 只有表格里一句 fix | 新增「怎么让 run.cmd 走到点名的边」：入口前缀 / `module#symbol` 口径、2 条反例、2 条可照抄样板 |
| 2 | `E_MODULE_UNREACHABLE` + `E_WIRING_UNREACHABLE`：把 `__init__` 单列成模块 | 同文档 §8.15（162–184） | 只有表格里一句 fix | 新增「包初始化不是模块」：文件级模块 id、包初始化只走 `path_prefix`、不要造假边 |
| 3 | `review check` 的 `records=ok` 被当成“评审过了” | `skills/codist-review/SKILL.md`（19–34） | 只有 P0–P3、债务、收口三节 | 新增「M6 评审：能做什么 / 不能做什么」：只核记录、离线报告由评审者写、报告最低义务 |
| 4 | 出图时不知道 red 步怎么表达、模块怎么列 | `skills/codist-drawing/SKILL.md`（41–42） | 第 7 步只有“每条边都要 e2e + negative” | 第 7 步下两行指路，只指向码表对应小节，不复制判定细节 |

行数（改前 → 改后）：

- `docs/DRAWING-CODES.md`：433 → 516（+83）
- `skills/codist-review/SKILL.md`：54 → 71（+17）
- `skills/codist-drawing/SKILL.md`：93 → 95（+2）

新增小节行号：

- `docs/DRAWING-CODES.md:162-184`：`### 包初始化不是模块（E_MODULE_UNREACHABLE / E_WIRING_UNREACHABLE）`
- `docs/DRAWING-CODES.md:384-441`：`### 怎么让 run.cmd 走到点名的边（E_STEP_INTENT）`
- `skills/codist-review/SKILL.md:19-34`：`## M6 评审：能做什么 / 不能做什么`
- `skills/codist-drawing/SKILL.md:41-42`：第 7 步下两条指路

## 2. 逐字引用：反例

> - `{python} -m unittest tests.test_ledger_main` **不算**走到 `ledger#main`：命令里没有
>   `ledger` 与 `main` 两个 token——`test_ledger_main` 被下划线粘成一个词。
> - `{python} -c "…" # codist.demo run` **也不算**：`#` 之后是注释，不执行；去掉注释后
>   命令里没有入口，也没有 `codist.demo` 这个节点。

## 3. 逐字引用：两条可照抄样板

样板 A（red 打入口边；`e2e.cmd` 与 `run.cmd` 逐字相同即可命中）：

```json
{
  "n": 2,
  "do": "先写会红的入口负例测试",
  "intent": "red",
  "expect": "AssertionError: test_invalid_rejected 期待坏事件被拒，entrypoint:EP-01 的行为尚未满足",
  "run": {
    "id": "C-02-02",
    "cmd": "{python} -m unittest tests.test_contract_event_envelope",
    "expect_exit": 1
  }
}
```

样板 B（red 打 `module#symbol` 边；测试模块路径带出模块名与符号名）：

```json
{
  "n": 2,
  "do": "先写会红的 ledger#main 探针",
  "intent": "red",
  "expect": "AssertionError: test_c1 期待坏参数被 ledger#main 拒绝，AC-02/c1",
  "run": {
    "id": "C-02-03",
    "cmd": "{python} -m unittest tests.ledger.main.probe",
    "expect_exit": 1
  }
}
```

## 4. 证据

工作目录 `F:\codist`，`PYTHONPATH=src`，`PYTHONIOENCODING=utf-8`；逐条退出码见
`dispatch/RUN9-docs/run/exit-codes.txt`。

| 证据文件 | 命令（实际） | exit | 结果 |
|---|---|---:|---|
| `run/01-doctor-skills.out` | `py -m codist.doctor --skills` | 0 | 五片 + 路由齐全；review 71 行、drawing 95 行；无 `SKILL_DRIFT` |
| `run/02-line-budget.out` | `py -m unittest tests.test_skills_inventory -v` | 0 | 60 tests OK |
| `run/03-doctor-tests.out` | `py -m unittest discover -s tests -p "test_doctor*.py" -t .` | 0 | 23 tests OK |
| `run/90-unittest-all.out` | `py -m unittest discover -s tests -t .` | 0 | `Ran 2884 tests in 466.220s` / `OK` |
| `run/91-plan.out` | `py -m codist.plan --check` | 0 | `docs\PROGRESS.md 与派生结果一致` |
| `run/92-claims.out` | `py -m codist.claims check` | 0 | 无输出（通过） |
| `run/93-registry.out` | `py -m codist.drawing registry rebuild --check` | 0 | `drawings/REGISTRY.json 与账本一致：109 条` |
| `run/94-prd.out` | `py -m codist.prd check prd/PRD-0001.md` | 0 | 仅 `severity=warn` 的既有 `E_AC_UNREACHABLE`，无 block |

说明：提示词里的 `tests.test_skills_line_budget` 在本仓不存在；实际承担行数预算的是
`tests.test_skills_inventory`（`SkillInventory.test_c2_real_pieces_are_within_the_line_limits`
与 `doctor.SLICE_MAX_LINES/ROUTER_MAX_LINES`），因此 `02-line-budget.out` 用实际模块名。

## 5. 自评审

| 轮次 | 产物 | 结论 |
|---|---|---|
| r1 | `dispatch/RUN9-docs/codex-r1.md` | P0=0 P1=0 P2=3 |
| r2 | `dispatch/RUN9-docs/codex-r2.md` | P0=0 P1=0 P2=0 |

r1 的三条 P2 与本轮修法：

1. 「包初始化」段把 RUN9 现象写成必然判定 → 改为“RUN9 的 `id=__init__` 没有任何 wiring，于是
   同时丢两条”；并写明判定代码没有 `__init__` 特殊禁令，编 `__init__#...`/裸 `__init__` 边
   只能把 finding 藏起来，不是真实可接线能力。
2. 「点名边」缺 red 限定 → 小节开头改为“对 `intent: red` 的步骤”，并补 green 判
   `expect_exit=0` 与可观察 token，不判边匹配。
3. review skill 没说明在线 `run` 成功也只是运行记录 → 补“空 coverage、未声明独立性，不能放行；
   语义结论始终由评审者本人完成”。

评审者只读：未跑测试套件、未跑 `drawing check`、未写文件、未改代码。r2 用只读
`git diff`/`git status` 核对：仅三个允许文件有已跟踪改动，删除 0 行，原有码表行逐字未变。

## 6. 已知边界（故意没写进 skill 的内容）

- **skill 只给入口与指路**：`codist-drawing` 不写命令前缀 token 算法、两条反例、JSON 样板，
  也不写两个模块码的完整判据；这些只在 `docs/DRAWING-CODES.md`。
- **review skill 不复制字段表/schema**：只列报告最低义务（`input` / `coverage` / `findings` /
  `conclusion` / `brief` / `ac_verdicts`），精确形状与上限留给 `src/codist/review_schema.py`
  的 `REPORT_FIELDS` 与校验器。
- **没有改判定/门禁**：码表原有 `| 码 | 组 | fix | 归属任务 |` 行一字未动；没有为了让 RUN9
  的图过门去改 `drawing_checks.py` / `drawing_relations.py` / `drawing_codes.py` 或测试。
- **没有在 RUN9 沙箱重跑图**：本轮是文档轮，只验证文档与源码判定一致、现有测试全绿；不在
  本轮回写 RUN9 的 `drawings/DRW-0001.md`。
- **`review run` 的在线路径未实测**：离线沙箱没有 reviewer 通道；skill 只写清“在线 `run`
  成功也只是运行记录，语义结论仍由评审者完成”，不承诺通道可用。
