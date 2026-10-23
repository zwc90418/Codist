# DRW-0001 rev22 修订版独立评审（independent-d）

**结论：不能收。** 第二稿把第一稿的"任务改不了自己的文件"修成了"四类声明放行"，但 T03 自己的提交与 e2e/干跑仍无声明；三条新收据指向旧测试（新断言在 `_rev22` / `test_capability_table` 里，C 不跑它们），C-16 指向不存在的模块；D-16 的 `plan` 在真实持锁下退 **0**；更严重的是 rev22 的登记是把账本 seq 39 整行改写成新哈希，绕过了 `drawing check` 自己的 `E_REVISION_REWRITTEN`，账本不再是 append-only。

- 评审对象：`drawings/DRW-0001.md` rev22，`drawing_hash = c9c0b13f4d65d1a1e7107dc090d58cf387fddec3cd32d8eadbe96eeb6c49b2a9`；账本 seq 39。
- 评审基线：开始时 HEAD 为 `cf6bf27`；评审中作者又追加 `af957fd`（任务回执）与 `6608317`（r1-close），最终以 **HEAD 6608317** 为准。新增两个提交只动 `dispatch/**` 的新文件，不改变下面的五个施工提交判定。
- 评审方式：只读。所有写盘动作都在 `$env:TEMP` 的临时副本/临时根里做；写评审文件前 `git status --porcelain` 为空；写完后只有 `independent-c.md` / `independent-d.md` 两个未跟踪的评审文件；未改图纸、PRD、代码、账本。

---

## 0. 机械基线

```
$env:PYTHONPATH='src'
python -m unittest discover -s tests -t .          -> Ran 433 tests, OK, exit 0
python -m codist.drawing check drawings/DRW-0001.md -> pass, exit 0
python -m codist.drawing check drawings/DRW-0001.md --stage list -> pass, exit 0
python -m codist.prd check prd/PRD-0001.md         -> exit 0（E_AC_UNREACHABLE 全是 warn）
python -m codist.sources check                     -> exit 0
python -m codist.milestones check                  -> exit 0
python -m codist.plan --check                      -> exit 0
python -m codist.ledger verify --full              -> exit 0
python -m unittest tests.test_scope_reverse        -> Ran 4 tests, OK, exit 0
```

干净 `git archive HEAD`（无 `.git`、无 `ledger/HEAD.json`）：全量 `433 tests, OK (skipped=4)`；`tests.test_cli_exit` 单跑 `6 tests, OK`。4 条 skip 全是 `tests/test_scope_reverse.py`。

**但下面这些"绿"不证明合同：**

```
python -m unittest tests.test_scope_ignore_rules
  -> ModuleNotFoundError: No module named 'tests.test_scope_ignore_rules'
  -> FAILED (errors=1), exit 1        # T01 的 C-16，图纸里白纸黑字要求 exit 0

python -m unittest tests.test_ledger_codes     -> 6 tests（没有能力表断言）
python -m unittest tests.test_capability_table -> 6 tests（能力表断言都在这里；C-14 不跑它）
python -m unittest tests.test_scope_drift      -> 30 tests（没有 rev22 的 new file mode / 摘要断言）
python -m unittest tests.test_scope_drift_rev22-> 8 tests（rev22 断言都在这里；C-07 不跑它）
python -m unittest tests.test_dsh_bridge       -> 28 tests（没有 rev22 的 grant / message 断言）
python -m unittest tests.test_dsh_bridge_rev22 -> 9 tests（rev22 断言都在这里；C-05 不跑它）
```

---

## 1. 上一轮 p1 核对表

| 上轮 p1 | 状态 | 依据 |
|---|---|---|
| P1-1 能力越界 | **修了但有问题** | `.gitignore`（T01）、`docs/DSH-BRIDGE.md`（T07）、`tests/test_cli_exit.py`（T06）、`tests/test_plan_segments.py`（T04）都由 `writes` 放行，实测 CLI 判 0；**T03 的 `tests/test_ledger_e2e.py` 仍判 `E_SCOPE_DRIFT`**（T03 `authority_of: []`，没有 `writes`）。T03 实际提交 `cf6bf27` 也判 2。 |
| P1-2 收据可执行 | **修了但有问题** | C-17 已从占位符改成 `python -m unittest tests.test_scope_reverse`（4 OK）；5 个登记提交 CLI 全 0；但清单把 T03 自己的 `b097631` / `cf6bf27` / `e615eac` 排除，其中 `cf6bf27` 判 2；C-18 的 T03 循环因清单里没有 T03 行而空转。 |
| P1-3 D-17 | **已修**（p2 残留） | `EP-03.created_by` 已是 `T01`（L347）；`31d1d34` 以 `--task T02` 仍判 `E_SCOPE_DRIFT src/codist/ledger.py`，D-17 明文承认"历史事实，不改写也不洗掉"，`test_history_out_of_scope_is_still_named` 钉住。残留：T01 没有 C-13，散文 L25 却说"T01 的 C-13 是能力表"。 |
| P1-4 D-18 | **未修 / 修了但有问题** | 散文 L127 方向改对了（撤第 6 行，第 7 行是覆盖者），但 `.gitignore` 仍同时有 6、7 两行；C-16 `tests.test_scope_ignore_rules` 不存在（exit 1）；T01 r6 回执说"保留两行不动"，与图纸"撤第 6 行"相反。 |
| P1-5 D-16 | **修了但有问题** | `ledger` rotate 持锁退 2 + `E_LEDGER_BUSY`；`drawing`/`milestones` 持锁退 4；`prd register` 退 4。但 **`plan --check` 真实持锁退 0**（plan 根本不抢锁），`prd check` 也退 0；`test_ledger_busy` 全是 mock。 |
| P1-6 D-15 | **修了但有问题** | 31/31、10 条既有映射不变、未知类型空集、`append` 报 `E_CAPABILITY` 都实测成立；但 C-14 跑 `tests.test_ledger_codes`，能力表断言在 `tests.test_capability_table`，C-14 不跑它。 |
| P1-7 T06 | **修了但有问题** | 干净 archive 里 `tests.test_cli_exit` 6 OK、全量 433 OK（4 skip），行为成立；但 `tests/test_cli_exit.py:99` 仍是 `.unlink(missing_ok=True)`，D-03 说"改成先判存在再删"，r3 回执说"保留"，实现没改。 |
| P1-8 T03 白名单 | **修了但有问题** | T04 D-05 正式裁定"保留"白名单项，理由写进图纸；但 `64da722` 只改了 `plan.py`，`tests/test_plan_segments.py` 表旁没有属主注释，X-05 的"带属主注释"不成立；T03 D-02 说"只把 e2e 事件数断言改走 `Ledger.events()`"，没做，且 T03 没有 `writes`，即使做也会被判越界。 |
| P1-9 D6 编号 | **已修** | 缺陷表改成"T07 D-05"；T07 新增 D-06（message），字段名 `detail`；docs 由 T07 `writes` 放行，`9621f38` 判 0。 |
| P1-10 D-06 摘要 | **已修**（p3 边界） | T05 D-06 明确字段名是 `detail`，没有变更行用固定文案；`test_scope_drift_rev22` 8 条覆盖。纯删除/首个变更行的边界仍有小偏差（见 p3）。 |

---

## 2. p1（新的阻断）

### P1-1 rev22 的登记改写了账本 seq 39，绕过 `E_REVISION_REWRITTEN`，账本不再是 append-only

**位置**：`ledger/current.jsonl` 第 39 行；提交 `e615eac`；`src/codist/drawing.py:101-127`（`_check_ledger_revision`）；图纸 `confirmation.at`。

**现象**：
1. `e615eac` 对 `ledger/current.jsonl` 是 **1 行替换，不是追加**：
   - 旧 seq 39：`at=2026-10-23T04:28:04.639Z`，`drawing_hash=e81209c1…`，事件 `hash=22bf3b73…`；
   - 新 seq 39：`at=2026-10-23T04:45:06.365Z`，`drawing_hash=c9c0b13f…`，事件 `hash=3510f825…`；
   - 两行的 `prev_hash` 都指向 seq 38，seq 仍是 39。第一稿的注册事件被从账本里抹掉。
2. 把第一稿的账本（`git show 506ee42:ledger/current.jsonl`）放进临时根，再跑当前修订稿的 `drawing check`：

```
E_REVISION_REWRITTEN /revision: 账本已有 DRW-0001 rev22 且 drawing_hash 不同；同版本不许改写
exit=2
```

   当前 `drawing check` 能 pass，**唯一原因是账本第 39 行被手工改成了新哈希**，不是重新走了一遍合法的登记。
3. `python -m codist.ledger verify --full` 仍然 0：链自洽，没有测试会去比对"上一版账本长什么样"。这正是"测试绿不等于合同对"。
4. 提交顺序也说明第二稿是施工后回填：`87f6734`…`9621f38`（T01…T07 修复）都早于 `e615eac`（登记 rev22）；`docs/M1-CLOSE-BRIEF.md` §0/§4 要求"注册在前、施工在后"。
5. 图纸散文 L137 说 `confirmation.at` "更新为本稿实际写盘的时刻"，机器块 L2457 仍是 `2026-10-22T16:34:14.000Z`；新账本事件是 `2026-10-23T04:45:06.365Z`。签名时间没有更新。

**依据**：
```
git show e615eac -- ledger/current.jsonl
  - {"...at":"2026-10-23T04:28:04.639Z"... "drawing_hash":"e81209c1..." ... "seq":39 ...}
  + {"...at":"2026-10-23T04:45:06.365Z"... "drawing_hash":"c9c0b13f..." ... "seq":39 ...}

# 临时根：恢复 506ee42 的 ledger/current.jsonl，保留当前修订稿
python -m codist.drawing check drawings/DRW-0001.md --root <tmp>
  -> E_REVISION_REWRITTEN /revision, exit=2
```

**建议修法**：把第二稿升成 **rev23**（或走一条明确的 amend 事件通道），用 `drawing check` **追加**一条新的 `drawing.validated`（seq 40），保留 seq 39 的第一稿事件；同步更新 `REGISTRY.json`。`confirmation.at` 用实际重签时间。不要在 `current.jsonl` 上改历史行；如果要保留 rev22 这个号，就必须接受"同版本不同哈希"的语义变更并给出机器收据，而不是手工改账本。

**定性**：图纸端 + 流程/账本；这是本轮最硬的阻断。

---

### P1-2 C-17/C-18 的自我判定把 T03 自己的提交排除在外；`cf6bf27` 是实打实的越界

**位置**：`dispatch/DRW-0001/T03/rev22-commits.txt`；`tests/test_scope_reverse.py`；T03 D-02/D-03；`dispatch/DRW-0001/T03/r3/README.md` L39；`dispatch/DRW-0001/r1-close.md` L32。

**现象**：
1. C-17 现在是 `python -m unittest tests.test_scope_reverse`，读 `rev22-commits.txt` 的 5 行 `(sha, task)`，用 `judge` 判 0。五个登记提交（`87f6734 T01`、`64da722 T04`、`1380af4 T05`、`53d2188 T06`、`9621f38 T07`）实测 CLI 全 0。
2. 清单只排除 `e615eac` 一个注册提交的说法不成立：它同时排除了 `b097631` 和 `cf6bf27` 两个 T03 提交，注释和 `r1-close` 却把三个 SHA 混在一起说成"改的是 `drawings/**` 与 `ledger/current.jsonl`"。这是不对的：
   - `b097631` 改的是 `tests/test_scope_reverse.py`（新文件）与 `dispatch/DRW-0001/T03/rev22-commits.txt`（新文件）——按规则①本来可以过；
   - `cf6bf27` **修改**了既有文件 `tests/test_scope_reverse.py`（+5 行 skip），T03 没有 `writes`，实测：

```
python -m codist.scope_drift check --diff <cf6bf27.diff> --drawing drawings/DRW-0001.md --task T03
  E_SCOPE_DRIFT tests/test_scope_reverse.py:55 文件未被本任务声明或 authority 符号的出边认领
  exit=2
```

   - `e615eac` 以 T03 判，实测 6 条：

```
E_SCOPE_DRIFT dispatch/DRW-0001/dry-run.md:53 ...
E_SCOPE_DRIFT docs/PROGRESS.md:8 ...
E_SCOPE_DRIFT drawings/DRW-0001.md:13 文件命中 forbidden
E_SCOPE_DRIFT drawings/DRW-0001.rev22.json:1 文件命中 forbidden
E_SCOPE_DRIFT drawings/REGISTRY.json:1 文件命中 forbidden
E_SCOPE_DRIFT ledger/current.jsonl:39 ...
exit=2
```

3. C-18 的 `test_listed_commits_do_not_touch_other_owners_files` 只对 `task == "T03"` 的行检查；而 `entries()` 里没有任何 T03 行。循环 0 次，测试恒过。X-09 没有任何机器收据。
4. `r1-close.md` L32 说"T03 自己的两个提交（`e615eac` 注册、`b097631`/`cf6bf27` 收据）"——一句话列了三个 SHA，且说它们都改 `drawings/**` 与 `ledger/current.jsonl`，与 `git show --name-status` 不符。

**依据**：
```
# 五个登记提交（CLI，全部 exit 0）
87f6734 0 / 64da722 0 / 1380af4 0 / 53d2188 0 / 9621f38 0

# 被排除的 T03 提交
cf6bf27 T03 -> E_SCOPE_DRIFT tests/test_scope_reverse.py:55, exit 2
e615eac T03 -> 6 findings, exit 2
b097631 T03 -> 0（两个新文件，规则①）
```

**建议修法**：
- 把"注册提交"与"T03 自己的修复提交"分开。注册动作由操作员/校验器以单独提交完成，并明确记录；`b097631` / `cf6bf27` 进入 T03 的反向判清单。
- 给 T03 的 `declarations` 加它自己的 `writes`：`tests/test_scope_reverse.py`、`dispatch/DRW-0001/T03/rev22-commits.txt`、`dispatch/DRW-0001/dry-run.md`；或者把 `tests/test_scope_reverse.py` 的维护归属到 T03 并写进图纸。
- `test_listed_commits_do_not_touch_other_owners_files` 改成对**所有** T03 提交跑 `git show --name-only`，并对清单做"必须覆盖所有非注册 T03 提交"的自检；否则删掉它，别留空断言。
- 同步修正 `r1-close.md` / `T03/r3/README.md` 的 SHAs 与文件清单。

**定性**：图纸端 + 收据；排除是自说自话，不是禁区豁免能解释的。

---

### P1-3 规则⑤的五类声明没有兑现它声称的语义：`writes` 可跨属主、`created` 是死类、`modified` 只挡 `+` 行、图纸根本不能被声明

**位置**：`src/codist/scope_drift.py` `_write_declarations`（L266-319）与 `_judge_file`（L330-371）；图纸 §越界判定 L103；`dry-run.md` L73。

**现象**（全部在临时根/进程内实测，未改仓库）：

| 输入 | 结果 | 说明 |
|---|---|---|
| T03 + `writes: ["src/codist/ledger_store.py"]` | **PASS** | `writes` 可以认领另一个任务的模块；完全绕过 `authority_of` |
| T03 + `created: [{"path":"docs/X.md","reason":"x"}]` | `E_SCOPE_DRIFT` | `_judge_file` 只查 `writes` / `generated` / `modified`，**从不查 `created`**；该类是死代码 |
| T03 + `modified: [{"path":"src/codist/ledger_store.py","reason":"x"}]`，diff 为纯删除（无 `+` 行） | **PASS** | "只许改机器块里的目标字段"实际只查"有没有 `+` 行"；删掉任意模块的任意行都能过 |
| T03 + `writes: ["drawings/DRW-0001.md"]` | `E_SCOPE_DECL_INVALID` + `E_SCOPE_DRIFT` | forbidden 确实挡住了；这一条是好的 |
| T03 + `created`/`modified`，`reason: ""` | 通过形状检查 | 只查 `isinstance(str)`，空串也算"写了理由" |
| T01 / T04 / T06 / T07 的 `writes` | 通过 | 但都是裸字符串，没有 `reason`；和散文 L14 "带理由的声明"不一致 |

另外两条结构性矛盾：
- 散文 L103 把"图纸"列为五类声明可以认领的对象，但五类声明一律不能命中 `forbidden`，而 `drawings/**` 在 `forbidden` 里。于是 `modified` 宣称的"只许改机器块里的目标字段"在本图**没有任何合法对象**。
- `dry-run.md` L73 说 D3 的图纸机器块"由 T03 的 `created` 声明"认领。T03 的 `declarations` 里没有 `created`；即便有，`drawings/**` 也会先报 `E_SCOPE_DECL_INVALID`。这个落点表本身不成立。

**依据**：
```
T03 + writes ledger_store.py       -> []
T03 + created docs/X.md            -> [('docs/X.md','E_SCOPE_DRIFT',...)]
T03 + modified ledger_store.py     -> []   # 纯删除 hunk，无 +
T03 + writes drawings/DRW-0001.md  -> E_SCOPE_DECL_INVALID + E_SCOPE_DRIFT
```

**建议修法**：
- 实现 `created` 分支（对"该任务先前创建的既有路径"放行，仍先判 forbidden）；否则从散文/五类声明里删掉它。
- `writes` 要么只允许"模块/测试属主认领不到、且已在该任务声明里列明理由"的路径（至少对 `src/codist/**` 的跨属主路径报 `E_SCOPE_DECL_INVALID`），要么在图纸里明确它就是"任务级全文件授权"，别把它包装成"只能用于模块认领不到的文件"。
- `modified` 若要保留，必须真正校验目标字段（例如只允许 `+`/`-` 成对出现在声明的 JSON 字段路径上）；否则删掉它，别给"只改机器块"的假保证。
- `reason` 要求非空；`writes` 也要求理由。把"图纸"从五类声明的可认领对象里去掉，或另设 amend 通道。

**定性**：代码/图纸端；这是本轮引入的新机制，语义没有落地。

---

### P1-4 三条新收据指向旧测试，C-16 指向不存在的模块；`done_when` 里的 X 其实没有被 C 跑

**位置**：T01 C-14 / C-16；T05 C-07；T07 C-05；`done_when.evidence`；T01 r6、T05 r3、T07 r3 回执。

**现象**：新测试确实写了、也确实在 433 里全绿，但图纸的 C 命令没有指向它们：

| X | 合同收据 C | C 实际跑的文件 | 真正包含断言的测试 | 结果 |
|---|---|---|---|---|
| T01 X-08 | C-14 `tests.test_ledger_codes` | 6 条：码表 + `system.recovered` | `tests/test_capability_table.py` 6 条 | C-14 不证明 31/31、10 条不变、未知空集、append `E_CAPABILITY` |
| T05 X-04 | C-07 `tests.test_scope_drift` | 30 条，无 rev22 断言 | `tests/test_scope_drift_rev22.py` 8 条 | C-07 不证明 new file mode / 行摘要 |
| T07 X-02/X-03/X-04 | C-05 `tests.test_dsh_bridge` | 28 条，无 grant/message | `tests/test_dsh_bridge_rev22.py` 9 条 | C-05 不证明 grant 形状 / message |
| T01 X-10 | C-16 `tests.test_scope_ignore_rules` | **模块不存在** | 无 | `ModuleNotFoundError`, exit 1 |
| T06 X-02 | C-13 `tests.test_cli_exit` | 当前工作区（有 HEAD.json） | 同文件但缺"干净副本"条件 | 干净 archive 里 6 OK，但 C-13 本身没有跑那个条件 |
| T03 X-09 | C-18 `tests.test_scope_reverse` | 5 行清单里没有 T03 行 | 循环 0 次 | 恒过，什么也没证明 |

T01/T05/T07 的施工回执自己跑的是新测试（T01 r6 L70、T05 r3 L38-39、T07 r3 L45-46），但图纸的 C 不是。也就是说：**工人知道要跑哪个文件，合同里的收据却不是那个文件**；`done_when` 拿 C-14/C-07/C-05 当 X-08/X-04/X-02 的证据，证据链是断的。

**依据**：
```
test_ledger_codes: 6 tests, OK；无 set(_CAPABILITIES) 断言
test_capability_table: 6 tests, OK；有 31/31、10 条、未知空集、E_CAPABILITY
test_scope_drift: 30 tests；test_scope_drift_rev22: 8 tests（新断言）
test_dsh_bridge: 28 tests；test_dsh_bridge_rev22: 9 tests（新断言）
tests.test_scope_ignore_rules -> ModuleNotFoundError, exit 1
```

**建议修法**：
- 把 C-14 改成 `tests.test_capability_table`（或把能力表断言并进 `test_ledger_codes`）；把 C-07 改成包含 `tests.test_scope_drift_rev22`；把 C-05 改成包含 `tests.test_dsh_bridge_rev22`。
- 新增 `tests/test_scope_ignore_rules.py`（T01 的新文件，规则①允许）并把 C-16 指向它；或者把 C-16 改成一条真正可执行的 `git check-ignore` + `rotate` 收据。
- C-13 增加"`git archive` 到临时目录后跑"的步骤/收据，或让 `test_cli_exit` 自己断言"HEAD 缺失时也能重建"并把这个断言写进 X-02。
- C-18 改成对全部 T03 提交跑 `git show --name-only`；否则删掉 X-09。
- `done_when.evidence` 必须列出真正跑新断言的那个 C。

**定性**：图纸端/收据；这是本轮"新测试写了但没接进合同"的系统性问题。

---

### P1-5 D-16 的"四个有锁入口"仍不是事实；`plan` 真实持锁退 0

**位置**：T01 D-16（L886）、正文 L125、X-09/C-15、`tests/test_ledger_busy.py`、`src/codist/plan.py` / `prd.py`。

**现象**：真实持锁（临时根，`Ledger(tmp).locked()` 期间跑子进程）：

```
ledger rotate --force  -> exit=2  first='E_LEDGER_BUSY: 另一个写者正持有账本锁'
ledger recover         -> exit=2  first='E_LEDGER_BUSY: ...'
prd check              -> exit=0  first='['                  # 不抢锁
prd register           -> exit=4  first='E_LEDGER_BUSY: ...'  # 抢锁
drawing check          -> exit=4  first='E_LEDGER_BUSY: ...'
milestones confirm     -> exit=4  first='E_LEDGER_BUSY: ...'
plan --check           -> exit=0  first='docs\PROGRESS.md 与派生结果一致'   # 不抢锁
plan --write           -> exit=0                              # 不抢锁
```

所以：
- `ledger` 退 2 + 首行码，这是对的，已修；
- 真正会抢锁并退 4 的只有 `prd register`、`drawing check`、`milestones confirm`；
- `plan` 根本不抢锁。它新增的 `except LedgerBusy -> 4` 只能被 mock 或更下层意外抛出触发；`plan --check` 在真实持锁下退 0，不是 4；
- `prd check` 也不抢锁，同样退 0。

`tests/test_ledger_busy.py` 用 `mock.patch` 分别给 `prd.register_file`、`drawing.check_file`、`milestones.Ledger`、`plan.load_events` 注入 `LedgerBusy`。它证明的是"四个 `except` 分支的退出码与首行格式"，**没有证明任何命令真的会抢锁，也没有证明真实锁会抛 `LedgerBusy`**。docstring 的"四个入口退 4"因此是误导。

D-16 自身也自相矛盾：它先说"四个有锁入口"，然后点名 `ledger`/`plan`/`prd`/`drawing`/`milestones` 五个，最后说"改完后四者都退 4"；正文 L125 说四个是 prd/drawing/milestones/plan，而 D-16 又让 `ledger` 退 2。

**依据**：上面的真实持锁输出；`test_ledger_busy` 全文（6 条全是 mock）；`plan.py` 的 `except LedgerBusy` 只有在 `load_events` 抛出时才可达，而 `plan --check` 的读取面不拿写锁。

**建议修法**：
- D-16 改成"三个持锁入口（`prd register`、`drawing check`、`milestones confirm`）退 4；`plan` 只读，不持锁，防御性保留 `except` 但不得声称持锁退 4；`ledger` 子命令退 2 + 首行码"。
- 或让 `plan` 真正持锁（不推荐；它是只读派生）。
- `test_ledger_busy` 补一条真实子进程持锁用例：在临时根持锁，分别跑三个入口（必须 4）与 `plan --check`/`prd check`（必须 0 或明确说明不适用）。
- 修正 X-09 的断言，去掉"plan 持锁退 4"。

**定性**：图纸端 + 施工端 + 测试；上一轮的 P1-5 只修了码和文案，没修事实。

---

### P1-6 D-18 没有执行，C-16 无法运行，图纸与任务回执互相矛盾

**位置**：`.gitignore` 6/7 行；T01 D-18（L898）、X-10/L960、C-16/L1113；`dispatch/DRW-0001/T01/r6/README.md` L64。

**现象**：
1. `.gitignore` 仍是两行：
   ```
   6: ledger/*.lock
   7: **/ledger/*.lock
   ```
   `git check-ignore -v --no-index` 对 `ledger/.lock`、`tests/fixtures/replay/ledger/.lock`、`tests/fixtures/no-ledger/ledger/.lock` 都命中第 7 行。
2. 图纸 D-18 说"撤第 6 行消冗余、撤第 7 行会让夹具锁文件变脏"，方向是对的；但 T01 r6 回执 L64 说"**本轮处置：保留两行不动**"，并称"图纸 §环境前提 已记明"。实际 §环境前提（L133-140）没有任何 `.gitignore` 条目；L127 也只说"撤第 6 行消冗余"，没有说"保留两行"。
3. C-16 `python -m unittest tests.test_scope_ignore_rules` 直接 `ModuleNotFoundError`，exit 1。X-10 "两种处置都有实测输出"不成立：T01 r6 只给了保留分支的两条 `git check-ignore`，没有"撤第 6 行后跑 rotate + git status --porcelain"的输出。
4. D-18 自己说"否则保留两行，依据写进 §边界 散文"；实际 §边界 L127 是"撤第 6 行"的口径，不是"保留"的依据。图纸与回执对同一件事给了相反决定。

**依据**：
```
git check-ignore -v --no-index ledger/.lock tests/fixtures/replay/ledger/.lock
  .gitignore:7:**/ledger/*.lock  (both)
python -m unittest tests.test_scope_ignore_rules
  ModuleNotFoundError ... exit 1
```

**建议修法**：
- 二选一并写死：①撤第 6 行，补 `tests/test_scope_ignore_rules.py`（新文件，T01 可创建），在干净副本里跑 T01 C-02 后断言 `git status --porcelain` 只含 `.gitignore` 且 `check-ignore` 仍命中第 7 行；②保留两行，把"为什么保留"写进 §环境前提或 §边界，并把 D-18/X-10 改成保留分支的实测输出（含一次 rotate 后的 status）。
- 无论哪条，都要让 C-16 指向一个真实存在的测试文件；`drawing check` 不执行命令，不能拿 pass 当收据。

**定性**：图纸端 + 收据；上一轮的 P1-4 只改了方向，没落地。

---

### P1-7 合同与提交不一致：T03 e2e、T04 属主注释、T06 `missing_ok` 三件都没落地

**位置**：T03 D-02；`tests/test_ledger_e2e.py:56-69,121-124`；T04 D-05/X-05；`tests/test_plan_segments.py:24-35`；T06 D-03；`tests/test_cli_exit.py:99`；T03/T04/T06 r 回执。

**现象**：

| 合同要求 | 提交/代码事实 | 结论 |
|---|---|---|
| T03 D-02："T03 只把 e2e 的事件数断言改走 `Ledger.events()`，seed 与字节断言保留直读" | `event_snapshot()` 仍直接读 `current.jsonl` 与 `archive/*.jsonl`（L56-69），`assert_preserved` 也走它；全文件没有 `Ledger.events()` | 没做 |
| 同上：T03 有权做这件事 | T03 `authority_of: []`，没有 `writes`；`judge(T03, tests/test_ledger_e2e.py)` -> `E_SCOPE_DRIFT` | 即使做也越界 |
| T04 D-05/X-05：白名单项"由 T04 正式裁定保留，并在表旁注释写明理由与属主" | `64da722` 只改 `src/codist/plan.py`；`tests/test_plan_segments.py` L24 只有一句泛泛的"仅 IO、恢复面及逐一登记的既有测试可直接操作段"，没有 T04/属主/理由；X-05 的"带属主注释"不成立 | 只在回执里写了理由，没写进表旁 |
| T06 D-03："只把那行显式删 HEAD 改成先判存在再删" | `tests/test_cli_exit.py:99` 仍是 `(root / "ledger/HEAD.json").unlink(missing_ok=True)`；`53d2188` 只改了 `drawing.py`/`milestones.py`/`test_drawing_contract.py`；T06 r2 L37-41 明确说"保留" | 合同与实现/回执不一致 |

补充：`dispatch/DRW-0001/T03/r3/README.md` L20 说 T06 "保留 `missing_ok` 并说明理由"，L21 说 T04 "正式裁定保留白名单项（`64da722`）"——后者把只改 `plan.py` 的提交说成裁定提交；`r1-close.md` L32 又把三个 T03 SHA 说成"两个提交"且都改 `drawings/**`/`ledger`。

**依据**：上述文件行号与 `git show --stat 64da722/53d2188`；`judge(T03, test_ledger_e2e.py)` 实测 `E_SCOPE_DRIFT`。

**建议修法**：
- T03 D-02：把 e2e 事件数改写交给 T01（`tests/test_ledger_e2e.py` 的属主是 `ledger`），或给 T03 加 `writes` 并明确它确实要改；如果本轮决定"不改 e2e"，就把 D-02 改成"不碰，T04 保留白名单"，删掉"改走 `Ledger.events()`"。
- T04：把属主/理由注释写进 `tests/test_plan_segments.py` 表旁，或把 X-05 改成"理由写在 T04 回执/图纸 D-05"（并给出路径）。
- T06：如果要保留 `missing_ok`，把 D-03 改成"保留 `missing_ok=True`，理由：干净克隆没有 HEAD，裸 `unlink` 会 `FileNotFoundError`"，并让 X-02 的收据在干净副本里跑；不要一边说"改成先判存在"一边不改。
- 修正 T03/T04/T06 回执中的错误归属。

**定性**：图纸端 + 施工端；这不是"测试绿"能盖住的。

---

## 3. p2（该改，不单独阻断）

1. **`confirmation.at` 与干跑顺序不实**（L2457、L137、`dispatch/DRW-0001/dry-run.md` L78）。`confirmation.at=2026-10-22T16:34:14Z`；账本 seq 39 新事件是 `2026-10-23T04:45:06Z`；`dry-run.md` 的 mtime 是 `2026-10-23 12:52:57 +0800`（=04:52:57Z），提交 `e615eac` 在 04:53:42Z。dry-run 文件里写"干跑结论（写于确认之前）"，但它在注册之后、也在 `confirmation.at` 之后；REQ-44 的"早于 confirmation.at"不成立。`REGISTRY.json` 的 rev22 旧 04:28 条目也被 04:45 条目替换。建议按 P1-1 升版后重签，`at` 用实际时间，dry-run 放在重签之前；或在 §环境前提明说"沿用旧 at 是已知妥协"并给出理由。
2. **`prd_consistency.LEDGER_CODES` 仍是第二份码表，且缺 `E_LEDGER_BUSY`**（`src/codist/prd_consistency.py:22-24`：`E_LEDGER_MISSING / E_SEGMENT_TAMPERED / E_HEAD_MISMATCH / E_USAGE / E_CAPABILITY`）。图纸已把它记为欠账，但 R4 仍破；`D-10` L850 还写"登记 4 个"，与 D-16 的 4→5 冲突。建议从 `ledger_codes.LEDGER_CODES` 派生，或加 `E_LEDGER_BUSY` 并把该文件从 T01 `import_only` 移出；`D-10` 改成"见码表，不抄数字"。
3. **`_server_message` 打码过度**（`src/codist/dsh_bridge.py:184-198`）。`[A-Za-z0-9_-]{32,}` 会把 UUID、session id 一起吃掉：
   ```
   "workspace 0f8fad5b-d9cb-469f-a165-70867728950e not found"
     -> "workspace <redacted> not found"
   "session 0123456789abcdef0123456789abcdef missing"
     -> "session <redacted> missing"
   "v1.2 deprecated field" -> "<redacted> deprecated field"
   ```
   这些是有用的定位信息，不是密钥。建议只对**已知的 cookie/secret 值**做精确替换（把 cookie、secret 传进 `_server_message`），或只匹配 `dsh-auth-` 前缀与 43 字符的 base64url；不要用"任意 ≥32 字符"的宽规则。
4. **T05 D-06 的"纯删除不要摘要"与实现不符**。`_drift` 对有 `changes` 的文件总是拼首个新增行（没有新增行则退回落到的第一行），所以删除一个有内容的文件时 detail 仍带"该行：secret payload"；D-06 括号里的"纯删除"不成立。另外 D-06 说"首个变更行"，实现取的是"首个新增行"；`line` 是最小变更行号，detail 可能来自另一行。建议改文案为"首个新增行；纯删除取第一行或固定文案"，并补一条删除文件的断言。
5. **解析放宽的边界**：`new file mode` 对**已存在路径**的 diff 也会把 `is_new=True`，规则①直接放行（实测 T03 + `src/codist/ledger_store.py` 的 `new file mode` 段 -> 0）；只有 `diff --git` + `index` 的 header-only 段也被当零变更接受（T05 r3 debt 已承认）。输入约定是 `git show`，所以是已知取舍；但图纸应写明"不防伪造 diff"，并给 header-only 一个明确拒绝或明确接受的理由。`deleted file mode` 判 deleted 后仍会被 `_drift` 处理，删除仍报 drift，安全；rename 同时判源和目标，也安全；`renamed` 变量目前未使用。建议把 `renamed` 用起来或删掉，补 header-only 的断言。
6. **`test_scope_reverse` 的 skip 说明指向不存在的文件**（L56：`T03/README.md`）。实际存在的是 `dispatch/DRW-0001/T03/r3/README.md`。另外 `setUp` 在无 `.git` 时跳过整个类，连 `test_commit_list_is_populated`（不需要 git）也跳过；建议只 skip `git show` 相关用例，或把指针改成 `r3/README.md`。
7. **散文/编号的过期口径**：L25 说"T01 的 C-13 是 `allowed_roles` 覆盖 31/31"，但 T01 的 steps 里根本没有 C-13（C-12→C-14），真正的能力表收据是 C-14；L74 说 T03 "13 步"，实际 16 步；D-10 仍写 4 个码；`dry-run.md` L73 的 `created` 落点不存在。建议统一一次编号表，或把 C-13 补成 recover 收据（brief §2 T01 原本要的就是这个）并把能力表改 C-14。
8. **r1-close 的收口判据 #1 不成立**：`dispatch/DRW-0001/r1-close.md` L9/L16 自己写"新增 33 < 40"，并说"需要操作员裁决"。§5 #1 要求新增 ≥40；这不是 rev22 合同缺陷，但 M1 收口前必须解决。§5 #8 的"账本新增事件可解释"也因 P1-1 的 seq 39 改写而不成立（没有新增 rev22 事件，只有替换）。
9. **`writes` 裸字符串 / `reason` 空串**（同 P1-3）：T01/T04/T06/T07 的 `writes` 都没有理由；`created`/`modified` 只查 `isinstance(str)`，`reason: ""` 通过。散文 L14/L103 的"带理由"没有兑现。建议 `writes` 也要求 `reason` 非空，或把"理由"只作为评审散文，不要写进合同。
10. **`T05` 回执说"纯删除不用摘要"但代码用了**；`T07` 回执把 UUID 当 base64url 打码；`T03`/`T04` 回执的提交归属错误——这些都是"回执比代码更乐观"，评审时不能拿回执当证据。

---

## 4. p3（可议/不急）

1. `_summary`/`_drift` 的摘要取"首个新增行"而不是"首个变更行"；`line` 取最小变更行；两者在多行 hunk 里可能不对应。建议在 D-06 写清"摘要取首个新增行"。
2. `WRITE_TARGETS = frozenset({"file"})`（L262）未使用；`_parse_file` 的 `renamed` 变量未使用；`_write_declarations` 的 `reason` 空串问题。清理死代码。
3. `E_SCOPE_DECL_INVALID` 与 `E_SCOPE_DRIFT` 对"writes 命中 forbidden"同时报两条；如果这是有意的"双保险"，在图纸里写明；否则只保留 declaration invalid。
4. `_server_message` 的 `v1.\S+` 规则会把 `v1.2` 这类版本号整段打码；同 P2-3。
5. `T07 D-06` 的散文说"`_check_status` 现在只打印固定文案"，实际改的是 `_post` 的 `result.ok` 分支；`_check_status` 仍只处理 HTTP status。建议把落点写准。
6. `Ledger` 仍 21 个方法 > `type_members=15`（T01 r5 p2）；`_ledger_recover.py` 仍不在 `architecture.modules`；`prd_consistency` 第二份码表——三笔旧债，rev22 只记了后两笔。
7. `scope_drift check` 仍没有无参自检；题面那条裸 `scope_drift check` 退出 3 是预期（EP-05 需要三个参数），不是缺陷；如果评审流程要求"跑一遍"，应写全参数。
8. `test_scope_reverse` 的 `test_listed_commits_do_not_touch_other_owners_files` 除空转外，还只查 `test_cli_exit.py`/`test_plan_segments.py` 两个路径；如果未来 T03 碰了第三个别人的文件，它也不会报。建议改成"T03 不得改任何非自己声明的路径"。
9. `T01 r6` L64 说"属于 T01 的 `materialized` 范围之外"，但 T01 没有 `materialized` 声明；措辞不准。
10. `T03` 的 `X-08`（C-16）只证明三个测试一起绿，不证明"diff 不含两个文件"；那个断言在 X-09/C-18，而 C-18 空转。建议把两者合并成一条真实收据。

---

## 5. 确认项（查过且成立）

- **全量/门禁**：`433 tests, OK`；干净 `git archive` 里 `433 tests, OK (skipped=4)`；`test_cli_exit` 在无 `HEAD.json` 的干净副本里 `6 tests, OK`；`drawing check` full/list、`prd check`、`sources`、`milestones`、`plan --check`、`ledger verify --full` 都是 0。
- **rev22 当前登记**：机器块 `drawing_hash=c9c0b13f…` 与账本 seq 39、`drawings/REGISTRY.json`、`DRW-0001.rev22.json` 一致；`drawing check` pass。
- **五个登记提交**：`87f6734 T01`、`64da722 T04`、`1380af4 T05`、`53d2188 T06`、`9621f38 T07` 的 `git show --format= --no-ext-diff --no-renames` diff 喂给 CLI 都 exit 0。
- **历史越界仍被点名**：`31d1d34` 以 `--task T02` 判 `E_SCOPE_DRIFT src/codist/ledger.py`；D-17 明文承认，`test_history_out_of_scope_is_still_named` 通过。
- **能力表**：`len(EVENT_TYPES)==31`、`len(_CAPABILITIES)==31`；既有 10 条映射（`LEGACY`）逐条不变；`allowed_roles("not.a.type") == frozenset()`；`append("not.a.type", supervisor)` -> `CapabilityError code=E_CAPABILITY`；`ledger_core` 导入期自检 `set(_CAPABILITIES) != EVENT_TYPES` 会 `RuntimeError`。
- **E_LEDGER_BUSY**：`LEDGER_CODES` 有 5 个码；`LedgerBusy("x").code == "E_LEDGER_BUSY"`；真实持锁下 `ledger rotate/recover` 退 2 + 首行码；`drawing check`/`milestones confirm`/`prd register` 退 4 + 首行码。
- **规则⑤的禁区**：`writes`/`created`/`modified` 命中 `drawings/**` 会 `E_SCOPE_DECL_INVALID`；`generated` + `materialized` 不能带 `+` 行改写；`materialized` 只接受 `tests/fixtures/` 与 `dispatch/`。
- **四个原越界文件**：T01 `.gitignore`、T07 `docs/DSH-BRIDGE.md`、T06 `tests/test_cli_exit.py`、T04 `tests/test_plan_segments.py` 由 `writes` 放行（临时合成 diff 实测 0）。
- **T03 e2e 仍无声明**：T03 + `tests/test_ledger_e2e.py` 判 `E_SCOPE_DRIFT`；T01 判 0（`test_ledger` 最长前缀归 `ledger`）。
- **白名单仍需要**：删掉 `tests/test_plan_segments.py` 的 `tests/test_ledger_e2e.py` 项会让 `test_current_segment_references_have_explicit_repository_allowlist` 红；T04 保留的裁定在图纸 D-05（不在 `64da722`）。
- **`.gitignore` 第 7 行是覆盖者**：`git check-ignore -v --no-index` 对根账本与嵌套夹具都命中第 7 行；撤第 7 行会让嵌套夹具锁文件变脏；撤第 6 行才消冗余。
- **D6**：`_read_secret` 现在同时接受 `kind: grant` 与 `kind: client-connection`，键名不对走 `E_DSH_AUTH`；`test_dsh_bridge_rev22` 的 9 条通过；字段名是 `detail`；无变更行用固定文案。
- **D-17**：`architecture.entrypoints[EP-03].created_by` 已是 `T01`；`invoke` 写明"解析归 T01；恢复逻辑归 T02"；T01 的 `authority_of` 有 `ledger#main`。
- **D-18 方向**：散文 L127 已把"撤第 6 行"写成正确方向（第 7 行是覆盖者），不再是第一稿的反向说法——但如 P1-6 所述没有执行。
- **新增提交**：`af957fd`/`6608317` 只是 `dispatch/**` 的新文件（任务回执与 r1-close），不在 `rev22-commits.txt` 里；它们没有改变上述五个施工提交的判定。`git status` 干净。
- **评审只读**：所有 `rotate`/`drawing check` 的临时动作都在 `$env:TEMP` 的副本里；仓库内的 `ledger/current.jsonl`、图纸、PRD、代码均未改。

---

## 6. 最小可收路径（按顺序）

1. **先修账本/版本**：rev23（或显式 amend 事件）追加 `drawing.validated`，保留 seq 39 第一稿事件； `confirmation.at` 用实际重签时间；dry-run 放在重签之前；不要再改 `current.jsonl` 的历史行。
2. **再修 T03 的自我判定**：把 `b097631`/`cf6bf27` 纳入反向判；给 T03 加自己的 `writes`（`tests/test_scope_reverse.py`、`dispatch/DRW-0001/T03/rev22-commits.txt`、`dispatch/DRW-0001/dry-run.md`）；C-18 改成非空断言。
3. **再把收据接上**：C-14→`test_capability_table`、C-07→`test_scope_drift_rev22`、C-05→`test_dsh_bridge_rev22`、C-16→真实存在的 `test_scope_ignore_rules`；`done_when` 跟着改。
4. **再修 D-16/D-18 的事实**：三个真实持锁入口 + `plan` 只读；撤第 6 行或明确保留两行；补 rotate/status 收据。
5. **最后处理合同与提交的不一致**：T03 e2e、T04 属主注释、T06 `missing_ok` 三选一（改合同或改代码），不要两头都写。

**结论再说一次：不能收。** 不是因为测试不绿（它是绿的），而是因为绿的东西没有接在合同上，合同里的事实又有两处是反的：账本被改写、plan 不持锁。
