# DRW-0018 / T01 收据（REQ-124 / AC-149）

> 结论先行：**T01 可收**（r4 评审）。四轮自评审，P0/P1/P2 全部为 0，遗留 P3 一条（见 §6）。
> 本收据记录可复跑的事实：命令、退出码、改动与评审轮次。
> 原始输出：`evidence-r4.txt`（最终证据命令）、`full-suite5.log`（最终全量）。
> 本轮只写 `src/codist/drawing_checks.py`、`src/codist/drawing_schema.py`、
> `tests/test_m5c_rules.py`、`tests/test_m5b_checks.py` 与 `dispatch/DRW-0018/T01/`；
> 未改 `prd/`、`arch/`、`drawings/`、`ledger/`、`reviews/`、`reqdiscuss/`；
> 未 commit、未 push。`git status --porcelain` 只有上述四个源码/测试文件与本目录。

## 1 结论

- T01 合同五步（C-01…C-05）与四个交付物（D-01/D-02/D-08/D-09）均已落地，最终证据
  7/7 命令退 0。
- 自评审 4 轮：r1、r2、r3 各 1 条 P2，均已修并复审；**r4 结论“可收”**，无 P0/P1/P2。
- 遗留 P3 一条（测试覆盖补强建议，不影响判据）；需要督导裁决：见 §6。

## 2 证据（逐条命令 + 退出码 + 关键输出）

解释器 `py`，`$env:PYTHONPATH='F:\codist\src'`。最终原始输出见 `evidence-r4.txt`。

| # | 命令 | 退出码 | 关键输出 |
|---|---|---|---|
| C-01 | `py -m unittest tests.test_m5c_rules.TechSubset.test_c1` | **0** | `Ran 1 test ... OK` |
| C-02 | `py -m unittest tests.test_m5c_rules.TechSubset.test_c2` | **0** | `Ran 1 test ... OK` |
| C-03 | `py -m unittest tests.test_m5c_rules.TechSubset.test_c3` | **0** | `Ran 1 test ... OK` |
| C-04 | `py -m unittest tests.test_m5c_rules.TechSubset.test_c4` | **0** | `Ran 1 test ... OK` |
| C-05 | `py -m codist.drawing check drawings/DRW-0018.md --stage list` | **0** | `pass` |
| — | `py -m unittest tests.test_m5b_checks` | **0** | `Ran 52 tests ... OK` |
| W-01 | `py -m unittest tests.test_m5c_rules.TechSubset` | **0** | `Ran 5 tests ... OK` |

全量（后台跑，`full-suite5.log`；r1/r2/r3 每轮整改后都重跑过，见 `full-suite2/3/4.log`）：

```text
Ran 2481 tests in 353.901s
FAILED (failures=1)
FAIL: tests.test_review_record.ReviewRecordShapeTest.test_real_root_with_real_record_has_zero_findings
AssertionError: 1 != 0
```

归因：该失败与 T01 无关，是**既有失败**。失败点是 `evaluate.run_chain` 的
`drawing.scope_refs` 机器检查：真实 `DRW-0018` 的 `scope.req_refs`（REQ-124/125/126）
在测试钉住的 PRD rev17 里不存在。已在 HEAD `4e467b5` 的干净 `git worktree`（临时目录，
未改任何文件）单跑同一条测试复现同一失败：

```text
$ py -m unittest tests.test_review_record.ReviewRecordShapeTest.test_real_root_with_real_record_has_zero_findings
AssertionError: 1 != 0
FAILED (failures=1)
```

除这条既有失败外，全量其余测试全过；本任务迁移的 `TechSubset`（两处）与新增
`test_m5c_rules` 均在其中。

C-05 的证据强度说明：`drawings/DRW-0018.md` 自身是 `@6`，而本判据只对 `@7` 生效
（合同第 41 行：“已注册 `@6` 图不回溯”），所以 C-05 只证明 `drawing check` 入口不因本次
改动变红，不证明规则在入口里被执行。为此在 `tests/test_m5c_rules.py` 补了
`TechSubset.test_entry_wiring`：用真实 `drawing.validate_machine` + `@7` 图 + 测试 ARCH，
证明声明 `requests` 会在 `/tasks/0/tech/0` 报 `E_TECH_SUBSET`。

## 3 改动文件与理由

| 文件 | 改动 | 为什么 |
|---|---|---|
| `src/codist/drawing_checks.py` | 删除 REQ-121 的文本抽词整段（约 250 行：`STDLIB_MODULES` / `TECH_COMMON_WORDS` / 上下文正则 / `_tech_candidate_ok` / `_tech_from_text` / `_tech_mentions` 等）；新增 `_tech_declarations`、`_arch_names`/`_tech_selected_sets`；重写 `check_tech_subset` | D-01：只比对显式 `tech`；`must_not`：不从自然语言抽技术选型；未声明不判；path 指向声明处 |
| `src/codist/drawing_schema.py` | `TOP_KEYS`/`TASK_KEYS` 加 `tech`；新增 `_check_tech`；`check_structure` 判 `/tech`，`_check_task` 判任务层 `tech` | D-08：图纸层与任务层 `tech` 为字符串数组；类型不对拒；未声明不判；`@6` 及以下不认识（`E_FIELD_UNKNOWN`） |
| `tests/test_m5c_rules.py`（新建） | `TechSubset.test_c1`…`test_c4` 逐条对应 AC-149；`test_entry_wiring` 补入口接线证据 | D-02；AC-149 的 verify.cases 命令就指向这四个方法 |
| `tests/test_m5b_checks.py` | 只迁 `TechSubset` 类与它的 `_tech_block` helper、同段注释与模块 docstring；五个旧方法保留名字但改为显式声明输入 | D-09：旧口径（文本抽词）按 REQ-124 迁移；其余类未动 |

关键判定口径：

- **判定面**：图纸层 `tech` 与任务层 `tasks[].tech`；path 分别是 `/tech/N` 与
  `/tasks/N/tech/M`。**不读** `do` / `expect` / `criterion` / `run.cmd` / `deliverables[].shape`。
- **未声明不判**：两处都没有 `tech`（或都是空数组）时直接返回，不读 ARCH、不报错；
  `tech: []` 是“声明为空”，同样放行。
- **已选集合**：`technology[].decision` 与 `build_buy[].chosen`（字符串或对象 `chosen.id`）。
  除整名字符串（忽略大小写）外，只从决定/已选/选项里提取**名字面**：
  字符串开头的名字，以及紧跟 `+`、`/`、`,`、`、` 的后继名字；`+` 有无空格都算分隔符，
  只有 `++` 结尾保留为名字（`C++`/`g++`）；遇到中文、括号、空白即停。说明性散文、
  否定项（`不采用 flock`）、括号内排除项、说明尾巴（`rebuild 只重建投影`）都不算已选
  ——不做整句分词（依据 r2/r3 评审的反例）。
- **双实现**：已登记的值（命中上述整名或名字面）直接放行；**未登记**的值命中
  `build_buy[].options` 的未选项、且同一行已有 `chosen` → 拒，消息含“同一能力出现
  两种实现”；其余未命中 → 未登记。`chosen` 本身就是该能力的决定记录，所以
  “已登记时放行”不需要额外字段。
- **`@7` 门**：`_needs_v7` 原样保留；`tech` 在 schema 层也按 `@7` 字段处理。理由：REQ-124
  属 `@7` 六条静态规则；若 `@6` 的 schema 接受 `tech` 而判据不运行，会出现“声明了但不判”
  的洞。**这一条是施工判断，合同没有逐字写“`tech` 只能出现在 `@7`”**，请评审/督导复核。

## 4 评审轮次

| 轮次 | 评审文件 | 结论 | P0/P1/P2/P3 | 处置 |
|---|---|---|---|---|
| r1 | `review-task-r1.md` → `codex-r1.md` | **不可收** | P2=1；P0/P1=0；P3=0 | 已修：先判已选集合、再判双实现；`test_c4` 补“chosen 与未选项共享名字”与“decision 明确登记两种实现”两例；r2 复审 |
| r2 | `review-task-r2.md` → `codex-r2.md` | **不可收** | P2=1；P0/P1=0；P3=0 | 已修：ARCH 已选名字改为显式“名字面”合同（开头名字 + `+`/`/`/`,`/`、` 显式连接；否定/说明性散文不算已选）；补否定性决定、说明尾巴、显式多名字列表的 c2/c3/c4 断言；r3 复审 |
| r3 | `review-task-r3.md` → `codex-r3.md` | **不可收** | P2=1；P0/P1=0；P3=0 | 已修：`+` 明确为分隔符（无空格/单侧空格都成立），只有 `++` 结尾保留为名字（`C++`）；补三种 `+` 写法与 `C++`/`portalocker+flock` 断言；r4 复审 |
| r4 | `review-task-r4.md` → `codex-r4.md` | **可收** | P0/P1/P2=0；P3=1 | P3 保留：`test_c3` 的四名字列表只声明并断言 `json`，未逐项断言 `argparse`/`pathlib`/`unittest`；判据本身已由词法推导与 2481 条全量覆盖，按合同 P3 可留（见 §6） |

## 5 与图纸的偏差 / `propose`

- 无偏离交付物清单的改动；未改图纸与 PRD。
- 唯一的施工判断是 `tech` 的 `@7` 字段门（见 §3 末），若督导认为应允许 `@6` 声明，
  改动只有 `_check_tech` 的版本门与对应测试。

## 6 需要督导裁决 / 遗留

1. **遗留 P3（不阻断）**：`tests/test_m5c_rules.py` 的 c3 用
   `decision="argparse + json + pathlib + unittest（全部标准库）"` 但只声明并断言了
   `json`；若名字解析在第二项后提前停止，该断言仍会通过。评审建议逐项声明
   `argparse`/`json`/`pathlib`/`unittest` 各断言一次。判据本身已由
   `codex-r4` 的静态推导与 `test_m5b_checks.Legacy` 全量覆盖；按合同 P3 可留，
   是否需要为它再开一轮由督导决定。
2. **C-05 的证据强度（需督导知悉）**：`DRW-0018` 自身是 `@6`，而判据只对 `@7` 生效，
   所以 C-05 只证明入口不因本次改动变红，不证明规则在入口里被执行；补充证据是
   `tests/test_m5c_rules.py::TechSubset.test_entry_wiring`（真实 `validate_machine`
   + `@7` 图 + 测试 ARCH，`/tasks/0/tech/0` 报 `E_TECH_SUBSET`）。若督导要求 C-05
   本身覆盖判据，需要另开一张 `@7` 图或在 T03 之后改 C-05。
3. **施工判断：`tech` 的 `@7` 字段门**：REQ-124 没有逐字写“`tech` 只能出现在 `@7`”，
   本轮按 `@7` 六条静态规则的既有门（与 `do` 一致）处理，避免“schema 接受但判据不跑”
   的洞。若督导认为应允许 `@6` 声明，改动只有 `_check_tech` 的版本门与对应测试。
4. **全量既有失败 1 条**：`tests.test_review_record...test_real_root_with_real_record_has_zero_findings`
   的 `drawing.scope_refs` 失败（真实 `DRW-0018.scope.req_refs` 在测试钉住的 PRD rev17
   里不存在），HEAD `4e467b5` 干净 worktree 单跑同样失败；与 T01 无关，未修。
5. 未 commit / 未 push；测试套件运行期间会写/回填 `docs/PROGRESS.md`，最终
   `git status` 未显示其变更（工作区只剩 §3 的四个文件与本目录）。
