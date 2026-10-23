# DRW-0001 rev22 独立评审（independent-c）

**结论：不能收。**

不是因为"D1–D6 没有落点"——六条都有落点，能力表与 DSH 凭据两条已经真的修好。不能收是因为这一稿把"修缺陷"押在 `scope_drift` 自判上，而 **T03 自己的施工提交仍被判越界、T01 的 `.gitignore` 收据指向一个不存在的测试模块、X-09 关于 `plan` 的持锁断言与真实行为相反**；再加上规则⑤新引入的 `created` 死码与 `writes` 的越权口子，"工具判自己的提交"目前仍是自伤，不是自检。

> 评审对象：`drawings/DRW-0001.md` rev22（`drawing_hash=c9c0b13f…`，账本 `ledger/current.jsonl` seq 39）。本稿是 `e615eac` 里的修订版，`506ee42` 是第一版。
> 方法：只读仓库 + 临时目录/临时副本实测；未改图纸、PRD、代码、账本。`scope_drift` 既用 `judge` 直接判，也用 CLI 判真实提交与合成 diff。
> 基线：`$env:PYTHONPATH='src'`；全量 `Ran 433 tests / OK`；`drawing check` full/list 均 `pass`；`prd/sources/milestones/plan` 均 0。

## 0. 机械基线

| 命令 | 实测 |
|---|---|
| `python -m unittest discover -s tests -t .` | `Ran 433 tests ... OK`，退出 0 |
| `python -m codist.drawing check drawings/DRW-0001.md` / `--stage list` | `pass` / `pass`，退出 0 |
| `python -m codist.prd check prd/PRD-0001.md` | 退出 0（`E_AC_UNREACHABLE` 仍全是 warn） |
| `python -m codist.sources check` / `milestones check` / `plan --check` | 0 / 0 / 0 |
| `python -m codist.scope_drift check`（无参，题面原样） | 退出 3（EP-05 必须给 `--diff/--drawing/--task`，工具没有裸自检入口） |
| `python -m unittest tests.test_scope_reverse` | `Ran 4 tests ... OK`，退出 0 |
| 干净 clone（无 `ledger/HEAD.json`）里 `tests.test_cli_exit` | `Ran 6 tests ... OK`，退出 0 |

`drawing_hash` 重算与 `confirmation.drawing_hash` 相等；账本 seq 39 是 `drawing.validated rev22`。**机器块校验与注册没有问题，问题仍在合同与收据。**

## 1. 上一轮 p1 核对表

| 上一轮 | 状态 | 依据 |
|---|---|---|
| P1-1 能力越界（五个既有文件） | **修了但有问题** | 四个文件现在有声明且合成 diff 放行：T01 `.gitignore`（`writes`）rc 0、T06 `tests/test_cli_exit.py`（`writes`）rc 0、T04 `tests/test_plan_segments.py`（`writes`）rc 0、T07 `docs/DSH-BRIDGE.md`（`writes`）rc 0。但 **T03 的 `tests/test_ledger_e2e.py` 没有任何声明**：`--task T03` 判 rc 2 / `E_SCOPE_DRIFT`。T03 的 D-02 仍要求"把 e2e 的事件数断言改走 `Ledger.events()`"，这条既没施工，也无法在现有声明下施工（见新 p1-C1）。 |
| P1-2 收据可执行 | **修了但有问题** | C-17 已从占位符换成 `python -m unittest tests.test_scope_reverse`，真实跑 4 条通过；五个 SHA 用 `git show --format=` 取 diff，格式可执行。但 `rev22-commits.txt` 只登记 T01/T04/T05/T06/T07 五个提交；它用"注册提交改图纸命中 forbidden"解释了 `e615eac` 的排除，却没解释为什么 T03 的 `b097631`、`cf6bf27` 也不在表里——而 `cf6bf27` 用 `--task T03` 判是 **rc 2 / `E_SCOPE_DRIFT tests/test_scope_reverse.py`**（见 p1-C1）。 |
| P1-3 / D-17 | **修了但有问题** | `entrypoints[EP-03].created_by` 已改成 `T01`（L347）；`31d1d34` 仍被判 `E_SCOPE_DRIFT`，图纸 D-17 和 `tests/test_scope_reverse.py` 都把它明写成历史事实、不洗掉——这部分成立。但 T01 仍没有 recover 的 C-13（steps 从 C-12 直接跳到 C-14），而正文 L25 却说"T01 的 C-13 是 `allowed_roles` 覆盖 31/31"；L25 与机器块自相矛盾。 |
| P1-4 / D-18 | **修了但有问题** | 方向已改对：D-18 说撤第 6 行（第 7 行是覆盖者），`git check-ignore -v --no-index` 实测第 7 行同时命中 `ledger/.lock` 与 `tests/fixtures/replay/ledger/.lock`。但 `git diff 506ee42..HEAD -- .gitignore` 为空——两行都还在；T01 的 C-16 `python -m unittest tests.test_scope_ignore_rules` **指向一个不存在的测试模块**（`ModuleNotFoundError: No module named 'tests.test_scope_ignore_rules'`，退出 1）。X-10 的"撤第 6 行/保留两行都有实测输出"没有任何可执行落点。 |
| P1-5 / D-16 | **修了但有问题** | `E_LEDGER_BUSY` 已进码表（5 个码），`LedgerBusy().code == E_LEDGER_BUSY`。真实持锁实测：`prd register` rc 4、`drawing check` rc 4、`milestones confirm` rc 4、`ledger rotate` rc 2，首行都是 `E_LEDGER_BUSY`；但 **`plan --check` 在持锁下 rc 0**，它根本不拿锁，X-09 的"plan 持锁下退 4"是假的。`ledger` 的"三个子命令不抢锁"也假：`rotate` 真拿锁、真抛 `LedgerBusy`，只是被 `except → 2` 接住。`tests.test_ledger_busy` 只证明 mock 映射，不证明可达性。 |
| P1-6 / D-15 | **已修（行为）** | `EVENT_TYPES` 31、`_CAPABILITIES` 31；未登记类型返回 `frozenset()`；`append("not.a.type", supervisor)` 抛 `CapabilityError`，`code=E_CAPABILITY`；rev21 的 10 条映射逐条未变（6 validator + 3 worker + 1 reviewer）；REQ-03 的 `capability.denied` 留痕已在正文 L126/L139 明确排除、记欠账。小问题：C-14 跑的是 `tests.test_ledger_codes`（只查 5 个码），新能力表断言在 `tests/test_capability_table.py`，不在 C-14 里（见 p2-2）。 |
| P1-7 / T06 `missing_ok` | **修了但有问题** | `tests/test_cli_exit.py:99` 仍是 `(root / "ledger/HEAD.json").unlink(missing_ok=True)`，T06 的提交（`53d2188`）没有改它；干净 clone（无 `HEAD.json`）里 `tests.test_cli_exit` 实测 6 条 OK。**行为层面原来那条"干净克隆会红"已不成立**，但 D-03 明写"改成先判存在再删"，代码没有这条改动，C-13 也没法证明它。 |
| P1-8 / T03 白名单 | **修了但有问题** | 白名单没撤：`tests/test_plan_segments.py:29` 仍有 `"tests/test_ledger_e2e.py"`；T04 D-05（L1408-1412）在图纸里正式裁定"保留，并在表旁注释写明理由与属主"。但 T04 的提交 `64da722` 只改了 `plan.py`，表旁没有新增属主/理由注释；T03 的 D-02 也没有改 e2e。裁定在图纸里，落点不在代码里。 |
| P1-9 / D6 编号 | **已修** | 缺陷表 L23 与机器块一致：D6 → T07 **D-05**；T07 的 D-03 仍是 `tests/test_dsh_bridge.py`；正文 L25 的"D-03 在 T06 与 T07 里各有含义"成立。 |
| P1-10 / T05 D-06 | **已修** | 字段名是 `detail`（L1625 明写"是 detail 不是 message"）；"没有变更行时不要摘要"已实现并有测试（`test_no_change_lines_use_fixed_wording`）；摘要按字符截到 60。C-07 指向旧 `tests.test_scope_drift`，新断言在 `tests/test_scope_drift_rev22.py`，收据错指见 p2-2。 |

## 2. p1（新的阻断）

### p1-C1 T03 自己的提交在 T03 的声明下越界；C-18 是空断言，清单把这条提交藏掉了

- **位置**：T03 `declarations`（L2431-2446，没有任何 `writes`/`created`）；`dispatch/DRW-0001/T03/rev22-commits.txt`；`tests/test_scope_reverse.py:75-81`；T03 X-09（L2213-2218）、C-18（L2367-2374）。
- **现象**：
  1. `cf6bf27`（T03 的第二个提交，"skip the reverse-scope receipt…"）只改了 `tests/test_scope_reverse.py`。它是既有文件（由 `b097631` 新建），不属于 `tests/test_<模块>` 的属主，也不在 T03 的任何声明里；T03 `authority_of=[]`。
  2. 用 CLI 实测：
     ```
     git show --format= --no-ext-diff --no-renames cf6bf27 -- > cf6bf27.diff
     python -m codist.scope_drift check --diff cf6bf27.diff --drawing drawings/DRW-0001.md --task T03
     -> E_SCOPE_DRIFT tests/test_scope_reverse.py  exit=2
     ```
     同一套命令判 `b097631` 是 rc 0（它只新增文件，规则①放行）。
  3. `rev22-commits.txt` 只列了 T01/T04/T05/T06/T07。清单头注释只解释了 `e615eac`（注册提交改图纸、命中 forbidden）为什么不进反向判；**没有解释 T03 的 `b097631`/`cf6bf27`**。`cf6bf27` 正是会红的那条。
  4. `tests/test_scope_reverse.py` 的 `test_listed_commits_do_not_touch_other_owners_files` 只对 `task == "T03"` 的条目生效；当前清单里 `T03` 条目数为 **0**，循环体一次都不执行，所以 C-18 "T03 的提交 diff 不含两个文件"是**空断言**。
- **依据**（可复跑）：
  ```
  entries() -> [('87f6734','T01'),('64da722','T04'),('1380af4','T05'),('53d2188','T06'),('9621f38','T07')]
  tasks in list -> ['T01','T04','T05','T06','T07']   # 没有 T03
  cf6bf27 + T03 -> E_SCOPE_DRIFT tests/test_scope_reverse.py, exit 2
  ```
- **建议修法**：
  - 给 T03 加 `writes: ["tests/test_scope_reverse.py", "dispatch/DRW-0001/T03/rev22-commits.txt"]`（若 T03 仍要改 e2e，还要加 `tests/test_ledger_e2e.py`；或让规则⑤的 `created` 真正生效，并给 `tests/test_scope_reverse.py` 一条 `created`）；把 `b097631`、`cf6bf27` 都登记进清单。若确实要排除，必须在清单里逐条写理由，并删掉 C-18 里"T03 的提交"这句不成立的断言。
  - C-18 至少加一条 `assert any(task == "T03" for _, task in entries())`，否则它证明不了任何东西。
- **定性**：图纸端（T03 声明/收据）+ 施工端（`cf6bf27` 已实际越界）。

### p1-C2 T01 的 C-16 指向不存在的测试模块；D-18 没有可执行收据

- **位置**：T01 step n=16（L1108-1115）；X-10（L956-961）；D-18（L894-898）；`.gitignore` 仍是两行。
- **现象**：
  - `python -m unittest tests.test_scope_ignore_rules` → `ModuleNotFoundError: No module named 'tests.test_scope_ignore_rules'`，退出 1；`tests/` 下没有这个文件，T01 的提交 `87f6734` 也没有新增它。
  - `git diff 506ee42..HEAD -- .gitignore` 为空；第 6、7 行都还在。
  - §边界 L127 写"`.gitignore` 只留一行管锁文件……撤第 6 行消冗余"，读起来像"已撤第 6 行"，与文件事实相反；D-18 的"否则保留两行，依据写进 §边界"也没有记录实测输出（`git check-ignore` / `git status --porcelain`）。
- **依据**：
  ```
  python -m unittest tests.test_scope_ignore_rules -> exit 1 (ModuleNotFoundError)
  git check-ignore -v --no-index tests/fixtures/replay/ledger/.lock -> .gitignore:7:**/ledger/*.lock
  git check-ignore -v --no-index ledger/.lock -> .gitignore:7:**/ledger/*.lock
  git diff 506ee42..HEAD -- .gitignore -> 空
  ```
- **建议修法**：
  - 新增 `tests/test_scope_ignore_rules.py`（断言 `check-ignore` 命中第 7 行、`rotate` 后 `git status --porcelain` 只含预期改动），或者把 C-16 改成一条真实可跑的命令；两者必须有一个。
  - 明确走"撤第 6 行"还是"保留两行"：撤就改文件；保留就把 `git check-ignore` 与 `git status --porcelain` 的实测输出写进 §环境前提（known gap），并删掉 §边界/ D-18 里"只留一行"的歧义措辞。
- **定性**：图纸端（收据指向不存在对象）+ 施工端（D-18 未落）。

### p1-C3 X-09 的"plan 持锁下退 4"是假的；`plan` 根本不拿账本锁

- **位置**：X-09（L951-955）；D-16（L882-886）；正文 L125；`src/codist/plan.py:51-60`；`src/codist/plan_model.py:47-48`。
- **现象**：
  - X-09 断言"prd/drawing/milestones/plan 持锁下退 4 且首行 `E_LEDGER_BUSY`"。在临时副本里真实持锁（`Ledger(root).locked()`）跑：
    ```
    prd check        -> rc 0   (只读；prd register 才拿锁)
    prd register     -> rc 4   E_LEDGER_BUSY
    drawing check    -> rc 4   E_LEDGER_BUSY
    milestones confirm -> rc 4 E_LEDGER_BUSY
    plan --check     -> rc 0   docs\PROGRESS.md ...   # 根本不拿锁
    ledger rotate    -> rc 2   E_LEDGER_BUSY
    ```
  - `plan.py` 里没有任何 `.locked()`；`load_events` 走 `ledger_store.events()`，而 `events()` 直接 `_scan()`，不拿锁。`except LedgerBusy → 4` 是不可达分支。
  - `tests/test_ledger_busy.py:54-58` 用 `mock.patch("codist.plan.load_events", side_effect=LedgerBusy(...))` 造出异常——它证明的是"except 分支会打印码并退 4"，不是"持锁时 plan 会退 4"。
  - D-16 的措辞本身也数不清：它列了 ledger/plan/prd/drawing/milestones 五个名字，后面说"改完后四者都退 4"；下一句又说 ledger 退 2。正文 L125 的"`-m codist.ledger` 的三个子命令自己不抢锁"也不成立：`rotate` 真拿锁，真实持锁下抛 `LedgerBusy`，只是被 `except ledger_store.LedgerBusy → 2` 接住。
- **建议修法**：
  - 把 plan 从"有锁入口"/X-09 移出（它是只读派生，不拿账本锁）；如果坚持要它退 4，得先说明它在什么条件下能拿到 `LedgerBusy`，否则删掉这个 `except` 分支或在注释里标"不可达"。
  - X-09 改成真实持锁的子进程收据：`prd register`、`drawing check`、`milestones confirm` 各一条 rc 4 + 首行码；`plan --check` 在持锁下 rc 0 作为负例；`ledger rotate` rc 2 + 首行码。不要只 mock。
  - 修正 `ledger` 的理由：不是"子命令不抢锁"，而是"ledger 的三个子命令按通用出口退 2，即使 `rotate` 拿到锁也统一归 2"；如果 4 代表可重试，就该明确 rotate 为什么例外，或把 rotate 也改成 4。
- **定性**：图纸端（事实错误）+ 施工端（测试只证 mock，未证可达性）。

### p1-C4 规则⑤的 `created` 是死码；`writes` 可以认领别的任务的模块

- **位置**：`src/codist/scope_drift.py:266-319`（`_write_declarations`）与 `:330-371`（`_judge_file`）；图纸 L103；dry-run L73（"D3 … T01（机器块由 T03 的 `created` 声明）"）。
- **现象**：
  1. **`created` 不生效**。`_write_declarations` 把 `("created", path)` 收进 `declared`，但 `_judge_file` 只查 `("writes", path)`、`("generated", path)`、`("modified", path)`，从不查 `("created", path)`。实测：把 T06 的 `writes` 换成 `created: [{"path": "tests/test_cli_exit.py", "reason": "x"}]`，再判同一文件的修改 diff → `E_SCOPE_DRIFT`。也就是说，规则⑤宣告的五类里有一类完全没有实现，也没有任何测试；dry-run 却把 D3 的落点写成"T03 的 `created` 声明"——这个声明在图纸里不存在，即使加上也不会放行，而且 `drawings/**` 是 forbidden，`created` 也认领不了。
  2. **`writes` 没有"模块认领不到"的限制**。给 T06 加 `writes: ["src/codist/ledger_core.py"]`，再判改 `ledger_core.py` 的 diff → **PASS**。`writes` 对任何非 forbidden 的仓库路径都放行，包括别的任务的模块、别的任务的测试。当前五条声明都只写目标文件，没有实际越权；但机制上这把锁是开的，规则⑤自称的边界（"用于模块认领不到的既有文件"）在代码里没有被执行。
  3. **`modified` 只判 `+` 行**。给 T07 加 `modified: [{"path": "docs/DSH-BRIDGE.md", "reason": "x"}]`，判一个只删一行的 diff → **PASS**；判带 `+` 行的 diff → `E_SCOPE_DRIFT`。所以它挡住"加内容"，挡不住"删内容"；"只许改机器块里的目标字段"在代码里没有任何位置校验。
  4. **五类声明没有专门测试**。`tests/test_scope_drift.py` 30 条与 `tests/test_scope_drift_rev22.py` 8 条里，只有 `import_only`/`authority_of` 的用例；`writes`/`created`/`generated`/`materialized`/`modified` 一条都没有。上面三个洞能留到今天，正是因为本轮新增的能力没有对应的检查（M1 的"实现、检查、收据"三缺一）。
- **依据**（同一 `judge` 函数，临时图纸副本，不碰仓库）：
  ```
  T06 created-only claim        -> E_SCOPE_DRIFT tests/test_cli_exit.py
  T06 writes claims ledger_core -> PASS
  T07 modified line removal     -> PASS
  T07 modified with + line      -> E_SCOPE_DRIFT
  T06 created empty reason      -> 无 E_SCOPE_DECL_INVALID（reason 只检查 isinstance(str)，空串也过）
  ```
- **建议修法**：
  - 在 `_judge_file` 里实现 `created`（并且要求该文件在 diff 里确实是新增/由本任务创建，不能只靠一条声明）；`created`/`modified` 的 `reason` 必须非空（现在空串/裸字符串都能过）。
  - 给 `writes` 加边界：要么拒绝任何属于 `architecture.modules` 的路径（除非同时是 `authority_of`），要么要求在声明里写明"为什么不落进模块"并由校验器检查；至少拒绝别的任务 `authority_of` 的模块。
  - `modified` 要判"改的行是否落在目标机器块字段的范围内"；做不到就缩小它的语义（例如只允许机器块行，或只允许特定文件），不要只判 `+`。
- **定性**：图纸端（规则⑤的定义）+ 实现端（`created` 未接上、`writes` 无边、`modified` 只判一半）。

## 3. p2（该改）

### p2-1 `confirmation.at` 仍是 rev21 的时间，正文却说"更新为本稿实际写盘的时刻"；干跑记录也在确认之后

- **位置**：`confirmation.at` L2457 = `2026-10-22T16:34:14.000Z`；账本 seq 39 的 `at` = `2026-10-23T04:45:06Z`；正文 L137；`dispatch/DRW-0001/dry-run.md` 的"写于确认之前"（L78-83）与 T03 D-04（L2160-2161）。
- **现象**：`drawing_hash` 变了（`c9c0b13f…`），`at` 没变，比自己的注册早约 12 小时；L137 明说"`confirmation.at` 更新为本稿实际写盘的时刻"，这是假话。`dry-run.md` 在 `e615eac`（注册提交）里才加入，文件 mtime 晚于 seq 39，却写"写于确认之前"。
- **建议**：按真实重签时间更新 `at`（`drawing_hash` 排除 `confirmation`，改 `at` 不影响哈希），并把干跑记录的时间/提交顺序改成事实；如果确实要沿用旧 `at`，必须在 L137 说明"这是初版确认时间，不是 rev22 重签时间"，不能继续用"每改一稿都重新盖章"的口径。
- **定性**：图纸端/流程（登记事实不实，重复 rev13 的教训）。

### p2-2 收据普遍指向旧测试模块，新断言只在全量 discover 里被跑到

- **位置/现象**：
  - T01 X-08 → C-14 = `tests.test_ledger_codes`（只查码表 5 个）；能力表断言在 `tests/test_capability_table.py`（6 条），C-14 不跑它。
  - T05 X-04 → C-07 = `tests.test_scope_drift`（30 条）；rev22 的 8 条在 `tests/test_scope_drift_rev22.py`，C-07 不跑它。
  - T06 X-02/C-13 → `tests.test_cli_exit`；drawing/milestones 的 busy 断言在 `tests/test_drawing_contract.py`（+ `test_ledger_busy`），C-13 不跑它。
  - T07 X-02/X-03/X-04 → C-05 = `tests.test_dsh_bridge`（28 条）；rev22 的 9 条在 `tests/test_dsh_bridge_rev22.py`，C-05 不跑它。
  - T04 X-05 → C-07 = `tests.test_plan_segments`；plan 的 busy 断言在 `tests/test_ledger_busy.py`（mock），C-07 不跑它。
- **依据**：`python -m unittest tests.test_ledger_codes` 6 条、`tests.test_scope_drift` 30 条、`tests.test_dsh_bridge` 28 条、`tests.test_cli_exit` 6 条均 OK，但都不含 rev22 新文件里的用例；新文件只在 `discover` 的 433 里被跑到。
- **建议**：把每个 X 的 `run` 指到真正断言它的新文件（或把新断言并进旧文件）；保留全量 discover 作为兜底，但不能拿它当"这条 X 已收"的证据。
- **定性**：图纸端（收据形状）。

### p2-3 规则⑤另外三条边界：`generated` + `materialized`、伪造 `new file mode`、空 reason

- **位置**：`scope_drift.py:135-137`（`new file mode`）、`:294-297`（reason）、`:355-362`（generated/materialized）、`:363-368`（modified）。
- **现象**：
  - `generated` + `materialized`：给 T05 加 `generated: [tests/fixtures/x.txt]` + `materialized: [tests/fixtures/x.txt]`，判一个有内容变更的 diff → `E_SCOPE_DRIFT`；判一个只有 `old mode/new mode` 的零变更 diff → PASS。也就是说，**字节有变的"命令重新生成"永远过不了**，而"零变更"本来也不需要 materialized。规则 L103 写的 `materialized`（"字节有变的既有文件必须同时出现在这里"）在代码里没有对应的放行路径。
  - 伪造 `new file mode`：给一个既有模块的 diff 加一行 `new file mode 100644`，同时保留 `--- a/...` 与 `+` 行 → `is_new=True`，判 PASS（T06 判 `src/codist/ledger_core.py` 实测）。这不是真实 `git show` 的形状，但工具是对"传进来的 diff 文本"判的，手写 diff 可以绕过；至少应要求 `new file mode` 与 `--- /dev/null` 一致，或对"既有路径 + new file mode"报错。
  - `reason`：`created`/`modified` 的 reason 只检查 `isinstance(str)`；空串、裸字符串都过。规则说"必须写 reason"，代码没有非空检查。
- **建议**：给 `generated`/`materialized` 定义可执行的组合（例如 `generated` 且 `materialized` 时允许变更，但仍要求命令/摘要证据）；对 `new file mode` 做一致性校验；`reason` 必须 `strip()` 后非空。
- **定性**：图纸端/实现端（规则⑤的边界）。

### p2-4 `tests.test_ledger_busy` 全部是 mock，没有一条真实持锁的 CLI 收据

- **位置**：`tests/test_ledger_busy.py:34-66`；X-09/C-15。
- **现象**：四条入口都是 `mock.patch(..., side_effect=LedgerBusy(...))`；`ledger` 那条 mock 的是 `ledger_store.verify`。它证明码与文案映射，不证明"真实锁 → 这些入口 → 4/2"。真实持锁下 `plan --check` 是 0（见 p1-C3），`prd check` 也是 0（只有 `register` 才是 4）。`drawing check` 与 `milestones confirm` 的真实持锁行为是 4，但没有子进程级收据。
- **建议**：加一条用 `Ledger(root).locked()` 持锁、`subprocess.run` 跑 `prd register` / `drawing check` / `milestones confirm` / `ledger rotate` / `plan --check` 的测试，断言 rc 与首行码；plan 断言 rc 0 作为负例。这样 X-09 才有"持锁下"的证据。
- **定性**：施工端（测试证据不足）。

### p2-5 21 条新能力映射没有权威，X-08 只验"非空"

- **位置**：T01 D-15（L876-880）；X-08（L945-948）；`tests/test_capability_table.py:33-53`。
- **现象**：D-15 说"其余 21 条按 REQ-03 登记发起者"，但 REQ-03 明写"正文不枚举角色与事件的对应关系"，图纸没有给出 31 行的映射；实现选了 6 validator / 3 worker / 3 reviewer / 19 supervisor 的组合，测试对 21 条只断言"非空且属于 ROLES"。`finding.resolved`、`finding.adjudicated` 为什么是 reviewer，`task.*` 为什么全是 supervisor，没有可判的权威。把任意 21 条改成 supervisor 也能过。
- **建议**：在 D-15 给出 31 行映射（或指向一份被确认的权威），X-08 至少按"validator / worker / reviewer / supervisor 四组"分别断言，而不只是非空。
- **定性**：需求端 + 图纸端（缺映射权威）。

### p2-6 D-16 的"四个"自身数不清；T01 `error_taxonomy` 没有 `retryable`

- **位置**：D-16（L882-886）；T01 `error_taxonomy`（L1200-1205）。
- **现象**：D-16 列了 ledger/plan/prd/drawing/milestones 五个名字，说"改完后四者都退 4"，下一句又说 ledger 退 2；"四个"到底指哪四个读不出来。T01 的分类只有 `input/conflict/not_found/system`，没有 `retryable`；而 L125 说"4 表示可重试"。
- **建议**：把"四个"点名（`prd register`、`drawing check`、`milestones confirm`，以及是否含 `plan` 要说清）；在 T01 的 error_taxonomy 里加 `retryable`（或明确退出 4 不属于 T01 的分类）。
- **定性**：图纸端（R5/R6 的类型与错误分类）。

### p2-7 T04 的"表旁注释"没有落，T03 的 e2e 改动也没有落

- **位置**：T04 D-05（L1408-1412）；`tests/test_plan_segments.py:24-38`；T03 D-02（L2145-2150）。
- **现象**：白名单条目在，但表旁只有一条通用注释（"仅 IO、恢复面及逐一登记的既有测试可直接操作段"），没有"`tests/test_ledger_e2e.py` 归 T04 裁定保留、理由是 seed/HEAD/字节断言"的属主说明；T04 的提交 `64da722` 只改了 `plan.py`。T03 D-02 说"只把 e2e 的事件数断言改走 `Ledger.events()`"，但 `tests/test_ledger_e2e.py` 自 `d8214ef` 后没变，且 T03 没有声明能改它。
- **建议**：在 `DIRECT_ACCESS_ALLOWLIST` 旁加一条具体注释（属主 T04、理由、日期），或把裁定写进 T04 D-05 的收据；T03 的 D-02 要么改成"不碰，由 T04 保留"，要么给 T03 加 `writes` 并真的改。
- **定性**：图纸端/施工端（裁定与落点不一致）。

### p2-8 `_server_message` 的打码会把 UUID 和长标识一起吃掉

- **位置**：`src/codist/dsh_bridge.py:184-198`，尤其是 `re.sub(r"[A-Za-z0-9_-]{32,}", "<redacted>", cleaned)`。
- **现象**：实测
  ```
  "workspace 3f2b8c1e-9a4d-4e2f-8c1a-1234567890ab not found"
    -> "workspace <redacted> not found"
  "E_WORKSPACE_NOT_FOUND_WHEN_RESOLVING_THE_TARGET_SESSION"
    -> "<redacted>"
  ```
  服务端 message 里的 workspaceId / sessionId / 长错误码会被抹掉，排障时反而看不到"哪个 workspace 不存在"。测试只断言 secret 不出现、长度 ≤200，没有断言"非凭据的 UUID 保留"。
- **建议**：只对"确实是 base64url 凭据"的形状打码（例如至少 40 字符且含 `-`/`_` 的长串，或先针对 `dsh-auth-`/`v1.` 前缀），并加一条"UUID 原样保留"的测试；或者把打码范围缩到 `payload.secret` 的出现位置。
- **定性**：施工端（可观测性/排障）。

### p2-9 T01 仍没有 recover 的收据；正文 L25 的编号说法与机器块不一致

- **位置**：T01 steps L1091-1115（C-12 后直接 C-14，无 C-13）；`done_when.evidence` L1119-1135；正文 L25。
- **现象**：brief §2 要求 `C-13: recover --root tests/fixtures/replay -> 0`（外加裸 `ledger -> 3`），rev22 没有这条；L25 却说"T01 的 C-13 是 `allowed_roles` 覆盖 31/31"——机器块里 C-13 不存在，能力表是 C-14。EP-03 的 e2e 由 T03 的 C-03 覆盖，但 T01 自己作为 `created_by` 没有正向收据。
- **建议**：补 T01 的 C-13（`recover --root tests/fixtures/replay` 退 0），并把 L25 改成实际编号；或者明确"EP-03 的 e2e 归 T03 的 C-03，T01 不再设 C-13"，删掉 L25 的假声明。
- **定性**：图纸端（收据/编号）。

### p2-10 dry-run 的 D3 落点写了一条不存在的 `created` 声明

- **位置**：`dispatch/DRW-0001/dry-run.md:73`：`D3 EP-03 的解析属主 | 图纸机器块 | T01（机器块由 T03 的 created 声明）| created | T03 C-17`。
- **现象**：图纸 T03 的 `declarations` 没有 `created`；规则⑤的 `created` 也不生效；`drawings/**` 是 forbidden，`created` 命中的话还会 `E_SCOPE_DECL_INVALID`。机器块的 `created_by` 实际是在注册提交 `e615eac` 里改的，而这条提交被 C-17 的清单排除。
- **建议**：把 D3 的落点改成"`e615eac` 由注册/校验流程改，C-17 不覆盖；由 `drawing check` 验机器块"，或者真的把这条改动交给一个有 `writes`/`created` 声明的任务（但 drawings 是 forbidden，不建议）。
- **定性**：流程/图纸端（派工书的落点表不实）。

### p2-11 `tests/test_scope_reverse.py` 引用的 `T03/README.md` 不存在

- **位置**：`tests/test_scope_reverse.py:55-56` 注释"C-17 的证据在 `T03/README.md` 里"；`dispatch/DRW-0001/T03/` 下只有 `rev22-commits.txt`。
- **现象**：干净 `git archive` 里 C-17 会 skip，注释指向的证据文件不存在；将来按这条注释找证据会落空。
- **建议**：要么补 `T03/README.md`（记录 5 条提交的 scope 输出），要么把注释改成"证据在 C-17 的 unittest 输出"。
- **定性**：流程/文档。

### p2-12 `prd_consistency.LEDGER_CODES` 仍是第二份码表，未含 `E_LEDGER_BUSY`

- **位置**：`src/codist/prd_consistency.py:22-24`；T01 `import_only`（L1206-1211）；图纸 L138 已记欠账。
- **现象**：码表 5 个，第二份仍 4 个（`E_LEDGER_BUSY` 缺）；如果 PRD 正文引用 `E_LEDGER_BUSY`，`prd check` 会报 `E_REQ_REF_UNKNOWN`。当前 PRD 未引用，所以绿；但 R4 的单一事实源仍被违反。
- **建议**：让 `prd_consistency` 从 `ledger_codes.LEDGER_CODES` 派生（需要给它一个属主），或把 `E_LEDGER_BUSY` 同步进去并给它一条可声明的路径；不要只记欠账。
- **定性**：代码/图纸（R4）。

## 4. p3（可议/不急）

1. `_SUPERVISOR_ONLY`（`ledger_core.py:85`）在 D-15 后已无引用；X-08 的"未登记为空"不再需要它。删掉或加注释，免得下一个人以为默认值还在。
2. `python -m codist.scope_drift check` 无参仍是退出 3；题面/评审流程如果要"跑一遍"，得写成 `--diff ... --drawing ... --task ...`，或给工具加显式 `--self`。不是 rev22 的缺陷，但收口脚本容易踩。
3. `_ledger_recover.py` 仍不在 `architecture.modules`（L140 已记欠账）；未来改它没有属主。
4. `capability.denied` 的留痕（REQ-03 第二句）仍未实现（L139 已记欠账）；D-15 的措辞已明确"不随本条宣称 REQ-03 完成"，这点做得对，但收口时要给它一个去向。
5. `tests/test_ledger_busy.py` 的 docstring 还把退出码 4 归到 REQ-06（"REQ-06 的可重试归类"）；PRD rev8 的 REQ-06 是施工串联，与退出码无关。改引 `DRAWING.draft §7.1` 或图纸自己的约定。
6. T03 的 C-14/C-15、T05 的 C-06、T01 的 C-13 是空号；任务内编号本身可以，但人读时容易把"T03 的 C-14"当成 T01 的能力表收据（L25 已经这么错了）。建议要么补齐，要么在正文列一张"任务 → C 编号"表。
7. `scope_drift.parse_diff` 对 binary diff、只有 `diff --git` + `index` 的 header-only 段仍会接受或抛 ValueError；`renamed` 变量被解析但没用。不是本稿的 D1–D6，但 D-05 放宽解析后建议补一条负例。
8. brief §5 说"新增测试不少于 40 条"，rev22 从 400 到 433 是 +33；如果这条按"第一批"算，差 7 条；如果按整个 M1（含 DRW-0002）算，不构成失败。收口时说明口径即可。
9. brief §2 T07 D-04 说 message 截断到 ≤120 字符，D-06/实现/文档用的是 ≤200；不是错，但与本轮派工书的数字不一致，建议在图纸里写一句"按 200，覆盖 brief 的 120"。
10. T03 正文 L74 仍说"它 13 步里有近一半是别人的收据"，机器块已是 16 步；改正文。

## 5. 确认项（查过且成立）

- rev22 已注册：`ledger/current.jsonl` seq 39 `drawing.validated`，`drawing_hash=c9c0b13f…`，与机器块重算一致；`drawing check` full/list 都 0。
- 全量 433 条通过；干净 clone（无 `ledger/HEAD.json`）里 `tests.test_cli_exit` 6 条通过、`tests.test_scope_reverse` 4 条通过；工作树干净。
- 能力表：`EVENT_TYPES` 31、`_CAPABILITIES` 31、`set` 差集为空；未登记类型返回 `frozenset()`；`append("not.a.type", supervisor)` → `CapabilityError` / `E_CAPABILITY`；rev21 的 10 条映射逐条未变（6 validator + 3 worker + 1 reviewer）；`E_LEDGER_BUSY` 已进 `LEDGER_CODES`（5 个）。
- `LedgerBusy().code == E_LEDGER_BUSY`；真实持锁下 `prd register`、`drawing check`、`milestones confirm` 都退 4 且首行 `E_LEDGER_BUSY`；`ledger rotate` 退 2 且首行 `E_LEDGER_BUSY`；`plan --check` 在持锁下仍 0（见 p1-C3，这不是"确认它退 4"）。
- `.gitignore`：第 7 行 `**/ledger/*.lock` 同时命中根账本与 `tests/fixtures/replay/ledger/.lock`；第 6 行只命中根账本；第 6 行是冗余项，撤第 7 行才会让嵌套夹具变脏。D-18 的方向正确，但文件未改。
- `31d1d34`（rev21 T02 改 `ledger.py`）用 `--task T02` 仍是 `E_SCOPE_DRIFT`；`tests/test_scope_reverse.py` 的 `test_history_out_of_scope_is_still_named` 明确断言这一点，图纸 D-17 与 L146 也没有洗掉它。
- `prd/**` 下的空新文件仍被 forbidden 先拦（`E_SCOPE_DRIFT`）；T05 的 D-05 没打开这个口子。
- `deleted file mode` 仍走 `is_deleted` 拒绝；`rename` 的源/目标两个路径都进 `judge`（`previous_path`），没有发现重命名把 forbidden 或别的属主的文件悄悄放过；`renamed` 变量被解析但没有使用，属 p3。
- T05 D-06：finding 字段是 `detail`；有变更行时 detail 带首个变更行摘要（按字符 ≤60，换行/制表换空格）；无变更行时用固定文案、不附摘要；`tests/test_scope_drift_rev22.py` 8 条通过。
- T07 D-05/D-06：`_read_secret` 先认规范键 `records/client-connection/browser-session`，再认 `@<下标>`；`kind` 兼容 `grant` 与 `client-connection`；真实 `$DSH_HOME/.credentials.yaml` 是 `records:` 映射 + `kind: grant`，与测试夹具一致；服务端 `result.ok=false` 的 message 会截断/打码后进 detail；`docs/DSH-BRIDGE.md` §2/§5 已同步。
- `scope_drift` 的 `new file mode` 空文件：`parse_diff` 返回 `is_new=True`、`changes=()`；非 `prd/**` 放行，`prd/**` 拒绝；旧式 `--- /dev/null` 夹具仍放行。
- `ledger_core` 的导入期自检：`set(_CAPABILITIES) != EVENT_TYPES` 会在 import 时抛 `RuntimeError`；当前两边都是 31，未触发；没有看到它影响现有入口。

---

**给派工的一句话**：能力表与凭据两条可以照收；`scope_drift` 自判这条路还差三块拼图——T03 自己的声明与提交清单、T01 的 `.gitignore` 收据、以及"plan 到底算不算有锁入口"的事实。这三块不补齐，C-17/C-18 还是"工具判自己"的假绿。
