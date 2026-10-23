# DRW-0001 rev23 独立评审（reviewer-1）

**结论：不能收。**

一句话：D-18、C-16、`plan` 真加锁、seq 40 追加这四件事确实做了，但四份新收据里只有 D-18 的接进了合同；`forced` 把 `writes` 的收紧又打开一个口子，`created` 仍是死类、`modified` 只认围栏不认目标字段，①的“派生分类”在 rev22 自己的两个契约提交上就失效，而且 rev23 自己的主施工提交 `7ed3163` 拿任何一个 `--task` 判都越界。工具还是没有真正判住自己。

> 评审对象：最终 HEAD `b786728`（`rev23: wire head_paths into scope_drift check and prove the tightened declarations`），`drawings/DRW-0001.md` rev23，`drawing_hash=78e5f8fed299ad18…`，账本 seq 40。
> 说明：开始读时 HEAD 是 `e7c3fc4`，工作区里的 `scope_drift.py` 是 529 行的未提交状态；13:33:52 `b786728` 落地（相对 `e7c3fc4` +14/-2 行 `head_paths`，并新增 90 行 `test_declaration_tightening.py`），随后我按 `b786728` 重读，本评审一律以 `b786728` 为准。回执 `dispatch/DRW-0001/T03/r4/README.md` 与账本 seq 40 都早于这个提交，见 p1-7。
> 方法：只读仓库；所有写盘动作在 `$env:TEMP` 的临时副本/临时根里做；仓库工作树全程干净，唯一写入是这份评审文件。没有改图纸、PRD、代码、账本、`reqdiscuss/**`。

## 0. 机械基线

```
$env:PYTHONPATH='src'
python -m unittest discover -s tests -t .          -> Ran 446 tests, OK, exit 0
python -m codist.drawing check drawings/DRW-0001.md -> pass, exit 0
python -m codist.drawing check drawings/DRW-0001.md --stage list -> pass, exit 0
python -m codist.prd check prd/PRD-0001.md         -> exit 0（15 条 E_AC_UNREACHABLE 全是 warn）
python -m codist.sources check                     -> exit 0
python -m codist.milestones check                  -> exit 0
python -m codist.plan --check                      -> exit 0
python -m codist.ledger verify --full              -> exit 0
git diff f519827 HEAD -- .gitignore ledger/current.jsonl
  -> .gitignore 删 1 行（ledger/*.lock），ledger 追加 1 行（seq 40）
git diff HEAD~3 -- .gitignore                      -> 空
  （因为 b786728 把“D-18 提交”变成了 HEAD~3；正确窗口是 f519827..HEAD 或 7ed3163^..7ed3163）
```

`drawing_hash` 重算 = `78e5f8fe…`，与 `confirmation.drawing_hash`、`REGISTRY.json` rev23、`DRW-0001.rev23.json` 的 `json_hash` 都对得上；`drawing check` 的 `pass` 不是问题。**问题在合同、收据和自判上。**

定向测试：

```
tests.test_contract_author              -> Ran 3 tests, OK
tests.test_revision_rewritten           -> Ran 1 test, OK
tests.test_declaration_tightening       -> Ran 6 tests, OK
tests.test_scope_reverse                -> Ran 4 tests, OK
tests.test_gitignore_lock_rule          -> Ran 3 tests, OK
tests.test_plan_segments                -> Ran 11 tests, OK（没有一条持锁用例）
tests.test_ledger_busy                  -> Ran 6 tests, OK（全是 mock）
```

干净 `git archive HEAD`（无 `.git`、无 `ledger/HEAD.json`）：

```
tests.test_contract_author -> FAILED (failures=8), exit 1   # git: not a repository
tests.test_gitignore_lock_rule -> FAILED (failures=2), exit 1
tests.test_scope_reverse -> OK (skipped=4)
```

## 1. 督导裁定核对表

| 裁定 | 状态 | 依据 |
|---|---|---|
| ① 自判派生分类 | **修了但有问题** | `test_contract_author` 确实读了 git、块和 registry，不是纯手写清单；但 `classify_segment` 只取“最新一条契约提交”，不执行“同一 rev 至多一条”“契约提交先于该 rev 所有任务提交”。rev22 段里 `506ee42` 与 `e615eac` 都是契约提交，`classify_segment(22)` 仍返回 `(e615eac, [])`。rev23 段里 `b786728` 在 `e7c3fc4` 之后，`classify_segment(23)` 也返回 `(e7c3fc4, [])`。`7ed3163` 用 T01/T03/T04/T05/T06/T07 任一个判都 `E_SCOPE_DRIFT`，且不在反判清单里。 |
| ② `plan` 加锁 | **修了但有问题** | 实现是真的：临时根持锁跑 `python -m codist.plan --check --root <tmp>` -> `rc=4` 首行 `E_LEDGER_BUSY`；不持锁 `rc=0`；没有死锁（`load_events` 走 `ledger_store.events()`，不再拿锁）；缺 `ledger/` 时退 3 且不建目录。但**收据是 mock**：`test_ledger_busy.py:54-58` patch `codist.plan.load_events`；`test_plan_segments.py` 11 条里没有一条 `.locked()`。X-05/C-07、X-09/C-15 都不证明“真实持锁”。 |
| ③ `writes` 收紧 | **修了但有问题** | `^src/`、`tests/test_*.py`、模块 `path_prefix` 确实被 `_writes_violation` 挡住；前导 `./` 与 `tests\test_x.py` 会被 `_relative_path` 归一化后挡住。但新加的 `forced` 不受这三条约束（见 p1-1）；`created` 仍是死类（见 p1-2）；`modified` 只判“`+` 行是否在围栏里”，纯删除、围栏内改任意字段都过（见 p1-2）。`head_paths` 现在由 `check` 传入（`scope_drift.py:515`），但它是通过 `git ls-tree` 读 HEAD，违反合同的“不读 git”（见 p1-6）。 |
| ④ 重号即拒 | **修了但有问题** | 行为成立：改标题后 `drawing check` rc 2、事件 40 → 40、registry 不变。但 `E_REVISION_REWRITTEN` 同时由 registry 的 `check_revision`（`drawing_schema.py:366-368`）和账本的 `_check_ledger_revision`（`drawing.py:101-127`）发出；`test_revision_rewritten.py` 的基线输出是两条 `E_REVISION_REWRITTEN` + `E_CONFIRMATION_STALE`，无法区分是哪条路径。把 rev23 的 ledger/registry 记录分别删掉，任一单独仍会出 `E_REVISION_REWRITTEN`；两条都删掉只出 `E_CONFIRMATION_STALE`，事件/registry 仍然不变。测试**确实断言了**“不写事件、不改 registry”（`test_revision_rewritten.py:54-55`），这两条成立；缺的是把“重号”从 stale confirmation 里隔离出来。测试也**不在任何 C / `done_when`** 里（见 p1-4）。 |
| ⑤ 判据 1 改口径 | **未达** | C-17 与 C-18 都指向 `tests.test_scope_reverse`；C-18 因为清单里没有 T03 行而空转。三个新测试（`test_contract_author`、`test_revision_rewritten`、`test_declaration_tightening`）都没有对应的 C；全量 discover 是它们唯一的入口。回执的 C 表只有 8 行，很多 C 没有出现在表里（见 p1-4、p1-5）。 |
| D-18 | **已修** | `.gitignore` 真的删了 `ledger/*.lock`；`git check-ignore -v --no-index` 对根账本与 `tests/fixtures/replay/ledger/.lock` 都命中 `.gitignore:6:**/ledger/*.lock`；`tests.test_gitignore_lock_rule` 3 条 OK；对照试验（只留 `ledger/*.lock`）确实会失败。残留：X-10 仍说“第 7 行”“跑 rotate”“两种处置”，见 p2-2。 |
| C-16 | **已修** | `tests/test_gitignore_lock_rule.py` 存在；`python -m unittest tests.test_gitignore_lock_rule` 3 条 OK；`ModuleNotFoundError` 不再出现。残留：干净 archive 里这个模块会失败（依赖 `.git`），见 p2-5。 |

## 2. 上一轮 p1 核对表

（`c` = `independent-c.md`，`d` = `independent-d.md`）

| 上轮 p1 | 状态 | 依据 |
|---|---|---|
| c-P1-1 能力越界（五个既有文件） | **部分修** | `writes` 收紧后 `src/` 与 `tests/test_<模块>.py` 被挡住；T03 的 `tests/test_ledger_e2e.py` 仍无任何声明：`judge(..., T03)` 实测 `E_SCOPE_DRIFT`，T03 D-02（L2176）仍写着“只把 e2e 的事件数断言改走 `Ledger.events()`”，代码没改。 |
| c-P1-2 收据可执行 | **未修** | C-17 命令是真的（4 条 OK），但 `rev22-commits.txt` 仍只有 T01/T04/T05/T06/T07 五行；T03 的 `b097631`/`cf6bf27` 仍不在表里；C-18 空转（见 p1-5）。 |
| c-P1-3 / D-17 EP-03 | **已修**（p2 残留） | `EP-03.created_by` 已是 T01（L347）；`31d1d34` 仍被点名。T01 仍没有 C-13，散文 L25 仍把它说成能力表收据。 |
| c-P1-4 / D-18 | **已修** | `.gitignore` 已改，C-16 指向真实模块；X-10 的“两种处置/rotate/第 7 行”是旧的（p2-2）。 |
| c-P1-5 / D-16 busy | **修了但有问题** | `plan` 真退 4（实测）；但 `test_ledger_busy` 全 mock，`test_plan_segments` 无锁测试；`ledger` 的“三个子命令不抢锁”仍是假的（`rotate` 真拿锁，退 2 只是被 `except` 接住）。 |
| c-P1-6 / D-15 能力表 | **已修（行为）** | 31/31、未知空集、`E_CAPABILITY` 都成立；但 C-14 仍跑 `tests.test_ledger_codes`，X-08 的能力表断言在 `tests.test_capability_table`，C-14 不跑它（p2-3）。 |
| c-P1-7 / T06 `missing_ok` | **未修** | `tests/test_cli_exit.py:99` 仍是 `.unlink(missing_ok=True)`；T06 D-03（L1833）仍写“改成先判存在再删”（p2-8）。 |
| c-P1-8 / T03 白名单 + T04 属主注释 | **未修** | `tests/test_plan_segments.py:24` 仍是泛泛注释，没有 T04/属主/理由；T03 D-02 的 e2e 改动没做。 |
| c-P1-9 / D6 编号 | **已修** | D6 → T07 D-05，机器块一致。 |
| c-P1-10 / T05 D-06 摘要 | **已修**（p2 残留） | `detail`、固定文案、≤60 字符都成立；C-07 仍指旧 `tests.test_scope_drift`，新断言在 `test_scope_drift_rev22`。 |
| d-P1-1 rev22 改写 seq 39 | **已修**（行为） | seq 39 从 `e615eac` 到 HEAD 逐字未变；seq 40 是追加；`git diff e615eac HEAD -- ledger/current.jsonl` 只有 1 行 insertion。注意：①的分类仍把 `e615eac` 当“唯一有效契约提交”，等于把这次改写制度化了（p1-3）。 |
| d-P1-2 C-17/C-18 自判 | **未修** | C-18 仍空转；`cf6bf27` 仍不在清单；`forced` 虽然让 `judge(cf6bf27, T03)` 变成 `[]`，但没有收据跑它（p1-5）。 |
| d-P1-3 规则⑤五类声明 | **修了但有问题** | `writes` 收紧；`created` 仍是死类；`modified` 只判围栏；新增的 `forced` 是更宽的后门（p1-1、p1-2）。 |
| d-P1-4 收据指向旧测试 / C-16 不存在 | **修了但有问题** | C-16 修好；C-14、C-07、C-05 仍指旧测试；三个新测试没有进合同（p1-4）。 |
| d-P1-5 D-16 plan 不持锁 | **修了但有问题** | 实现修了（实测 rc 4）；收据仍是 mock（p1-6）。 |
| d-P1-6 D-18/C-16 | **已修** | 文件与测试都到位；X-10 仍旧（p2-2）。 |
| d-P1-7 T03 e2e / T04 注释 / T06 `missing_ok` | **未修** | 三件都还是老样子（p2-8）。 |

## 3. 新的 p1

### p1-1 `forced` 是绕过 `writes` 收紧的第六类声明，且没有任何测试或合同落点

- **位置**：`src/codist/scope_drift.py:304-340`（读 `forced`，只检查非空 reason 和 forbidden）、`:425-426`（`forced` 直接放行）；T03 `declarations.forced`（L2474-2479）；图纸 L155、T05 D-07（L1643）；`r4/README.md` §6 称它是“第五类声明”。
- **现象**：`forced` 只做“reason 非空 + 不在 forbidden”，不做 `_writes_violation`，也不要求路径在 HEAD 里存在、不要求它是“既有测试/文档”。T03 可以用它认领任意 `src/**`、任意 `tests/test_<模块>.py`、任意模块的 `path_prefix`。这正好抵消裁定 ③ 的三条收紧。
- **依据**（同一 `judge`，合成 diff，临时进程内）：
  ```
  T03 + forced: [{"path":"src/codist/ledger_store.py","reason":"x"}]  -> []
  T03 + writes: ["src/codist/ledger_store.py"]                        -> E_SCOPE_DECL_INVALID
  ```
  `tests/` 下没有任何 `forced` 用例；`grep forced tests/` 为空。
- **建议修法**：`forced` 要么删掉（用 `writes` 的窄规则 + 显式 owner 列表），要么至少对 `src/**`、`tests/test_<模块>.py`、模块 `path_prefix` 做与 `writes` 相同的拒绝，并要求 `path in HEAD`；补正反两条测试和一条 C。不要把“按文件指名”写成“绕过属主”。

### p1-2 `created` 仍是死类；`modified` 只认围栏，不认目标字段；纯删除与围栏内改任意字段都能过

- **位置**：`src/codist/scope_drift.py:336-340`（`created` 只做 HEAD 检查）、`:423-459`（`_judge_file` 从不查 `("created", path)`；`modified` 只收集 `change.kind == "+"`）；`_inside_machine_block`（`:364-386`）；图纸 T05 D-07（L1643）、L115。
- **现象**：
  1. `created` 被写进 `allowed`，但 `_judge_file` 没有 `created` 分支。一个“HEAD 里不存在、diff 是修改”的文件，带 `created` 仍报 `E_SCOPE_DRIFT`；一个“HEAD 里不存在、diff 是新增”的文件，不带 `created` 也因规则①放行。因此 `created` 既不能放行它声称的“该任务创建了这个既有路径”，也没有不可替代的作用。
  2. `modified` 只检查“`+` 行是否在 `codist-drawing` 围栏里”。纯删除（只有 `-`）`outside` 为空，直接放行；围栏内改任意字段（哪怕不是“目标字段”）也放行。
- **依据**：
  ```
  created absent-in-HEAD + modified diff -> E_SCOPE_DRIFT
  created absent-in-HEAD + new diff      -> []        # 规则①本来就会放行
  modified pure deletion (no + lines)    -> []
  modified inside fence, unrelated field -> []
  ```
- **建议修法**：要么实现 `created` 的授权分支（并真正区分“本任务先前创建”），要么把这类从合同和实现里删掉；`modified` 必须校验“变更落在声明的目标字段/行区间”，并覆盖纯删除；补 `created` 正例、`modified` 纯删除、围栏内改非目标字段三条测试，接进 C。

### p1-3 ①的派生分类没有执行“同一 rev 至多一条”和“契约提交先于所有任务提交”；rev23 自己的施工提交没有被自判

- **位置**：`tests/test_contract_author.py:105-121`（`contracts[-1]`、`after` 只找“后面的契约提交”）、`:125-128`（测试名 `..._exactly_one_...`）；`revision_of`（`:61-63`）；图纸 L42（指向不存在的 T03 D-05）。
- **先回答“是不是真派生”**：一半一半。`ALLOWED_PREFIXES`/`ALLOWED_EXACT` 仍是手写允许集（这是裁定 ①(a) 的规格，本身可以接受）；判定确实读了 `git show`、块重算和 registry，不是把排除清单换个写法。但**真正决定“谁是契约提交”的策略**只有“碰允许集 + hash 对得上”，没有派生裁定 ①(b) 的 `drawing check = 0`，更没有派生 ①(c) 的“段首、早于所有任务提交”。所以它证明不了“手写排除清单作废”。
- **现象**：
  1. `revision_segment(22)` 有 19 个提交，其中契约提交是 `['506ee42', 'e615eac']` 两条；`classify_segment(22)` 仍返回 `(e615eac, [])`。也就是说，rev22 的“同一 rev 先提交一次图纸、再提交一次图纸”正是用户问的反例，规则没有拒它，测试反而把 `e615eac` 钉成正确答案。
  2. `revision_segment(23)` 是 `['e7c3fc4', 'b786728']`；契约提交 `e7c3fc4` 之后还有任务提交 `b786728`。裁定 ①(c) 要求契约提交“时间上先于该 rev 的所有任务提交”，这里正好相反，`classify_segment(23)` 却返回 `(e7c3fc4, [])`。代码注释（`:116-117`）明说“契约提交之后的任务提交不是越界”，与裁定的字面相反。
  3. `7ed3163`（rev23 主施工提交）不在 `rev22-commits.txt` 里；用 T01/T03/T04/T05/T06/T07 逐个判：
     ```
     T01 -> E_SCOPE_DRIFT src/codist/plan.py, src/codist/scope_drift.py, tests/test_plan_segments.py
     T03 -> E_SCOPE_DRIFT .gitignore, src/codist/plan.py, src/codist/scope_drift.py, tests/test_plan_segments.py
     T04 -> E_SCOPE_DRIFT .gitignore, src/codist/scope_drift.py
     T05 -> E_SCOPE_DRIFT .gitignore, src/codist/plan.py, tests/test_plan_segments.py
     T06/T07 -> E_SCOPE_DRIFT .gitignore, src/codist/plan.py, src/codist/scope_drift.py, tests/test_plan_segments.py
     ```
     它是把五个裁定事项混在一条提交里的多任务提交；任何单个 `--task` 都不认领它，而 C-17 只判 rev22 的五条，C-18 空转，所以没有收据判它。
  4. `is_contract_author` 没有跑 `drawing check`（条件 b 只检查块可解析、confirmation hash、registry hash），比裁定 ①(b) 弱。
- **建议修法**：把“同一 rev 恰好一条契约提交”做成硬失败；要求它在段首、任何 `src/`/`tests/` 任务提交之前；按“该提交把 revision 从 N 推到 N+1”切段，而不是按“当前图纸 revision”切段，否则注册后的施工提交会永远落在上一段；把 rev23 的 `7ed3163` 纳入自判或拆成按任务的提交；补一条“同 rev 两条契约提交必须拒”的负例测试。

### p1-4 新收据没有接进合同：T03 D-05/D-06 不存在，三个新测试不在任何 C/`done_when`

- **位置**：图纸 L42（`T03 D-05 / tests.test_contract_author`）、L45（`T03 D-06 / tests.test_revision_rewritten`）；T03 机器块只有 D-01..D-04（L2165-2189）；T05 X-05 仍 `run: C-07`（L1674），C-07 = `tests.test_scope_drift`（L1691），而收紧断言实际在 `tests/test_declaration_tightening.py`。
- **现象**：
  - T03 没有 D-05、D-06；`done_when.evidence`（L2405-2421）也不含任何新测试。
  - `tests.test_contract_author`、`tests.test_revision_rewritten`、`tests.test_declaration_tightening` 三个模块在图纸里没有对应的 C；`grep` 只在叙事表 L42/L45 出现前两个，第三个完全没有。
  - 回执 `r4/README.md` §2 说 T05 的收紧收据是 `tests.test_scope_drift_rev22`（错模块），§3 的 C 表也没有这三个模块。
  - 结果：这三条新收据只有 `discover` 会跑到；它们绿，但合同没有把它们当作“已完成”的证据。M1 的“实现、检查、收据”三缺一。
- **建议修法**：给 T03 补 D-05/D-06（机器块），给 T05 D-07 补 C（跑 `tests.test_declaration_tightening`），给 ①/④ 各补一条 C 并写进 `done_when.evidence`；或者把新测试并进已有 C 指向的模块。不要只在散文表里写一个不存在的 D 号。

### p1-5 C-17/C-18 仍不是两条可复跑收据；C-18 是空断言；`cf6bf27` 没被收据覆盖

- **位置**：`dispatch/DRW-0001/T03/rev22-commits.txt`（只有 5 行，无 T03）；`tests/test_scope_reverse.py:75-81`（只对 `task == "T03"` 的行检查）；T03 X-09（L2244）/C-18（L2399）；C-17/C-18 都指向 `tests.test_scope_reverse`。
- **现象**：
  - `entries()` 的结果是 T01/T04/T05/T06/T07 五行，没有 T03；`test_listed_commits_do_not_touch_other_owners_files` 的 T03 循环执行 0 次，恒过。
  - `cf6bf27` 仍不在清单；它现在的 `judge(cf6bf27, T03)` 返回 `[]`（`forced` 生效），但 C-17 没有跑它，C-18 也没有。
  - C-17 与 C-18 共用同一个模块，判据 1 的“每条 C 有且只有一条可复跑收据”在形式上满足（各有一条命令），但两条断言没有分开；回执 §6 自己承认“严格说不合格”。
- **建议修法**：把 `cf6bf27`（以及 `b097631`，如果仍算 T03）登记进清单；把 `test_listed_commits_do_not_touch_other_owners_files` 改成对**所有** T03 行跑 `git show --name-only`，并加 `assert any(task == "T03" ...)`；C-17/C-18 拆成两个模块或合并成一条带两个 `subTest` 的收据，回执里写清“哪一条断言由哪一条命令证明”。

### p1-6 加锁收据仍是 mock：C-07/C-13/C-15 都不证明真实持锁

- **位置**：`tests/test_ledger_busy.py:34-58`（全 mock）；`tests/test_plan_segments.py`（11 条，无 `.locked()`）；图纸 T04 X-05（L1458）/C-07（L1529）、T01 X-09（L969）/C-15（L1119）、T06 X-02（L1847）/C-13（L1899）。
- **现象**：实现是真的——我在临时根持锁跑：
  ```
  codist.plan --check       -> rc 4, 首行 E_LEDGER_BUSY
  codist.drawing check      -> rc 4, 首行 E_LEDGER_BUSY
  codist.prd register       -> rc 4, 首行 E_LEDGER_BUSY
  codist.milestones confirm -> rc 4, 首行 E_LEDGER_BUSY
  codist.ledger rotate      -> rc 2, 首行 E_LEDGER_BUSY
  ```
  但仓库里没有一条子进程级真实持锁测试；`test_ledger_busy` 的 plan 用例 patch `codist.plan.load_events`，证明的只是 `except` 分支；`test_plan_segments` 没有任何锁测试。X-05/X-09/X-02 因此仍是无收据的声明。
- **建议修法**：在 `tests/test_plan_segments.py` 或新模块里用 `Ledger(root).locked()` + `subprocess.run` 写真实持锁用例（plan 必须 4，prd register/drawing/milestones 必须 4，ledger rotate 必须 2，且断言首行码）；把 C-07/C-15/C-13 改指向这些用例，或新增 C。

### p1-7 `head_paths` 读 git，违反 D-01/D-02/`must_not`；`b786728` 是注册后的施工提交，回执没记

- **位置**：`src/codist/scope_drift.py:397-403`（`subprocess.run(["git","ls-tree",...])`）、`:501-515`（`check` 调 `head_paths(base)`）；图纸 D-01（L1607）“不读 git”、D-02（L1613）“纯函数；CLI 只做 argv 与退出码”、`must_not`（L1679）“不得读工作区的真实 git 状态”；提交 `b786728` 在 `e7c3fc4`（注册）之后。
- **现象**：
  - 先回答题面：**最终 HEAD 的 `scope_drift.check` 确实传了 `head_paths`**（`scope_drift.py:515`），所以不是“没传、永远不生效”；但 `judge` 的直接调用者（`test_scope_reverse`、`test_scope_drift`）不传，`head_paths` 在非 git 根返回 `None` 时也会跳过。更重要的是：即使传了，`_judge_file` 也没有 `created` 分支，`created` 仍不能放行任何东西（p1-2）。
  - 合同白纸黑字说 `scope_drift` 只吃传入的 diff 文本、不读 git；`b786728` 为了 `created` 的 HEAD 校验，把 `git ls-tree -r --name-only HEAD` 塞进 `check`。这是注册合同之后才加的，且没有更新 D-01/D-02/`must_not`。
  - `head_paths` 在非 git 根返回 `None`，`created` 校验静默跳过；在 git 根，它读的是当前 HEAD，不是被审 diff 的父提交。这样“HEAD 里不存在才有效”既依赖环境，又可能与 diff 的基线不一致。
  - `b786728` 增加 `tests/test_declaration_tightening.py`（6 条）与 14 行实现，回执却写 `Ran 440 tests`，最终实际 `446`；回执的 C 表没有这一提交，账本 seq 40 也没有它。
- **建议修法**：二选一——①保持纯函数，把 `head_paths` 作为 `judge/check` 的显式参数由调用方传入（并更新 D-01/D-02 说明“由调用方提供 HEAD 路径表，本模块不读 git”）；②允许读 git，但同步改 D-01/D-02/`must_not`，加一条 C/测试，并在回执里登记 `b786728`、重跑 C 表、把 440 改成实际数。不要让合同说“不读 git”而代码读 git。

### p1-8 `confirmation.at` 晚于写盘（采样时甚至是未来），L150 的“本稿实际写盘的时刻”不实

- **位置**：`drawings/DRW-0001.md:2490` = `2026-10-23T05:40:00.000Z`；散文 L150；账本 seq 40 `at=2026-10-23T05:25:14.061Z`；提交 `e7c3fc4` 时间为 `2026-10-23T13:32:41+08:00`（=05:32:41Z）；评审时 UTC 05:35:38。
- **现象**：`confirmation.at` 既晚于账本事件（05:25），也晚于注册提交（05:32）；在采样时（05:35:38）它甚至还是未来时间（05:40）。L150 说它“更新为本稿实际写盘的时刻”，这是假的。上一轮 P2-1 抓的是“沿用旧 at”；这一稿把它改成了“晚于写盘的时间”，问题没有解决，只是方向相反。
- **建议修法**：按真实写盘/重签时间填 `at`（不要晚于事件或提交）；如果确实要写一个计划时间，就在 L150 明说“这是计划时间，不是写盘时间”，并加一条机器检查（例如 `at <= 事件 at`）或记欠账。

## 4. p2（该改，不单独阻断）

### p2-1 `test_revision_rewritten` 没有隔离“重号”路径

- **位置**：`tests/test_revision_rewritten.py:42-55`；`drawing_schema.py:366-368`（registry）与 `drawing.py:101-127`（ledger）都发 `E_REVISION_REWRITTEN`。
- **现象/依据**（临时副本）：
  ```
  baseline（改标题）                    -> E_REVISION_REWRITTEN ×2, E_CONFIRMATION_STALE
  删掉 ledger 的 rev23 事件              -> E_REVISION_REWRITTEN ×1, E_CONFIRMATION_STALE
  删掉 registry 的 rev23 条目            -> E_REVISION_REWRITTEN ×1, E_CONFIRMATION_STALE
  两条都删掉                             -> 只有 E_CONFIRMATION_STALE
  ```
  最后一行说明：即使没有“重号”记录，改块也会因 stale confirmation 被拒；所以“事件 40→40、registry 不变”不能证明是 `E_REVISION_REWRITTEN` 挡住了写。测试也没有断言 `E_CONFIRMATION_STALE` 的存在/不存在。
- **建议**：加一条隔离用例——保留 ledger 的 rev23 事件、删掉 registry 的 rev23 条目（或反过来），断言 `E_REVISION_REWRITTEN` 仍出现；再加一条“两条都删掉时不应出现 `E_REVISION_REWRITTEN`”。把 `E_CONFIRMATION_STALE` 作为单独断言写清楚。

### p2-2 `X-10` 仍是旧事实：没有 rotate、行号不是 7、“两种处置”不存在

- **位置**：T01 X-10（L975）、散文 L139、D-18（L913）、`tests/test_gitignore_lock_rule.py:42-61`。
- **现象**：`test_rotate_leaves_no_untracked_lock` 的 docstring 自己说“不在真仓库上跑 rotate”，函数体也只造锁文件 + `check-ignore`，没有 `rotate`、没有 `git status --porcelain`。撤掉第 6 行后，覆盖者是第 **6** 行（`git check-ignore -v` 实测 `.gitignore:6:**/ledger/*.lock`），不是 X-10 写的第 7 行；“两种处置都有实测输出”也不成立，D-18 只做了“撤第 6 行”这一种。
- **建议**：把 X-10 改成 D-18 实际做的事（两条 check-ignore + 一条对照）；如果要保留 rotate/status 收据，就真的在临时副本里跑一次 `rotate --force` 并断言 `git status --porcelain`；把“第 7 行”改成“当前覆盖者行（撤除后是第 6 行）”。

### p2-3 C-14/C-13/C-07 仍指不到断言它们的测试

- **T01 X-08**：C-14 = `tests.test_ledger_codes`（6 条，只查码表）；31/31、未知空集、`E_CAPABILITY` 在 `tests.test_capability_table`（6 条），C-14 不跑它。
- **T06 X-02**：C-13 = `tests.test_cli_exit`；没有真实持锁断言（drawing/milestones 的 busy 只在 `test_ledger_busy` / mock 里）。
- **T04 X-05**：C-07 = `tests.test_plan_segments`；11 条里没有锁测试。
- **T05 X-05**：C-07 = `tests.test_scope_drift`；收紧断言实际在 `tests.test_declaration_tightening`，C-07 不跑它。
- **建议**：C 指向真正断言的文件，或把断言并进 C 指向的文件；不要用全量 discover 当“这条 X 已收”的证据。

### p2-4 “ledger 子命令不抢锁”仍是假的；D-16 的“四个”仍数不清

- **位置**：图纸 L137、T01 D-16（L901）、`src/codist/ledger.py:40-43`、`tests/test_ledger_busy.py:1-4`。
- **现象**：`Ledger.rotate()` 默认 `locked=False`，内部 `self.locked()`；`rotate` 在真实持锁下抛 `LedgerBusy`，CLI 只是把它 `except` 成 2。所以“三个子命令自己不抢锁”不成立；“四个有锁入口”又把 `ledger` 混进来，同时后面说“四者都退 4”，与实际 `ledger` 退 2 冲突。`plan` 现在真的持锁，D-16 的旧措辞没有一起更新。
- **建议**：把措辞改成“prd register / drawing check / milestones confirm / plan 是四个退 4 的入口；ledger 的 rotate/recover 也拿锁，但按通用出口退 2；prd check / milestones check 不拿账本锁”；更新 `ledger.py` 注释与 `test_ledger_busy` docstring。

### p2-5 新测试在干净 archive 里不可复跑

- **位置**：`tests/test_contract_author.py`（`git()` 直接 `raise AssertionError`）、`tests/test_gitignore_lock_rule.py`（`git check-ignore` 需要 `.git`）、`tests/test_declaration_tightening.py`（`git ls-tree HEAD` 在无 `.git` 时 `self.head` 为空，`test_created...` 会失败）；`tests/test_scope_reverse.py` 会 skip。
- **依据**（`git archive HEAD` 到临时目录）：
  ```
  tests.test_contract_author -> FAILED (failures=8)
  tests.test_gitignore_lock_rule -> FAILED (failures=2)
  tests.test_declaration_tightening -> FAILED (failures=1)   # docs/PROGRESS.md not found in frozenset()
  tests.test_scope_reverse -> OK (skipped=4)
  ```
  C-16/C-17 的“可复跑收据”只在带 `.git` 的克隆里成立；干净 checkout 里 C-16 直接红，C-17 是 skip 而不是 pass。
- **建议**：像 `test_scope_reverse` 一样，在没有 `.git` 时 `skipTest`（而不是失败），或把 C 的收据改成不依赖 git 的断言；至少不要让全量 discover 在干净 archive 里红。

### p2-6 `rev22-commits.txt` 的注释与内容不一致；`cf6bf27`/`b097631` 没有解释

- **位置**：`dispatch/DRW-0001/T03/rev22-commits.txt:1-8`。
- **现象**：注释只说排除 `e615eac`（注册提交），但清单同时没有 `cf6bf27`（既有文件修改）和 `b097631`（新文件），而 `cf6bf27` 正是上一轮被判越界的那条。`r4/README.md` §2 说 `cf6bf27` 由 T03 的 `forced` 认领，但清单没有它，C-17 不跑它。
- **建议**：把 `cf6bf27` 加进清单（`T03`），并在注释里逐条写清 `b097631`/`e615eac` 为什么不参与；`test_scope_reverse` 加一条“清单必须覆盖所有非注册 T03 提交”的自检。

### p2-7 `r4/README.md` 的 C 表、测试数与裁定编号都不齐

- **现象**：
  - “Ran 440 tests”与最终 HEAD 的 446 不一致（`b786728` 新增 6 条）。
  - C 表只有 8 行，T01 C-13、T02 的 C、T03 C-01..C-13 等都不在；判据 1 说“每条 C 有且只有一条”，但表没有覆盖每条 C。
  - §2 的编号写成“③ plan、④ 规则⑤、⑤ 重号”，与裁定/图纸的 ②③④ 对不上；`forced` 被称为“第五类声明”，而原有五类是 `writes/created/materialized/generated/modified`，`forced` 是第六类。
  - §2 说 T05 收紧收据是 `tests.test_scope_drift_rev22`，实际新断言在 `tests.test_declaration_tightening`。
- **建议**：以最终 HEAD 重跑并重写 C 表；按裁定原编号；把 `forced` 的类别和理由写清；把 440 改成实际数；C 表覆盖每个任务的每条 C，或明确说明“只列本轮改动的 C”。

### p2-8 上一轮合同-代码不一致的三件仍未落

- **T03 D-02**（L2176）：说“只把 e2e 的事件数断言改走 `Ledger.events()`”；`tests/test_ledger_e2e.py` 仍是直读 `current.jsonl`/`archive`，自 `d8214ef` 后没变；T03 也没有 `writes`/`forced` 认领它，真要改就 `E_SCOPE_DRIFT`。
- **T04 D-05**（L1426）：说“在表旁注释写明理由与属主”；`tests/test_plan_segments.py:24` 仍只有一句泛泛注释，没有 T04/属主/理由；`7ed3163` 只改了 snapshot 的 `.lock` 过滤。
- **T06 D-03**（L1833）：说“只把那行显式删 HEAD 改成先判存在再删”；`tests/test_cli_exit.py:99` 仍是 `.unlink(missing_ok=True)`。
- **建议**：三件各选“改合同”或“改代码”，不要两头都写；若本轮裁定不覆盖，就把它们标成下一轮债务，不要继续让合同声称已完成。

### p2-9 `_SCOPE_ROOT` 是模块级全局，`modified` 会读到别的根

- **位置**：`scope_drift.py:364-394`（`_inside_machine_block` 读 `root_of_drawing()`）、`:501-505`（`check` 写 `_SCOPE_ROOT[0]`，不恢复）。
- **现象/依据**：先跑 `check('empty.diff', 'drawings/DRW-0001.md', 'T01', root=<tmp>)`，`_SCOPE_ROOT` 变成 tmp；随后直接 `judge` 一个“围栏内 `+` 行”的 diff（实际仓库图纸），`_inside_machine_block` 去 tmp 找文件，返回 False，误报 `E_SCOPE_DRIFT`；把 `_SCOPE_ROOT` 重置为 `.` 后同一输入返回 `[]`。两个线程/两个 `check` 调用会互相覆盖；`root_of_drawing` 的 docstring 还提到一个不存在的 `scope_root` 参数。
- **建议**：把 root 作为 `judge`/`_judge_file` 的显式参数传下去，删掉模块级 `_SCOPE_ROOT`；加一条“两个不同 root 顺序调用结果互不影响”的测试。

### p2-10 反证 1 的“AC 命令被改坏”没有被隔离

- **位置**：`r4/README.md` §4 #1。
- **现象**：把 `{python} -m codist.ledger verify --full` 改成 `--bogus` 后，`prd check` rc 2 的阻塞来自块 hash 失配（`E_REVISION_REWRITTEN` + `E_CONFIRMATION_STALE`）；`E_AC_UNREACHABLE` 是 39 条 `warn`，改动的那条并没有被单独指认。`prd check` 不执行命令，所以这个反证证明的是“PRD 块被改会被签名/版本检查拦住”，不是“AC 命令不可达会被发现”。
- **建议**：在临时副本里重新签名/更新确认后再跑，或单独断言“改动的那条 AC 的 `verify.cmd` 出现在 findings 的 `path` 里”；否则就把这条反证的结论改小。

### p2-11 `tests/test_scope_reverse.py` 的 skip 指针仍指向不存在的文件

- **位置**：`tests/test_scope_reverse.py:55-56`：“C-17 的证据在 `T03/README.md` 里”；实际只有 `T03/r3/README.md`、`T03/r4/README.md`。
- **建议**：改成 `T03/r4/README.md`；`test_commit_list_is_populated` 不需要 git，可以只 skip `git show` 相关用例。

## 5. p3（可议/不急）

1. 图纸 L139/L140 连续两条 `.gitignore` 说明，前一条仍是“撤第 6 行”的旧口径（撤除后覆盖者在第 6 行），后一条才是现状；读起来像两个决定。建议删掉 L139 或改成“历史说明”。
2. `_SCOPE_ROOT` 的 docstring 提到 `scope_root` 参数，实际不存在；`_inside_machine_block` 里 `start` 变量未使用；`WRITE_TARGETS` 未使用；`_parse_file` 的 `renamed` 变量未使用。
3. `r4/README.md` §6 说“rev22 用 `writes` 认领的两个测试文件改走 `forced`”，当前 T03 的 `forced` 只有 `tests/test_scope_reverse.py` 一条；`writes` 只剩 T01 `.gitignore` 与 T07 `docs/DSH-BRIDGE.md`。这句话与图纸不符。
4. `T01` 仍没有 C-13（steps 从 C-12 跳到 C-14），散文 L25 仍说“T01 的 C-13 是能力表”；建议补 C-13（recover）或删掉 L25 的假声明。
5. `T03` 散文 L86 说“13 步”，机器块 16 步；`T03` 的 C-14/C-15 是空号。
6. `prd_consistency.LEDGER_CODES` 仍是第二份码表，缺 `E_LEDGER_BUSY`；`_ledger_recover.py` 仍不在 `architecture.modules`；`capability.denied` 留痕仍欠账。这三笔是旧债，rev23 未新增，但收口时要有去向。
7. `tests/test_ledger_busy.py` docstring 把退出码 4 归到 REQ-06（施工串联）；引 `DRAWING.draft §7.1` 或图纸自己的约定更准。`src/codist/ledger.py:41` 的“子命令自己不抢锁”也是错的。
8. `tests/test_contract_author.py` 的 `LEDGER_SEGMENT` 用字符串拼接绕开 `test_current_segment_references_have_explicit_repository_allowlist`；`tests/test_revision_rewritten.py:36` 同样把 `current.jsonl` 拆成 `cur`+`rent.jsonl`，但 `events()` 仍直接读它。全仓直读断言因此可以被简单的字符串拼接绕过；至少应把这两个文件加进 allowlist 或改成使用 `Ledger` 读取。
9. `test_gitignore_lock_rule.py` 的 `test_rotate_leaves_no_untracked_lock` 名字/docstring 说 rotate，函数体没有 rotate；改名或补 rotate。
10. `test_contract_author.py` 的 `test_rev22_segment_has_exactly_one_contract_author` 名字说 exactly one，实际没有断言数量；改成 `assertEqual(len(contracts), 1)` 会立刻暴露 p1-3。

## 6. 确认项（查过且成立）

- **注册一致性**：`drawing_hash=78e5f8fe…` 与 `confirmation.drawing_hash`、`REGISTRY.json` rev23、`DRW-0001.rev23.json` 的 hash 一致；`drawing check` full/list 都 `pass`。
- **账本 append-only**：`git show e615eac:ledger/current.jsonl` 的 seq 39 与 HEAD 的 seq 39 逐字相同；`git diff e615eac HEAD -- ledger/current.jsonl` 只有 1 行 insertion；`git diff f519827 HEAD -- ledger/current.jsonl` 只有 seq 40 追加；`ledger verify --full` 0；事件数 40。
- **D-18**：`.gitignore` 已删 `ledger/*.lock`；`git check-ignore -v --no-index` 对 `ledger/.lock` 与 `tests/fixtures/replay/ledger/.lock` 都命中 `.gitignore:6:**/ledger/*.lock`；`tests.test_gitignore_lock_rule` 3 条 OK；对照试验（只留 `ledger/*.lock`）确实失败。
- **C-16**：`tests/test_gitignore_lock_rule.py` 存在且可跑；`ModuleNotFoundError` 不再出现。
- **plan 加锁**：真实持锁下 `plan --check` rc 4 首行 `E_LEDGER_BUSY`；不持锁 rc 0；没有死锁（`load_events` 不重复拿锁）；缺 `ledger/` 时 rc 3 且不创建目录；`Ledger.locked()` 本身在目录缺失时仍会创建目录（旧行为，未改），`plan` 用 `is_dir()` 先挡住了。
- **真实持锁的其他入口**：`drawing check` / `prd register` / `milestones confirm` 都 rc 4 首行码；`ledger rotate` rc 2 首行码；但这些都是我在临时根实测，仓库里没有对应测试（p1-6）。
- **`E_REVISION_REWRITTEN` 行为**：改块后 rc 2，事件数 40→40，registry 字节不变；registry 与 ledger 两条检查都会发同一个码（p2-1）。
- **`forced` 机制**：`judge(cf6bf27.diff, T03)` 现在返回 `[]`（T03 `forced` 认领 `tests/test_scope_reverse.py`）；但 C-17 没跑它（p1-5）。
- **四组反证可复现**：
  1. AC 命令改 `--bogus` -> `prd check` rc 2，codes 含 `E_REVISION_REWRITTEN`、`E_CONFIRMATION_STALE`、`E_AC_UNREACHABLE`（但 AC 未被隔离，见 p2-10）。
  2. `scope.req_refs` 的 `REQ-55` 改 `REQ-99` -> `drawing check --stage list` rc 2，含 `E_TRACE_OUT_OF_SCOPE`、`E_TRACE_REQ_UNCOVERED`、`E_REVISION_REWRITTEN`。
  3. C-06 `expect_exit` 改 0 -> `drawing check` rc 2，含 `E_REVISION_REWRITTEN`、`E_CONFIRMATION_STALE`；缺口（不重跑 C）已在 `r4/README.md` §6 诚实记录，没有被藏。
  4. 改标题重跑 `drawing check` -> rc 2，`E_REVISION_REWRITTEN` ×2 + `E_CONFIRMATION_STALE`，事件 40→40。
- **全量/门禁**：446 tests OK；prd/sources/milestones/plan/ledger 都 0；工作树干净；`prd/**`、`reqdiscuss/**`、`docs/MILESTONES*`、`docs/plan.milestones.json` 在 `f519827..HEAD` 无改动。
- **`git diff HEAD~3 -- .gitignore` 为空**不是 D-18 没做，而是 `b786728` 把 HEAD~3 变成了 D-18 提交本身；`git diff f519827 HEAD -- .gitignore` 能看到删除。这一点建议在回执里说清，免得下一轮评审误判。

## 7. 最小可收路径（按顺序）

1. **先补合同**：给 T03 补 D-05/D-06，给 ①/④/③ 各补 C 并写进 `done_when.evidence`；C-17/C-18 拆开或合并成一条带两个断言的收据；把 `test_declaration_tightening` 接进 T05 C。
2. **再修规则⑤**：把 `forced` 限制到 `writes` 同样的禁区（或删掉），实现 `created` 的授权分支或删掉该类，`modified` 校验目标字段/行区间并覆盖纯删除；把 `_SCOPE_ROOT` 改成显式参数。
3. **再修 ①**：同 rev 恰好一条契约提交、契约提交在段首、按“revision 从 N 到 N+1”切段；把 rev23 的 `7ed3163` 纳入自判或拆成按任务的提交；`is_contract_author` 至少跑一次 `drawing check`（或写明等价子集）。
4. **再补真实持锁收据**：plan/drawing/prd/milestones/ledger 各一条子进程级 `locked()` 用例，替换 mock。
5. **再修 D-01/D-02/`must_not` 与 `head_paths` 的矛盾**：要么参数化 HEAD 路径表，要么改合同并加 C；把 `b786728` 登记进回执、重跑 440→实际数。
6. **最后修时间与旧债**：`confirmation.at` 用真实写盘时间；T03 D-02/T04 D-05/T06 D-03 三件改成事实；X-10 的 rotate/第 6 行/“两种处置”同步。

**结论再说一次：不能收。** 不是因为测试不绿（446 条全绿），而是因为绿的东西只有 D-18 真正接在合同上；`forced`/`created`/`modified` 的洞、①的双契约与 rev23 未自判、C-18 空转、真实持锁无收据，这五条任何一条都足以让“工具判自己”继续是假绿。
