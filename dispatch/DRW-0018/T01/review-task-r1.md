# DRW-0018 / T01 自评审任务（r1）

你是只读评审者。评审对象是 codist 仓库 `F:\codist` 里 DRW-0018 / T01 的施工改动。
**不要运行测试套件**（`unittest discover` 会跑 5 分钟，且会写临时根；只读沙箱里也跑不了）。
只读文件、只读 diff，按 P0/P1/P2/P3 分级给 `file:line`，最后给 `可收 / 不可收`。

## 1 合同（图纸 T01 段，rev3）

- `task_id: T01`，`title: 技术选型判据改为显式声明`，`kind: build`，`depends_on: []`。
- 步骤（每条都是本任务要跑通的命令）：
  - C-01 `py -m unittest tests.test_m5c_rules.TechSubset.test_c1`
  - C-02 `py -m unittest tests.test_m5c_rules.TechSubset.test_c2`
  - C-03 `py -m unittest tests.test_m5c_rules.TechSubset.test_c3`
  - C-04 `py -m unittest tests.test_m5c_rules.TechSubset.test_c4`
  - C-05 `py -m codist.drawing check drawings/DRW-0018.md --stage list`
- 交付物：
  - D-01 `src/codist/drawing_checks.py`：`check_tech_subset` 只读显式 `tech` 集合；
  - D-02 `tests/test_m5c_rules.py`：`TechSubset` 四条 case；
  - D-08 `src/codist/drawing_schema.py`：`tech` 字段（图纸层与任务层，字符串数组，未声明不判）；
  - D-09 `tests/test_m5b_checks.py`：`TechSubset` 类迁到显式声明口径，其余类不许动。
- `done_when.fail`：把 `do` 里的普通英文词当技术选型；删掉未登记库的拒绝路径。
- `must_not`：从自然语言文本抽技术选型。
- 任务书额外要求：`check_tech_subset` 仍只对 `@7` 生效（`_needs_v7`），已注册 `@6` 图不回溯。

## 2 判据唯一权威（PRD-0001 rev30）

**REQ-124**（PRD 第 1565 行起，原文）：
> 图纸的技术选型只比对显式声明：图纸层或任务层的 tech 集合必须是已注册 ARCH
> technology[].decision 或 build_buy[].chosen 的子集。判据不得从 do / expect /
> criterion 等自然语言文本抽词；未声明 tech 的图纸不判此条。拒绝码沿用 E_TECH_SUBSET。

**AC-149**（PRD 第 3626 行起，原文）：
> 技术选型只认显式声明：c1 散文里出现 current/index 等词、tech 为空时放行；
> c2 声明未登记的第三方库被拒；c3 声明 ARCH 已登记的库被放行；
> c4 同一能力在 ARCH 未登记时出现双实现被拒，已登记时放行并留决定记录。
> verify.cases：c1…c4 分别执行 `tests.test_m5c_rules.TechSubset.test_c1`…`test_c4`。

来源讨论：`reqdiscuss/codist/2026-11-11-m5c-drawing-contract.md` 的
`## 图纸技术选型的判据只认显式声明`（明确“不得从 do/expect/criterion 抽拉丁词”，
`current`/`index`/`seq`/`payload`/`confirmed_at`/`e2e` 不是技术选型）。

## 3 改动清单与 diff 摘要

`git diff --stat`（相对 HEAD `4e467b5`）：

```text
 src/codist/drawing_checks.py | 419 ++++++++++---------------------------------
 src/codist/drawing_schema.py |  42 ++++-
 tests/test_m5b_checks.py     | 148 ++++++---------
 3 files changed, 186 insertions(+), 423 deletions(-)
```

另有未跟踪新文件 `tests/test_m5c_rules.py`（249 行）。

1. `src/codist/drawing_checks.py`
   - REQ-121 的文本抽词整段删除（约 250 行）：`STDLIB_MODULES`、`TECH_COMMON_WORDS`、
     `_TECH_CONTEXT_*`、`_PIP_INSTALL`、`_MODULE_FLAG`、`_IMPORT`、`_TOKEN`、
     `_package_shaped`、`_tech_candidate_ok`、`_tech_from_command`、`_tech_from_text`、
     `_tech_ignored_names`、`_tech_mentions`。
   - 新增 `_tech_declarations`：只收图纸层 `tech` 与任务层 `tasks[].tech`，
     返回 `(声明路径, 值)`；没有声明返回空列表。
   - 新增 `_tech_selected_sets`：从 `technology[].decision` 与 `build_buy[].chosen`
     构造已选集合（整名字符串 + 拉丁整词）；`options` 排除与 `chosen` 相同的一项。
   - 重写 `check_tech_subset`：`_needs_v7` 门不变；无声明直接返回（不读 ARCH）；
     有声明但读不到钉住的 ARCH → 一条 `E_TECH_SUBSET` 在 `/architecture/arch`；
     逐条声明判定，path 是 `/tech/N` 或 `/tasks/N/tech/M`；
     命中“有 chosen 的行”的未选项 → 消息含“同一能力出现两种实现”，
     否则未命中已选集合 → 未登记。
   - 保留 `_LATIN_TOKEN` / `_latin_tokens`（ARCH 决定是散文）与 `_load_pinned_arch`。
2. `src/codist/drawing_schema.py`
   - `TOP_KEYS` 与 `TASK_KEYS` 加 `tech`；新增 `_check_tech`：
     `@7` 起接受字符串数组；`@6` 及以下 `E_FIELD_UNKNOWN`；非数组 `E_TYPE_MISMATCH`；
     非字符串元素 `E_TYPE_MISMATCH`；空白条目 `E_FIELD_OUT_OF_RANGE`。
   - 顶层在 `check_structure` 里判 `/tech`，任务层在 `_check_task` 里判 `/tasks/N/tech`。
   - 版本门是施工判断：REQ-124 属 `@7` 六条静态规则，与 `do` 一致按 `@7` 字段处理
     （`_needs_v7` 在 `@6` 不判；若 schema 在 `@6` 也接受 `tech`，会出现“声明了但不判”的洞）。
3. `tests/test_m5c_rules.py`（新建）
   - `TechSubset.test_c1`：`do` 里 current/index/seq/payload/confirmed_at/e2e、`tech: []`
     与“两处都没声明”都 0 finding；`@6` 图即使写未登记库也不判（不回溯）。
   - `test_c2`：任务层/图纸层未登记库各报一条，path 指声明处；options 未选项且该行无
     chosen 仍拒；`tech` 非数组/非字符串元素/`@6` 图声明都在结构层被拒
     （对应 D-08 与图纸 W-04 的 negative_case）。
   - `test_c3`：decision 散文按拉丁整词命中；`chosen.id` 对象形式命中；
     合法的图纸层+任务层 `tech` 能过 `check_structure`。
   - `test_c4`：chosen=portalocker、options=[portalocker,flock] 时声明 flock → 拒且消息含
     “两种实现”；声明 portalocker → 放行（chosen 即决定记录）；decision 里的 Python → 放行。
   - `test_entry_wiring`（补充证据，W-01）：用 `drawing.validate_machine` + 测试 ARCH
     跑真实入口，确认 `@7` 图的 `tasks[0].tech=["requests"]` 在 `/tasks/0/tech/0` 报
     `E_TECH_SUBSET`，证明规则真的接进 `run_checks`。
4. `tests/test_m5b_checks.py`
   - 只动 `TechSubset` 类、它的 `_tech_block` helper、该段注释与模块 docstring。
   - 五个旧方法保留名字、改成显式声明输入：未登记库、已登记 decision 放行（并回归
     “散文里的命令/import/pip 词不再产生 finding”）、双实现拒、“真注册 ARCH 再读”的
     放行、`chosen.id` 放行。其余类未动。

## 4 证据（本机实测，原始输出 `dispatch/DRW-0018/T01/evidence-r1.txt`）

```text
$ py -m unittest tests.test_m5c_rules.TechSubset.test_c1        EXIT=0  Ran 1 test ... OK
$ py -m unittest tests.test_m5c_rules.TechSubset.test_c2        EXIT=0  Ran 1 test ... OK
$ py -m unittest tests.test_m5c_rules.TechSubset.test_c3        EXIT=0  Ran 1 test ... OK
$ py -m unittest tests.test_m5c_rules.TechSubset.test_c4        EXIT=0  Ran 1 test ... OK
$ py -m codist.drawing check drawings/DRW-0018.md --stage list  EXIT=0  pass
$ py -m unittest tests.test_m5b_checks                          EXIT=0  Ran 52 tests ... OK
$ py -m unittest tests.test_m5c_rules.TechSubset                EXIT=0  Ran 5 tests ... OK
```

全量（后台跑，`dispatch/DRW-0018/T01/full-suite2.log`）：

```text
Ran 2481 tests in 345.716s
FAILED (failures=1)
FAIL: tests.test_review_record.ReviewRecordShapeTest.test_real_root_with_real_record_has_zero_findings
AssertionError: 1 != 0  （machine check: DRW-0018 的 scope.req_refs 指不到 PRD rev17 的条目）
```

该失败在 HEAD `4e467b5` 的干净 worktree 上单跑同一条测试同样失败（`git worktree add --detach`
临时根，未改任何文件），与本次改动无关；详见收据 §2。其余 2480 条全过。

## 5 请重点审的点

- c2 的 path 是否真的只指向声明处；c4 的双实现判定是否覆盖“options 未选项 + 该行已有
  chosen”，以及 selected 与 dual 同时命中时的先后是否与 AC 一致。
- `@6` 不回溯：`_needs_v7` 门是否仍然生效；`tech` 的 `@7` 字段门是否算超出合同（若认为
  应当允许 `@6` 声明，请给出依据与后果）。
- 是否还有任何从 `do`/`expect`/`criterion`/`run.cmd` 抽词残留；被删 helper 是否有测试或
  生产代码引用（`dispatch/M5B/R2/T01/probe_rv08*.py` 是历史探针，不在测试套件里）。
- `tests/test_m5b_checks.py` 是否只动了 `TechSubset` 类（含它的 helper 与同段注释/docstring）。
- 有没有空断言、`skipTest`、吞异常；是否断言了整句中文文案。
- 收据路径：`dispatch/DRW-0018/T01/receipt.md`（本轮评审后更新）。

## 6 输出格式

逐条列 `[P0|P1|P2|P3] file:line — 问题 — 建议`；P0/P1/P2 必须修，P3 可留但会写进收据。
最后一行给 `结论：可收` 或 `结论：不可收`，并说明理由。
