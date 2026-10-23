# DRW-0001 rev23 独立评审（reviewer-2）

**结论：不能收。**

评审对象是 `drawings/DRW-0001.md` rev23（`drawing_hash = 78e5f8fe…`，账本 `seq 40`）与它对应的施工回执 `dispatch/DRW-0001/T03/r4/README.md`。注册提交是 `e7c3fc4`（2026-10-23 13:32:41）；评审开始后 HEAD 又前进到 `b786728`（13:33:52，改 `scope_drift.check` 与新增 `tests/test_declaration_tightening.py`），该提交没有更新图纸、C 表或 r4 回执。本评审以**注册态 `e7c3fc4`** 为合同基线，同时标注 `b786728` 带来的差异；两个状态都实测过。

评审方式：只读。所有写盘实验都在 `%TEMP%` 的隔离 clone / 临时副本里做；仓库内只新增本文件。基线 `$env:PYTHONPATH='src'`，隔离 clone（`codist-rev23-review` = e7c3fc4，`codist-rev23-head2` = b786728）。

---

## 0. 机械基线

| 命令 | e7c3fc4（注册态） | b786728（评审中前进） |
|---|---|---|
| `python -m unittest discover -s tests -t .` | **Ran 440, OK**（exit 0） | **Ran 446, OK**（exit 0） |
| `python -m codist.drawing check drawings/DRW-0001.md` | pass / 0 | pass / 0 |
| `python -m codist.drawing check … --stage list` | pass / 0 | pass / 0 |
| `python -m codist.prd check prd/PRD-0001.md` | 0（`E_AC_UNREACHABLE` 仍全是 warn） | 0 |
| `python -m codist.sources check` | 0 | 0 |
| `python -m codist.milestones check` | 0 | 0 |
| `python -m codist.plan --check` | 0 | 0 |
| `python -m codist.ledger verify --full` | 0 | 0 |
| 干净 `git archive`（无 `.git`）跑全量 | **440 tests, 10 failures, skipped=4** | — |

**评审期间工作区动过。** 13:33:18 `src/codist/scope_drift.py` 被改、13:33:36 新增 `tests/test_declaration_tightening.py`，13:33:52 提交为 `b786728`；注册提交是 13:32:41。也就是说，`e7c3fc4` 的“440 tests”回执与当前 HEAD 的 446 tests 不是同一棵树；本评审的对照组因此一律用 `git diff f519827 HEAD`，不用会移动的 `HEAD~3`。

---

## 1. 督导裁定的核对表（§2 五条 + §3 两项）

| # | 裁定 | 状态 | 依据 |
|---|---|---|---|
| ① | 自判派生分类 | **未修（实质）** | `classify_segment(22)` 实际返回 `e615eac` 且 `reasons=[]`，而 `is_contract_author` 对 **506ee42 与 e615eac 都为 True**；rev22 有两条契约提交，测试却断言“同时成立”。分类器只检查 contract **之后**是否又出现契约提交，不检查它是否先于该 rev 的任务提交；`classify_segment` 只被自己的测试引用，C-17 仍读手写的 `rev22-commits.txt`（5 行、无 T03）。详见 P1-1。 |
| ② | `plan` 加锁 | **已修（行为）/ 收据不足** | `with Ledger(root).locked():` 包住 `load_events` + `render(derive(root))`；真实持锁下 `plan --check` **rc 4，首行 `E_LEDGER_BUSY`**；无死锁（`load_events → ledger_store.events → _scan` 不再拿锁）；`ledger/` 不存在时 `plan` 退 3 且不创建目录。但 C-15 仍是 `mock.patch`，见 P2-3。 |
| ③ | `writes` 收紧 | **修了但有问题（注册态未生效，补丁态违约束）** | 注册态 `scope_drift.check()` **没有**传 `head_paths`，`created` 对既有 `docs/PROGRESS.md` 只报 `E_SCOPE_DRIFT`、不报 `E_SCOPE_DECL_INVALID`；`b786728` 才把 `head_paths` 接上，但它读 `git ls-tree HEAD`，与 T05 `must_not`“不得读工作区的真实 git 状态”直接冲突。另 `forced` / `modified` 纯删除 / `writes` 认领账本都还是后门。详见 P1-2、P1-3。 |
| ④ | 重号即拒 | **修了但有问题（只加了测试）** | `E_REVISION_REWRITTEN` 与 `_check_ledger_revision` 早在 `b20c9f2` 就存在，rev23 **没有改 `drawing.py` / `drawing_schema.py`**；测试改标题后同时报两条 `E_REVISION_REWRITTEN`（schema + ledger）和 `E_CONFIRMATION_STALE`，断言只能证明“有码”，不能区分哪条是“重号”。把 `_check_ledger_revision` 打掉后该测试仍过（registry 那条在兜）。不写事件/不改 registry 有断言（L54-55），但只因为校验在 `_commit` 之前失败。详见 P2-6。 |
| ⑤ | 判据 1 改口径 | **未达成** | 全图 59 个 C；r4 的 C→命令表只有 **8 行**；`tests.test_contract_author`、`tests.test_revision_rewritten`、`tests.test_declaration_tightening` 三条新收据**都不在表里**，也不在任何 C 的 `run` 里。C-14/C-07/C-15 分别不跑真正含 X-08/X-05/X-09 断言的测试。详见 P1-5。 |

§3 的两项边界：

| # | 项 | 状态 | 依据 |
|---|---|---|---|
| D-18 | `.gitignore` 真改文件 | **已修** | `git diff f519827 HEAD -- .gitignore` = 删 `ledger/*.lock`；`git check-ignore -v --no-index` 对根账本、`replay` 夹具、`no-ledger` 夹具都命中 `.gitignore:6:**/ledger/*.lock`；`tests.test_gitignore_lock_rule` 3 条 OK，对照组（只留 `ledger/*.lock` 后夹具锁不再被忽略）是真的会失败。**但** C-16 的测试从不跑 `rotate`，X-10 的“干净副本跑 rotate”没有收据（P2-2）。 |
| C-16 | 指向真实模块 | **已修** | `python -m unittest tests.test_gitignore_lock_rule` 3 条 OK，`ModuleNotFoundError` 不复现；干净归档里该文件会因无 `.git` 失败（P2-8）。 |

---

## 2. 上一轮 p1 的核对表

| 上一轮 | 状态 | 现在的事实 |
|---|---|---|
| c-P1-1 能力越界（T01/T04/T06/T07 四个文件） | 修了但有问题 | 四个文件都能被现有声明/规则放行（T04 靠规则③的 `plan` 属主，T06 靠 `forced`），但 T03 的 `tests/test_ledger_e2e.py` 仍 `E_SCOPE_DRIFT`（T03 的 `forced` 只覆盖 `tests/test_scope_reverse.py`）。 |
| c-P1-2 收据可执行 | 修了但有问题 | C-17 已是真实模块；`rev22-commits.txt` 仍只有 5 行（T01/T04/T05/T06/T07），T03 的 `b097631`/`cf6bf27` 仍不在表里；C-18 仍空转（P1-4）。 |
| c-P1-3 / D-17 | 已修（图） | `entrypoints[EP-03].created_by = T01`；`31d1d34` 仍被 `test_history_out_of_scope_is_still_named` 点名。正文 L25 的“T01 的 C-13 是能力表”仍是假话（P3）。 |
| c-P1-4 / D-18 | **已修** | 文件已改，测试真实可跑。 |
| c-P1-5 / D-16 | 修了但有问题 | `plan` 现在真持锁、真退 4；但 `tests.test_ledger_busy` 的 5 条入口用例全是 mock（1 条只查码），没有一条真实持锁子进程收据（P2-3）。 |
| c-P1-6 / D-15 | 已修（行为），收据旧 | 31/31、10 条映射、未知空集、`E_CAPABILITY` 都成立；C-14 仍跑 `tests.test_ledger_codes`，断言在 `tests.test_capability_table`（P2-3）。 |
| c-P1-7 / T06 `missing_ok` | 未修 | `tests/test_cli_exit.py:99` 仍 `.unlink(missing_ok=True)`；T06 D-03 仍说“改成先判存在再删”。裁定没要求本轮做，但合同与代码仍相反。 |
| c-P1-8 / T03 白名单 | 未修 | `tests/test_plan_segments.py:29` 仍有 `tests/test_ledger_e2e.py`；表旁仍只有通用注释，没有 T04 的属主/理由；`7ed3163` 只改了 snapshot 过滤 `.lock`。 |
| c-P1-9 / D6 编号 | **已修** | 缺陷表与机器块一致。 |
| c-P1-10 / T05 D-06 | **已修** | `detail` 字段、无变更行固定文案都在。 |
| d-P1-1 账本 seq39 改写 | **已修（前滚）** | `git diff --numstat f519827 HEAD -- ledger/current.jsonl` = **1 0**；seq39 仍是 `3510f825…`/rev22，seq40 是 `6cd4e3e7…`/rev23，`prev_hash` 接得上；`ledger verify --full` 0。 |
| d-P1-2 T03 自判 / C-18 | 修了但有问题 | `cf6bf27` 现在能被 `--task T03` 放行（`forced` 生效），但它仍不在 C-17 清单里；C-18 仍空转（P1-4）。 |
| d-P1-3 规则⑤语义 | 修了但有问题 | `writes` 确实挡住了 `src/**`、`tests/test_*.py`、`./`/反斜杠形式；但 `forced`、`modified` 纯删除、`writes` 认领 `ledger/current.jsonl` 都还能过（P1-3）。 |
| d-P1-4 新收据指旧测试 | 修了但有问题 | C-16 已修；C-14/C-07/C-05 仍指旧文件；新收紧断言在 `tests/test_declaration_tightening.py`，C-07 不跑它（P2-3）。 |
| d-P1-5 D-16 `plan` | 修了但有问题 | 行为已修；收据仍是 mock。 |
| d-P1-6 D-18 | **已修** | 同上。 |
| d-P1-7 合同与提交不一致 | 未修 | T03 D-02 的 e2e 改写、T04 白名单属主注释、T06 `missing_ok` 三件都还在。本轮裁定没要求，但合同仍写着没做的事。 |

---

## 3. 新的 p1（阻断）

### P1-1 ① 的“派生分类”不是裁定写的规则：同一 rev 的两条契约提交被当成合法，且 rev23 自己的任务提交被藏进 rev22

**位置**：`tests/test_contract_author.py:105-121`（`classify_segment`）、`:125-128`（测试）、`:24`；`dispatch/DRW-0001/T03/rev22-commits.txt`；`drawings/DRW-0001.md:42`（rev23 表把 ① 落到 `T03 D-05`）；T03 D-03/C-17/C-18（L2181-2182、L2386-2401）。

**现象**：
1. 裁定 ①c 要求“同一个 rev 至多一条，且时间上先于该 rev 的所有任务提交”。实现是“取同一 rev 段里**最新**的那条契约提交”，并把更早的称为“先被驳回、后来被改写覆盖的草稿”。这不是“至多一条”，这是把 rev22 的改写合法化。
2. 真实历史就是反例：rev22 段里 `506ee42` 与 `e615eac` **两条** `is_contract_author == True`；`classify_segment(22)` 返回 `e615eac`、`reasons=[]`，测试 `test_rev22_segment_has_exactly_one_contract_author` 名字说 “exactly one”，实际证明的是“至少一条 + 取最新”。
3. ②c 的“先于任务提交”完全没检查：`classify_segment` 只看 `after = segment[segment.index(contract)+1:]`，不看 contract 之前的任务提交。按“两次注册之间”的自然分段，rev22 的五个任务提交（`87f6734`…`9621f38`）都在 `e615eac` **之前**，rev23 的 `7ed3163`/`816066b` 都在 `e7c3fc4` **之前**——两条 rev 都违反 ①c，分类器一条都报不出来。
4. 段定义本身让 ①c 变成同义反复：`revision_of(sha)` 取该提交里图纸的 `revision`。`7ed3163`/`816066b` 不改图纸，所以它们的 `revision_of` 是 **22**；rev23 段只剩 `e7c3fc4` 一条。`test_contract_author` 的 docstring 说“rev23 的段从 rev22 之后的第一个提交开始”，与事实相反（`f519827` 也是 rev22）。
5. 分类器没有被 C-17 使用：C-17 仍读 `rev22-commits.txt` 的手写 5 行；`b097631`/`cf6bf27` 仍不在表里；`classify_segment` 全仓只在它自己的测试里出现。裁定说“手写的排除清单作废”，清单没有作废，只是旁边多了一个不参与判定的测试。
6. 测试只覆盖 rev22，**没有一条**断言覆盖 rev23 的 `7ed3163`/`816066b`/`e7c3fc4`；而“把一个 rev 的施工提交算进上一个 rev”正是它最该抓的。

**依据**（隔离 clone，`tests` 在 `sys.path`）：

```
rev22 segment contracts: [('506ee42', (True, [])), ('e615eac', (True, []))]
classify_segment(22) -> ('e615eaca36eac0086141923a5a2952195a38956a', [])
revision_of('7ed3163') = 22, revision_of('816066b') = 22, revision_of('e7c3fc4') = 23
revision_segment(23) = ['e7c3fc4']    # 施工提交不在段里
grep classify_segment -> 只有 tests/test_contract_author.py:105/126
```

**建议修法**：
- 按裁定实现：段界用“上一次注册提交之后 → 本次注册提交”定义，不用“提交里图纸的 revision”；`len(contracts) == 1`，且 `index(contract) < index(第一条 src/ 或 tests/ 提交)`；任一不成立就按普通提交/拒绝，不取最新。
- 把 `506ee42` 与 `e615eac` 的同 rev 双契约判为违规（或明确写一条“注册被驳回后的 amend 通道”并从 ① 里排除，不能默认合法）。
- 把分类器接进 C-17：清单由分类器派生，或清单只登记“待判任务提交”，注册提交由分类器识别；把 `b097631`/`cf6bf27` 纳入判定。
- 给 T03 加真正的 D-05（现在 T03 只有 D-01..D-04），并新增一条 C；测试覆盖 rev23 自己的段。

**定性**：合同端（① 没按裁定落地）+ 收据端（分类器不参与 C-17）+ 施工端（rev23 的施工在注册之前）。

---

### P1-2 ③ 的 `created` 在注册态是死码；补丁态又违反 T05 的 `must_not`

**位置**：`src/codist/scope_drift.py`（e7c3fc4 的 `check()` 没有 `head_paths`；b786728 才加 `head_paths()` 并在 `check()` 传入）；`drawings/DRW-0001.md:1640-1644`（T05 D-07）、`:1672-1676`（X-05）、`:1679`（T05 must_not“不得读工作区的真实 git 状态”）、`:119`（“不比对真实 git 提交”）、`:159`。

**现象**：
1. 注册态跑 CLI：在 T03 的 `declarations` 里加 `created: [{"path": "docs/PROGRESS.md", "reason": "x"}]`，再判一个改 `docs/PROGRESS.md` 的 diff，**只报 `E_SCOPE_DRIFT`，没有 `E_SCOPE_DECL_INVALID`**。`_write_declarations` 的 HEAD 检查需要 `head_paths`，而 `judge(files, drawing, selected[0])` 没传，所以永远不生效。
2. `b786728` 补上了 `head_paths=head_paths(base)`，同样输入变成 `E_SCOPE_DECL_INVALID + E_SCOPE_DRIFT`。但 `head_paths()` 执行 `git ls-tree -r --name-only HEAD`，直接违反 T05 的 `must_not`、D-01 的“不读 git”、正文 L119/L159 的“只吃 diff、不读 git 状态”。裁定 ③ 要“HEAD 里不存在才有效”，本身就和这张图的“纯函数”承诺冲突；作者的处置是让实现越过合同，而不是改合同。
3. 补丁没有图纸/C/回执：`b786728` 只改 `src/codist/scope_drift.py` 和新增 `tests/test_declaration_tightening.py`，没有新增 C，没有更新 T05 D-07/X-05，也没有更新 r4 README。所以按注册态，③ 的 `created` 是死码；按补丁态，③ 的实现违反合同。两个状态都不合格。

**依据**：

```
# e7c3fc4 的 src
created docs/PROGRESS.md -> E_SCOPE_DRIFT docs/PROGRESS.md:1（无 E_SCOPE_DECL_INVALID）
# b786728 的 src
created docs/PROGRESS.md -> E_SCOPE_DECL_INVALID + E_SCOPE_DRIFT
```

**建议修法**：
- 二选一：①把 `created` 的判定交给“diff 的基线（父提交）路径集合”，而不是当前 HEAD；入口显式传 `--head`/`--base`，不要让库函数偷偷跑 git；②如果坚持 HEAD，就在图纸里改掉 T05 `must_not`/D-01/L119/L159，并把“读 git”写成新合同条款，同时给 `scope_drift` 加一条“非 git 根时是拒绝还是跳过”的明确断言。
- 给 T05 加 C 与 X 的落点：`tests/test_declaration_tightening.py` 必须被某个 C 跑到，且测试要覆盖 `check()` 入口，不要只测 `judge()`。
- 非 git 根当前静默跳过（`head_paths` 返回 `None`），裁定 ③ 的“否则报错”在归档/浅 clone 里不成立；要么报 `E_SCOPE_DECL_INVALID`，要么在合同里明说这是降级。

**定性**：实现端 + 合同端（注册态死码、补丁态违约束）。

---

### P1-3 ③ 的收紧仍有三个后门：`forced` 可认领 `src/**`、`modified` 可纯删除 `src/**`、`writes` 可认领账本

**位置**：`src/codist/scope_drift.py:267-279`（`WRITES_FORBIDDEN` 只套 `writes`）、`:322-340`（`forced` 只查 reason/forbidden）、`:413-426`（`_judge_file` 的 `forced` 先于模块判定）、`:449-459`（`modified` 只看 `+` 行）、`:202-204`（`forbidden` 只有 `.git/**`、`prd/**`、`drawings/**`）。

**现象**（`judge` 直接判，隔离 clone，b786728 与 e7c3fc4 结果相同）：

| 声明 + diff | 结果 |
|---|---|
| `forced: [{"path":"src/codist/ledger_store.py","reason":"x"}]` + 改该文件 | **PASS** |
| `forced: [{"path":"tests/test_plan_segments.py","reason":"x"}]` + 改该文件 | **PASS** |
| `forced: [{"path":"src/codist/ledger.py","reason":"x"}]` + 改该文件 | **PASS** |
| `modified: [{"path":"src/codist/ledger_store.py","reason":"x"}]` + 纯删除两行 | **PASS** |
| `writes: ["ledger/current.jsonl"]` + 改账本 | **PASS** |
| `writes: ["SRC/codist/x.py"]` + 改 `SRC/...` | **PASS**（大小写绕过） |
| `writes: ["tests/sub/test_ledger.py"]` + 改该嵌套测试 | **PASS**（不命中 `^tests/test_[^/]+\.py$`） |

`forced` 的 reason 只要求非空，不套 `_writes_violation`；`_judge_file` 在 `forced` 命中时直接 `return None`，所以它可以把 `src/**`、任何测试、甚至 `ledger/current.jsonl` 整文件认领。`modified` 只检查 `+` 行是否落在 `codist-drawing` 围栏内，纯删除没有 `+` 行，于是“只许改机器块里的目标字段”变成“可以删任何文件的任何行”。`writes` 对 `ledger/current.jsonl` 也放行——这是 M1 的真值，账本本身没有 `forbidden`，也没有专门的“只有校验器能写”的规则。另：`drawings/**` 被 forbidden，而唯一带 `codist-drawing` 围栏的 `.md` 就在 `drawings/**`，所以 `modified` 在本图**没有任何合法目标**；它唯一能过的是纯删除。

**建议修法**：
- `forced` 也要过 `_writes_violation`，并明确只许“既非模块 path_prefix、也非 `src/**`/`tests/test_*.py`”的路径；最好直接删掉 `forced`，按裁定①的“改掉那 5 行”处理 `cf6bf27`。
- `modified` 至少要求 `-` 行也只落在围栏内，并真正校验目标字段（例如只允许 `confirmation.at`/`drawing_hash` 这类白名单字段）；如果做不到，从五类声明里删掉它。
- 在 `forbidden` 或单独的 `NO_TASK_WRITE` 里加 `ledger/**`（以及 `reqdiscuss/**`，裁定 §1 说你没有写权）；`writes`/`forced` 命中就报 `E_SCOPE_DECL_INVALID`。
- 把路径大小写归一（`casefold`）或明确“路径区分大小写”，并给嵌套 tests 一个规则。

**定性**：实现端；③ 的边界没有真正建立。

---

### P1-4 C-18 仍是空断言；T03 自己的两个提交仍不在收据里

**位置**：`dispatch/DRW-0001/T03/rev22-commits.txt:8-12`；`tests/test_scope_reverse.py:75-81`；T03 X-09（L2241-2245）、C-17/C-18（L2386-2401）；r4 README §3 的 C-17/C-18 行。

**现象**：
1. `entries()` 只有 5 行，task 分别是 T01/T04/T05/T06/T07，**没有 T03**。`test_listed_commits_do_not_touch_other_owners_files` 只对 `task == "T03"` 的行生效，循环 0 次，恒过。C-18 与 C-17 指向同一个 `tests.test_scope_reverse`，C-18 的 X-09“T03 的提交 diff 不含 `tests/test_cli_exit.py` 与 `tests/test_plan_segments.py`”没有任何证据。
2. `b097631`（新建 `tests/test_scope_reverse.py` + `rev22-commits.txt`）与 `cf6bf27`（改 `tests/test_scope_reverse.py`）仍不在清单；`cf6bf27` 现在能被 `--task T03` 放行，是因为 T03 的 `forced` 声明，不是因为它进了 C-17。裁定 ① 说“rev23 用 writes 认领它，或改掉那 5 行”；实际用了新加的 `forced`，而 `writes` 在同一份裁定 ③ 里又禁止认领 `tests/test_<模块>.py`——作者用第六类声明绕开了这个矛盾，但没有把 `cf6bf27` 纳入任何收据。
3. C-17/C-18 共用一条命令，r4 README 自己把它记成债务（§6），但没有说 C-18 是空断言。判据 1 的“每条 C 有且只有一条可复跑收据”在字面上每条 C 都有一条命令，问题不在“共用”，在于**这条命令对 C-18 什么都没证明**。

**依据**：

```
entries() -> [('87f6734','T01'),('64da722','T04'),('1380af4','T05'),('53d2188','T06'),('9621f38','T07')]
tasks in list -> ['T01','T04','T05','T06','T07']    # 无 T03
for sha, task in entries(): if task == "T03" -> 0 iterations
git show --name-only cf6bf27 -> tests/test_scope_reverse.py
python -m codist.scope_drift check --diff cf6bf27.diff --task T03 -> 0（靠 forced）
```

**建议修法**：
- 把 `b097631`、`cf6bf27`（以及 `e7c3fc4` 的注册动作单独处理）纳入 C-17 的判定；如果 T03 的提交要排除，逐条写理由并删掉 C-18 里“T03 的提交”这句。
- C-18 至少加 `assert any(task == "T03" for _, task in entries())`，并把检查改成“T03 不得改任何非自己声明的路径”，不要只查两个文件名。
- 把 C-18 拆成独立测试模块，或在 C 表里明确它由哪条测试方法证明；不要用同一个模块名冒充两条收据。

**定性**：收据端 + 合同端；裁定 ① 的“自判”仍未覆盖 T03 自己。

---

### P1-5 两个新收据在合同里没有落点；判据 1 的 C 表漏掉了本轮的核心证据

**位置**：`tests/test_contract_author.py`、`tests/test_revision_rewritten.py`、`tests/test_declaration_tightening.py`；`drawings/DRW-0001.md:40-46`（rev23 表引 `T03 D-05`/`T03 D-06`）、T03 deliverables（L2165-2189，只有 D-01..D-04）；r4 README §3（L29-40，8 行 C 表）。

**现象**：
1. 图纸 rev23 表把 ① 落到 `T03 D-05`、把 ④ 落到 `T03 D-06`；T03 的 deliverables 只有 D-01、D-02、D-03、D-04。两个引用都是悬空的。r4 README 也重复了这两个编号。
2. `test_contract_author` 与 `test_revision_rewritten` 没有被任何 C 的 `cmd` 引用；`test_declaration_tightening` 也没有。全图 59 个 C，r4 表只有 8 行，且这 8 行里没有一条指向本轮新加的三个测试模块。
3. 表里的旧收据也不对：C-14 `tests.test_ledger_codes` 不含 X-08 的 31/31（在 `tests.test_capability_table`）；C-15 的 5 条入口用例全是 mock（1 条只查码），没有“真实持锁”的证据；C-07 `tests.test_scope_drift` 不含 X-05 的新收紧断言（在 `tests.test_declaration_tightening`）。
4. 判据 1 要求“每条 C-xx 有且只有一条可复跑的收据”。本轮新增的证据没有 C，等于没有收据；C-18 有 C 但空转（P1-4）。所以判据 1 在形式上“每个 C 都有命令”，在实质上不成立。

**依据**：

```
59 C steps in machine block; r4 README C table = 8 rows
grep "test_contract_author|test_revision_rewritten|test_declaration_tightening" in drawing steps -> 0
T03 deliverables -> ['D-01','D-02','D-03','D-04']
python -m unittest tests.test_ledger_codes -> 6 tests；tests.test_capability_table -> 6 tests
```

**建议修法**：
- 给 T03 加 D-05（派生分类）与 D-06（重号即拒），或者把这两件事挂到真实存在的 D-03/D-04 上；给 T05 的收紧指向 D-07 已有的 X-05。
- 新增 C-19/C-20（或 C-17 的子步）分别跑 `tests.test_contract_author` 与 `tests.test_revision_rewritten`；把 T05 C-07 改成同时跑 `tests.test_scope_drift` 与 `tests.test_declaration_tightening`；把 C-14 指到 `tests.test_capability_table`；给 C-15 加真实持锁子进程。
- r4 的 C 表覆盖全部 C，或明确“只列本轮动过的 C”并说明其余 C 的收据在哪；不要用 8 行表宣称“每条 C 都有收据”。

**定性**：合同端 + 收据端；M1 的“实现、检查、收据”三缺一。

---

### P1-6 新收据绕过了仓库自己的 `current.jsonl` 访问白名单

**位置**：`tests/test_plan_segments.py:191-201`（扫描 `src/**`、`tests/**` 里的 `current.jsonl` 字面量，未在 `DIRECT_ACCESS_ALLOWLIST` 就失败）；`tests/test_revision_rewritten.py:35-37`；`tests/test_contract_author.py:24`。

**现象**：
- `test_revision_rewritten.events()` 直接 `path.read_text()` 读 `ledger/current.jsonl` 来数事件，这正是 `test_current_segment_references_have_explicit_repository_allowlist` 要拦的“未登记的 current.jsonl 代码引用”；它不在 `DIRECT_ACCESS_ALLOWLIST` 里。
- 为了不被扫描到，两个新测试把字面量拼成 `"cur" + "rent.jsonl"`（`test_revision_rewritten.py:36`、`test_contract_author.py:24`），并在注释里写“不是直读，只是路径常量”。`test_revision_rewritten` 那处**确实是直读**（`read_text`），注释是假的；`test_contract_author` 那处是常量，但同样是在绕扫描器。
- 这是本轮新引入的“自豁免”：已有门禁要求新增直读要么进白名单并写属主/理由，要么改用 `Ledger.events()`；新测试选择了第三种——改字符串。`test_plan_segments.py` 仍然全绿，因为扫描器只看字面量。

**依据**：

```
tests/test_plan_segments.py:199: if "current.jsonl" in line ...
tests/test_revision_rewritten.py:36: path = self.root / "ledger" / ("cur" + "rent.jsonl")
tests/test_revision_rewritten.py:37: return sum(1 for line in path.read_text(...))
ALLOWLIST 不含 test_revision_rewritten.py
```

**建议修法**：
- `test_revision_rewritten` 用 `len(Ledger(self.root).events())` 等读取面，或把该文件加进 `DIRECT_ACCESS_ALLOWLIST` 并写清属主/理由（按 T04 D-05 的机制）。
- `test_contract_author` 的路径常量用 `ledger_store`/`ledger_core` 导出的常量，或加白名单；不要用拼接躲扫描。
- 扫描器可以补一条“禁止 `"cur" + "rent"` 这类拼接”的负例，否则这类绕过会重复。

**定性**：收据端；新证据绕过了已有的检查。

---

### P1-7 评审对象在评审期间前进：`e7c3fc4` 注册后 71 秒又提交 `b786728`，回执/代码/HEAD 三份不一致

**位置**：`git log`；`dispatch/DRW-0001/T03/r4/README.md:57`（440 tests）；`b786728`（446 tests，新增 6 条）；r4 回执未更新。

**现象**：
- `e7c3fc4` 13:32:41 注册；`b786728` 13:33:52 改 `scope_drift.check` 并新增 `tests/test_declaration_tightening.py`。注册态 440 tests，当前 HEAD 446 tests；r4 README 仍写 440，且没有提到 `b786728` 或新测试。
- 本评审开始时（13:33 左右）工作区还是脏的（`M src/codist/scope_drift.py`、`?? tests/test_declaration_tightening.py`），随后才提交。评审拿到的不是一棵冻结的树。
- 用户给的机械检查 `git diff HEAD~3 -- .gitignore` 在 `e7c3fc4` 时能看到删除，在 `b786728` 时 `HEAD~3` 已变成 `7ed3163`（已含删除）而输出为空；同行评审如果用这条命令，会得到相反的结论。正确的对照是 `git diff f519827 HEAD -- .gitignore`。
- 这不是“多提交一条修复”那么简单：`b786728` 修的正是 P1-2 的 `head_paths`，而它没有改图纸/C/回执。要么它属于 rev23（那就该更新合同并重新登记），要么它不属于（那就不该在注册后写进同一棵树）。

**依据**：

```
e7c3fc4 2026-10-23T13:32:41+08:00 rev23: register DRW-0001 rev23 (seq 40) ...
b786728 2026-10-23T13:33:52+08:00 rev23: wire head_paths ...
e7c3fc4: Ran 440 tests, OK
b786728: Ran 446 tests, OK
r4 README: "Ran 440 tests, OK"
```

**建议修法**：
- 注册后冻结；要修就升 rev24（或走明确的 amend 通道）并重新登记、更新 C 表/r4 回执；不要在同一个 rev 的注册提交之后继续提交实现。
- 评审入口固定一个 SHA（并在回执里写这个 SHA），机械检查用显式 SHA，不用 `HEAD~3`。
- 如果 `b786728` 保留，r4 回执必须补上它、446 tests、新 C，并说明它为什么在注册之后。

**定性**：流程/收据；评审对象不固定。

---

## 4. p2（该改，不单独阻断）

### P2-1 `confirmation.at` 不是“本稿实际写盘的时刻”，且晚于账本事件与注册提交

`confirmation.at = 2026-10-23T05:40:00.000Z`；`ledger/current.jsonl` seq40 的 `at = 05:25:14.061Z`；注册提交 `e7c3fc4` 的提交时间是 `13:32:41+08` = `05:32:41Z`；`drawings/DRW-0001.md` 的 mtime 是 `13:28:52+08` = `05:28:52Z`。签名时间晚于被签的内容、晚于校验事件、晚于包含它的提交——不可能是“实际写盘时刻”。正文 L150 仍写“`confirmation.at` 更新为本稿实际写盘的时刻”，是假话。建议按真实重签时间写（必须 ≤ 事件时间），或明确写“这是登记后的补签时间”并解释顺序；不要重复 rev13 的教训。

### P2-2 X-10/C-16 的 `rotate` 收据不存在；“两种处置”是过期文案

`tests/test_gitignore_lock_rule.py` 的 `test_rotate_leaves_no_untracked_lock` **从不跑 `rotate`**：它只造 `.lock` 文件、跑 `git check-ignore`，然后在对照组里改 `.gitignore`。模块 docstring 说“在临时副本里跑一次 rotate --force”，是假的。X-10（L972-976）仍写“在干净副本跑 rotate 不产生未跟踪锁文件……两种处置都有实测输出”，而 rev23 只做了一种处置（撤第 6 行）。D-18 的核心（文件 + check-ignore + 对照组）成立，但 X-10 的断言没有被 C-16 证明。建议要么在临时副本里真跑一次 `rotate` 并断言 `git status --porcelain`，要么把 X-10 改成“check-ignore + 对照组”，删掉 rotate/两种处置。

### P2-3 C-14 / C-15 / C-07 的收据仍不覆盖对应的 X

- X-08 → C-14 = `tests.test_ledger_codes`（6 条，只查码表与 `system.recovered`）；31/31、10 条映射、未知空集、`E_CAPABILITY` 在 `tests.test_capability_table`（6 条）。
- X-09 → C-15 = `tests.test_ledger_busy`（1 条查码 + 5 条 `mock.patch` 入口用例）；我实测真实持锁下 `plan --check` rc 4、`drawing check` rc 4，但合同没有这条收据。
- T05 X-05 → C-07 = `tests.test_scope_drift`（30 条，不含收紧断言）；收紧断言在 `tests.test_declaration_tightening`（6 条），C-07 不跑它。

建议把 C-14 指到 `tests.test_capability_table`、C-15 加真实持锁子进程、C-07 同时跑两个模块；这是上一轮 p2-2 的重复。

### P2-4 `head_paths` 用的是当前 HEAD，不是 diff 的基线；非 git 根静默跳过

`head_paths(root)` 跑 `git ls-tree HEAD`。`scope_drift check` 的典型用途是判**历史提交**的 diff（C-17）；一个在该提交里新建、但现在 HEAD 里已存在的路径，会被误判为“created 认领了既有文件”。另外非 git 根（干净归档、浅 clone、CI 的 artifact）返回 `None`，`created` 校验静默关闭。裁定 ③ 的“否则报错”在非 git 根里不成立。建议由调用方传“diff 的父提交路径集合”或 `--base`；非 git 根要么拒绝，要么在合同里写明降级。

### P2-5 `_SCOPE_ROOT` 是模块级可变状态；并发判定会读到别的目录

`scope_drift.check()` 在入口写 `_SCOPE_ROOT[0] = base`，`_inside_machine_block()` 通过 `root_of_drawing()` 读它；`judge()` 被直接调用时（测试、未来的服务）不会设置它，默认 `Path(".")`。同一进程里并发调用两次 `check()`（不同 root）时，`modified` 的围栏判定可能读到另一个 root 的文件。当前仓库只有 CLI（每进程一次）和串行测试，所以没有观测到失败；但这是 R18 的隐患。建议把 root 作为显式参数传进 `judge`/`_judge_file`，不要用全局。另：`_inside_machine_block` 的 docstring 说“文件不存在时按围栏内处理”，代码实际 `return False`；`start` 变量未使用。`tests/test_declaration_tightening.py` 依赖 cwd 才能读到 `drawings/DRW-0001.md`，换目录跑会变。

### P2-6 `test_revision_rewritten` 不能区分两条 `E_REVISION_REWRITTEN`，也不能证明“不写事件/不改 registry”是专门保证

改标题后输出：

```
E_REVISION_REWRITTEN /revision: DRW-0001 rev23 已存在且 drawing_hash 不同...
E_REVISION_REWRITTEN /revision: 账本已有 DRW-0001 rev23 且 drawing_hash 不同...
E_CONFIRMATION_STALE /confirmation/drawing_hash: ...
```

一条来自 `drawing_schema.check_revision`（registry），一条来自 `drawing._check_ledger_revision`（账本）。把 `_check_ledger_revision` 整个打掉后，`tests.test_revision_rewritten` **仍然通过**（我实测），所以它证明不了账本那条。`E_CONFIRMATION_STALE` 是改标题的副作用，不是“重号”的证据。事件数/registry 的断言（L54-55）是对的，但因为任何校验失败都会在 `_commit` 之前返回，它们没有区分“重号拒绝”与“别的拒绝”。建议：构造一个 registry 里没有 rev、账本里有的夹具来单独证账本路径；或者反过来；断言 findings 的集合/路径，不要只 `assertIn`。

### P2-7 `forced` 不在正文的规则表里，也没有测试；README 的“第五类”数错了

正文 L108-116 的规则表写“五类显式声明”（writes/created/materialized/generated/modified），没有 `forced`；L155 才补一句“另加 forced”。T05 D-07 也写“另增 forced”。实现里 `forced` 是第六类，而且是权限最大的一类。`tests/test_scope_drift.py` 与 `tests/test_declaration_tightening.py` 都没有 `forced` 用例。r4 README §6 说“`forced` 是新加的第五类声明”，也数错。建议把 `forced` 写进规则表、给测试、并在 D-07 的 X-05 里加断言；如果按裁定不该有第六类，就删掉它，改用裁定①的“改掉那 5 行”。

### P2-8 干净归档/浅 clone 跑不全：新测试依赖 `.git`

`git archive HEAD`（无 `.git`）跑全量：**440 tests, 10 failures, skipped=4**。`tests.test_contract_author` 直接 `raise AssertionError("fatal: not a git repository")`；`tests.test_gitignore_lock_rule` 的 `git check-ignore` 退出 128。上一轮 clean archive 还是 433 OK（4 skip）。这不是裁定要求的，但 M1 的“整轮可离线跑通”和评审流程都常用归档/浅 clone。建议给这些测试加 `git rev-parse --git-dir` 的 `skipTest`（像 `test_scope_reverse` 那样），或明确“这几条只能在带历史的 clone 里跑”。

### P2-9 `writes`/`forced` 还能认领 `reqdiscuss/**`

裁定 §1 明说“你没有 `reqdiscuss/**` 的写权”，`forbidden` 仍只有 `.git/**`、`prd/**`、`drawings/**`。`writes: ["reqdiscuss/codist/..."]` 或 `forced` 同一路径都会 PASS。建议把 `reqdiscuss/**` 加进 `forbidden`/`NO_TASK_WRITE`；至少让 `writes` 的“无模块 authority”排除需求记录。

### P2-10 `test_contract_author` 不校验账本事件，也不覆盖 rev23 的施工提交

`is_contract_author` 只比对提交里的图纸 block、`confirmation.drawing_hash` 与 `drawings/REGISTRY.json`；它不读该提交的 `ledger/current.jsonl`，所以裁定 ①b 的“该提交之后 `drawing check` = 0”没有被证明（手工改 registry/图纸、不写事件的提交也能被算成契约作者）。测试只跑 rev22；rev23 的 `7ed3163`/`816066b` 不在任何断言里。建议把“该提交的账本里 rev/hash 与 registry 一致”加进 `is_contract_author`，并加 rev23 的用例。

### P2-11 r4 回执的 440 tests、`HEAD~3` 与“两个测试文件”都已过期

- 440 是 `e7c3fc4` 的数；当前 HEAD 446。
- `git diff HEAD~3 -- .gitignore` 在 `b786728` 为空；用 `f519827` 才是本轮基线。
- §6 说“rev22 用 `writes` 认领的两个测试文件改走 `forced`”：rev22 的 `writes` 是 T04 `test_plan_segments.py`、T06 `test_cli_exit.py`；rev23 里 T04 没有 `forced`（靠规则③的 `plan` 属主放行），只有 T06 用了 `forced`，T03 是新增的 `forced`。实际是“一个改走 forced + 新增一个”，不是“两个”。
- §2 的 `①②③④⑤` 编号与裁定 §2 的 `①②③` 不对应（把 ① 自判写成“①②”，把 ② plan 写成“③”，把 ③ writes 写成“④”，把 ④ 重号写成“⑤”）；§2 标题“五件事”下面是 6 行。

建议在收口前统一一次编号/数字，并用注册 SHA 重跑一遍表。

---

## 5. p3（可议/不急）

1. `writes: ["SRC/codist/x.py"]` 能绕过 `^src/`（大小写）。真实 `git show` 在 Windows 上通常给出索引里的 `src/`，但工具判的是手写 diff，建议 `casefold()` 或明确大小写语义。
2. `writes: ["tests/sub/test_ledger.py"]` 不命中 `^tests/test_[^/]+\.py$`；嵌套测试不在规则③的属主判定里，也没有自己的规则。
3. 正文 L86 仍说 T03“13 步”，机器块是 16 步；L25 仍说“T01 的 C-13 是能力表”，T01 的 steps 里没有 C-13。
4. 正文 L139/L140 两条 `.gitignore` 边界几乎重复（都说“只留一行”），可以合并。
5. `T01 X-09` 写“prd / drawing / milestones / plan”，`prd check` 真实持锁退 0，只有 `prd register` 退 4；建议写成 `prd register`。
6. `test_gitignore_lock_rule` 的测试名 `test_rotate_leaves_no_untracked_lock` 与实现不符（不跑 rotate）。
7. `_inside_machine_block` 的 docstring 说“文件不存在时按围栏内处理”，代码返回 False；`start` 未用；`root_of_drawing()` 的名字与 `_SCOPE_ROOT` 的全局语义不一致。
8. `test_declaration_tightening` 只调 `judge()`，不调 `check()`，所以 P1-2 的 CLI 接线没有被测；它依赖 cwd 读 `drawings/DRW-0001.md`。
9. `test_contract_author` 的 `history()` 每次 `git rev-list HEAD` + 每提交 3 次 `git show`，在长历史上会变慢；可以先取一次 `rev-list` 和块/registry 缓存。
10. `confirmation.at` 的 `05:40:00.000Z` 是整分钟，像是手填的；建议用实际时间（带毫秒）并由工具写入。

---

## 6. 确认项（查过且成立）

- `drawing.validated rev23` 是**追加**：`git diff --numstat f519827 HEAD -- ledger/current.jsonl` = `1 0`；seq39 仍是 `3510f825…`/rev22，seq40 是 `6cd4e3e7…`/rev23，`prev_hash` 接 seq39；`ledger verify --full` 0。seq39 在 `f519827..HEAD` 没有被再次改写。
- 图纸 `revision=23`、`drawing_hash=78e5f8fe…` 与 `confirmation.drawing_hash`、`drawings/REGISTRY.json` 的 rev23 条目、`drawings/DRW-0001.rev23.json` 一致；`drawing check` full/list 都 0。
- `.gitignore` 已撤 `ledger/*.lock`；`git check-ignore -v --no-index` 对 `ledger/.lock`、`tests/fixtures/replay/ledger/.lock`、`tests/fixtures/no-ledger/ledger/.lock` 都命中 `**/ledger/*.lock`；`tests.test_gitignore_lock_rule` 3 条 OK，对照组是真的会失败。
- `C-16` 指向的 `tests.test_gitignore_lock_rule` 存在并可跑，`ModuleNotFoundError` 不复现。
- `plan` 真实持锁下 `--check` **rc 4**，首行 `E_LEDGER_BUSY`；`drawing check` 同样 rc 4；没有死锁（`load_events` 不拿锁；同进程二次 `locked()` 会直接 `LedgerBusy`，所以如果有人再嵌一层会立刻报错而不是挂住）。`ledger/` 目录不存在时 `plan` 退 3 且**不创建**目录；`Ledger(root).locked()` 本身仍会 `mkdir` 并造 `.lock`（这是 rev23 之前就有的行为，`ledger_store.py` 本轮没改）。
- `E_REVISION_REWRITTEN`：对 rev23 改标题的 full 校验 rc 2，事件 40→40、registry 条目数不变；同时出现 schema 与 ledger 两条码（见 P2-6）。
- `writes` 收紧的正面：`./src/...`、`tests\test_...py`（反斜杠）都会被归一后挡住；`src/**`、`tests/test_<模块>*.py`、模块 `path_prefix` 通过 `writes` 认领会 `E_SCOPE_DECL_INVALID`。反面（`forced`、`modified` 纯删除、账本、大小写）见 P1-3。
- `forced`/`modified` 的 reason 现在要求 `strip()` 后非空；空串会报 `E_SCOPE_DECL_INVALID`。
- 四组反证的结果可复现：#2 摘 REQ-55 → rc 2，`E_TRACE_OUT_OF_SCOPE` + `E_TRACE_REQ_UNCOVERED` + `E_REVISION_REWRITTEN`；#3 改 C-06 `expect_exit` → rc 2，仅 `E_REVISION_REWRITTEN`（且回执 §6 诚实记了“判不了期望值写错”）；#4 改 rev23 标题 → rc 2，`E_CONFIRMATION_STALE` + `E_REVISION_REWRITTEN`，事件 40→40。#1 也 rc 2，但**不是** AC 命令校验：`--bogus` 只是改了 PRD 内容哈希，触发 `E_REVISION_REWRITTEN` + `E_CONFIRMATION_STALE`；`E_AC_UNREACHABLE` 是原本就有的 warn（只查模块文件是否存在，不查 flag）。回执没有像 #3 那样说明这一点（见 P3/建议）。
- 上一轮的账本改写（d-P1-1）已由 rev23 的前滚修复；这是本轮最干净的一条。
- 评审只读：仓库内未改图纸、PRD、代码、账本、`reqdiscuss/**`；所有临时动作在 `%TEMP%` 的 clone/副本里。

---

## 7. 最小可收路径（按顺序）

1. **先冻结**：停在一个明确的 SHA；如果 `b786728` 属于 rev23，就更新图纸/C/r4 回执并说明它为什么在注册之后，或者升 rev24 重新登记；不要再往同一棵树追加实现。
2. **修 ①**：段界改成“两次注册之间”；强制“恰好一条契约提交且先于所有任务提交”；把 `506ee42`/`e615eac` 的同 rev 双契约判违规；把分类器接进 C-17，纳入 `b097631`/`cf6bf27`。
3. **修 ③**：`created` 用 diff 基线而不是当前 HEAD（或改合同允许读 HEAD）；`forced` 删掉或加边界；`modified` 校验纯删除；`ledger/**`、`reqdiscuss/**` 进禁区；把 `tests.test_declaration_tightening` 接进 C-07 并覆盖 `check()`。
4. **补收据**：给 `test_contract_author`/`test_revision_rewritten` 真正的 D-05/D-06 与 C；C-14→`test_capability_table`；C-15 加真实持锁；C-18 加 `any(task=="T03")` 并拆模块；`test_revision_rewritten` 用 `Ledger.events()` 或加白名单。
5. **修事实**：`confirmation.at` 用真实时间；X-10 要么真跑 rotate 要么删掉；r4 的 440/`HEAD~3`/“两个测试文件”/编号统一。

**再结论：不能收。** 不是因为测试不绿（440/446 都是绿的），而是因为：①的派生分类实际在给同 rev 双契约背书；③的 `created` 在注册态是死码、补丁态又违反合同，`forced`/`modified`/账本还是后门；C-18 仍空转，本轮三个新收据没有 C/没有 D 落点；`confirmation.at` 与注册顺序不实；评审对象还在评审期间前进。
