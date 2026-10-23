# DRW-0001 rev22 独立评审（independent-a）

**结论：不能收。** 不是"再补几条就可以派工"的稿：本轮新增的冒烟 C-14 与五项缺陷合同互相打架，按图纸字面施工会有 4 个任务在自己要改的文件上被 `scope_drift` 判越界；D-17/D-18 的处置与仓库事实相反；D-15/D-16 的收据无法证明它们声称的东西。下面每条都给位置、现象、实测依据与修法。

- 评审对象：`drawings/DRW-0001.md` rev22（机器块 `drawing_hash=e81209c1…`，账本 `ledger/current.jsonl` seq 39 `drawing.validated`）。
- 评审方式：只读仓库 + 临时副本/临时目录实测；未改图纸、PRD、代码、账本。
- 基线：`PYTHONPATH=src`；`python -m codist.drawing check drawings/DRW-0001.md` → `pass`（0）；`--stage list` → `pass`（0）；`python -m unittest discover -s tests -t .` → `Ran 400 tests ... OK`（0）。

## 0. 机械基线与题目里那条跑不起来的检查

| 命令 | 实测 |
|---|---|
| `python -m codist.drawing check drawings/DRW-0001.md` / `--stage list` | `pass`，退出 0 |
| `python -m unittest discover -s tests -t .` | `Ran 400 tests in 6.052s / OK`，退出 0 |
| `python -m codist.scope_drift check`（题面第 9 条原样） | 退出 3：`scope_drift: 参数/输入错误：参数缺失或无效；用 --help 查看用法`。该工具没有"自检当前仓库"的入口，必须给 `--diff/--drawing/--task` |
| `python -m codist.ledger recover --root <replay 临时副本>` / `python -m codist.ledger` | 0 / 3（`E_USAGE`）——C-13 的两条命令本身可跑，只是图纸没给 C-13 |
| `python -m codist.scope_drift check --diff "<提交的 diff>" --drawing ... --task T0x`（C-17 原样） | 退出 3：`--diff 文件无法按 UTF-8 读取`；不是 0 |

---

## p1（阻断）

### P1-1 C-14 判不了 rev22 自己要改的文件：4 个任务的施工提交必被判越界

- **位置**：`T01 D-18`（.gitignore）、`T06 D-03`（tests/test_cli_exit.py）、`T03 D-02`（tests/test_ledger_e2e.py）、`T07 D-05`（docs/DSH-BRIDGE.md）；对应图纸 §越界判定规则②③④、C-14（T03 D-03 / step 15）。
- **现象**：这四处都是"修改既有文件"，但都不在 `authority_of` 的模块路径里、不是 `tests/test_<模块>*.py`、也不是 import 行。`scope_drift` 对每一个都返回 `E_SCOPE_DRIFT`（退出 2）。也就是说：任务按合同改完，再跑 C-14 判自己的提交，必然红。
- **依据**（真跑，临时 diff + `--root` 临时目录，不碰仓库）：
  ```
  T01 改 .gitignore               -> E_SCOPE_DRIFT .gitignore:7  exit=2
  T06 改 tests/test_cli_exit.py   -> E_SCOPE_DRIFT tests/test_cli_exit.py:99  exit=2
  T07 改 docs/DSH-BRIDGE.md       -> E_SCOPE_DRIFT docs/DSH-BRIDGE.md:33  exit=2
  T03 改 tests/test_ledger_e2e.py -> E_SCOPE_DRIFT tests/test_ledger_e2e.py:57  exit=2
  ```
  结构上也能解释：
  - `T01 authority_of`（L1150-1160）没有 `.gitignore` 对应的模块；`.gitignore` 不是 new file（规则①不救）。
  - `T06 authority_of` 只有 `drawing#main`/`milestones#main`（L1856-1858）；`_test_owner("tests/test_cli_exit.py")` 找不到模块前缀，规则③不认。
  - `T03 authority_of: []`（L2330），是 integration；`tests/test_ledger_e2e.py` 的前缀属主是 `ledger`，不在空集里，规则③不认。
  - `T07 authority_of` 只有 dsh_bridge 四个符号（L2016-2020）；`docs/**` 不是模块、不是测试、不是 forbidden，规则②③④都不认。
- **建议修法**：先扩"可声明文件"的表达能力，再让 C-14 跑。最小改法是给 `declarations` 增加一个受限的文件级声明（例如 `writes`，只允许非 forbidden 的仓库相对路径，且必须说明为什么不能落进模块），把 `.gitignore`、`docs/DSH-BRIDGE.md`、`tests/test_cli_exit.py`、`tests/test_ledger_e2e.py` 分别落到 T01/T07/T06/T03；或者把 docs/.gitignore 的改动拆到能认领它的任务，并给 integration 任务一条"自己的 e2e 测试文件"例外。不能只在 C-14 里加 `|| true`——那正好违反 T03 的 `must_not`。
- **定性**：图纸端（scope 规则与声明模型）；C-14 的施工端也会直接红。

### P1-2 C-14/C-17 收据不可执行：占位符、`git show` 解析不了、编号自己打架

- **位置**：T03 D-03（L2078-2081）、T03 step 15（L2267-2273）、T03 X-08（L2128-2131）、T01 step 14 的 C-14（L1075-1082）。
- **现象**：
  1. `--diff <提交的 diff>`、`--task <T0x>` 是占位符；按字面跑退出 3（见 §0）。
  2. 合同说"diff 由 git show 产出"，但 `scope_drift.parse_diff` 要求文本第一行是 `diff --git`；`git show <sha>` 默认先输出 `commit ...`，直接 `parse_diff` 抛 `ValueError: 需要以 diff --git 开始的 unified diff`。必须 `git show --format= <sha>` 或 `git diff <sha>^ <sha>`。
  3. T03 的 D-03 名字写"（C-14）"、step 15 的 action 也写"C-14"，但 run.id 是 `C-17`；`expected` 里没有任何 X 绑定 C-17（X-08 绑的是 C-16）。
  4. T01 自己也有一个 C-14（L1079，`tests.test_ledger_codes`）。"任务内唯一"可以说 T01 的 C-14 与 T03 的 C-14 不冲突，但 T03 的 C-14 实际不存在，两个名字都指向不同收据；题目/简报 `M1-CLOSE-BRIEF.md` §2 还明确说"新增 C-14"。
- **依据**：
  ```
  python -m codist.scope_drift check --diff "<提交的 diff>" ...  -> exit 3
  git show 31d1d34 > show.diff; parse_diff(show.diff) -> ValueError 需要以 diff --git 开始
  git show --format= 31d1d34 > show2.diff; parse_diff -> parsed 9
  ```
  `drawing check` 不看 run.id 与 deliverable 名字是否一致，所以机器块仍 pass；这正是"退出码/校验 pass 不是证据"。
- **建议修法**：把 C-14 改成一条**有具体对象**的收据：给出提交列表（SHA 或 range）、每个提交对应的 task、`git show --format= <sha> > <临时文件>` 的取数命令、以及 `--diff <文件>` 的真实路径；把 T03 的收据 id 唯一化（C-17 或重新编号，并把 X 绑上去），T01 的 C-14 保留或改名避免与简报冲突。若无法固定提交（施工后才有 SHA），就写"由收口任务在提交后按 `git rev-list` 枚举，落 `dispatch/DRW-0001/T03/rev22-commits.txt`"这类可复核的产物，而不是占位符。
- **定性**：图纸端（收据形状与编号）。

### P1-3 D-17 没有落到机器块：EP-03 仍归 T02，T01 也没有 C-13

- **位置**：`architecture.entrypoints[EP-03].created_by`（L336-340，实际 L338 仍是 `"T02"`）；T01 D-17（L879-884）；T01 steps（L1066-1082，C-12 后直接 C-14，C-13 缺失）；T01 done_when.evidence（L1094-1110，也没有 C-13）。
- **现象**：D-17 的文字说"EP-03 的解析属主是 T01……rev22 改正图纸"，但机器块里 `created_by` 没改；T01 的 `authority_of` 本来就有 `ledger#main`，所以 D-17 在机器块里没有任何实际变化。简报要求的 C-13（`recover` 退出 0 + 裸 `ledger` 退出 3）也没有出现。更关键的是：rev21 的历史提交 `31d1d34` 确实改了 `ledger.py`，用 `--task T02` 反向判仍然是 `E_SCOPE_DRIFT`；改图纸文字不会改变历史提交的 diff。
- **依据**：
  ```
  git show 31d1d34 -- src/codist/ledger.py
    + recover = subcommands.add_parser("recover", ...)
    + elif args.command == "recover": ledger_store.recover(args.root)
  judge(T02, 31d1d34 的 diff) -> E_SCOPE_DRIFT src/codist/ledger.py
  ```
  机器块 `"created_by": "T02"` 在 L338；T01 的 run.id 序列是 C-11（L1060）→ C-12（L1070）→ C-14（L1079）→ C-15（L1088），没有 C-13。
- **建议修法**：把 EP-03 的 `created_by` 改成 `T01`（并保持 T02 只拥有 `ledger_store#recover`）；补 T01 的 C-13（`{python} -m codist.ledger recover --root tests/fixtures/replay` 退 0；裸 `ledger` 退 3），写进 steps 与 done_when.evidence。历史 T02 提交要单独交代：或在 C-14 的提交清单里注明"rev21 的 T02 提交按旧图判、本轮不作为 rev22 收据"，或走一次图纸修正记录（不能靠改一句散文把越界洗掉）。
- **定性**：图纸端。

### P1-4 D-18 方向反了：第 7 行是**覆盖者**，撤掉它会让 fixture 锁文件变脏；把依据写进 must_not 还会让图纸校验红

- **位置**：T01 D-18（L885-890）；`.gitignore` L6-7；T01 must_not（L948-954，已满 5 条）。
- **现象**：
  1. D-18 说"第 7 行 `**/ledger/*.lock` 与第 6 行 `ledger/*.lock` 语义上前者覆盖后者"——这句是对的；但紧接着"先撤掉第 7 行"是反的：第 7 行才是覆盖者，第 6 行只匹配根 `ledger/`。撤掉第 7 行后，`tests/fixtures/replay/ledger/.lock` 不再被忽略。
  2. 判据"跑一次全量 discover 加 git status"不充分：全量 discover 把 fixture 复制到临时目录，通常不会在仓库内生成 `tests/fixtures/replay/ledger/.lock`；而 T01 自己的 C-02（`rotate --force --root tests/fixtures/replay`）就会生成它。按"discover + status"很可能得到"树不脏"，从而错误地撤掉第 7 行。
  3. 若判定"树脏则保留并在本任务的 must_not 里记明"，T01 的 must_not 已经是 5 条（L949-953），`drawing_task.MAX_MUST_NOT=5`；加第 6 条机器块直接 `E_FIELD_OUT_OF_RANGE`。
- **依据**：
  ```
  移除第 7 行后：
    git check-ignore -v tests/fixtures/replay/ledger/.lock ledger/.lock
      .gitignore:6:ledger/*.lock  ledger/.lock
      （nested 无匹配）
    在临时克隆里跑 rotate --force --root tests/fixtures/replay：
      ?? tests/fixtures/replay/ledger/.lock
  改为移除第 6 行：
    git check-ignore -v ... -> .gitignore:6:**/ledger/*.lock 同时匹配 nested 与 root
    rotate 后 git status 只有 .gitignore 本身
  给 T01 加第 6 条 must_not 后跑 drawing_checks：
    E_FIELD_OUT_OF_RANGE /tasks/0/must_not must_not 最多 5 条
  ```
- **建议修法**：撤掉第 6 行（保留第 7 行），或两条都保留但说明为什么；把依据写进 §边界/环境前提的散文或 `known-gap`，不要塞进已满的 `must_not`。收据要变成可复核的命令：在临时克隆/专用 fixture 副本上跑一次 T01 的 C-02，然后 `git status --porcelain` 必须只含预期的 `.gitignore` 改动，且 `tests/fixtures/replay/ledger/.lock` 被忽略。不要只写"discover + git status"。
- **定性**：图纸端。

### P1-5 D-16 的"四个入口退出 4"不是事实；X-09 的收据也测不到它

- **位置**：T01 D-16（L873-878）、X-09（L941-946）、step 15 C-15（L1084-1091）；`src/codist/ledger.py` L33-42；`src/codist/plan.py` L50-57；`prd.py` L312-318 / `drawing.py` L272-279 / `milestones.py` L291-297。
- **现象**：
  - `prd`、`drawing`、`milestones` 有 `except LedgerBusy → return 4`；`ledger`（rotate/verify/recover）只有 `except LedgerError → return 2`，`plan` 也只有 `except LedgerError → return 2`。合同说"四个入口对 LedgerBusy 的退出码 4 不变"——无论"四个"指哪一组，至少 `ledger` 现在不是 4；若指 prd/drawing/milestones/plan，`plan` 也不是 4（且 `plan` 只读、根本不拿锁，LedgerBusy 不可达）。
  - 真跑 busy：`codist.ledger rotate --force` 返回 2 且首行 `E_SEGMENT_TAMPERED: 另一个写者正持有账本锁`；同一把锁下 `codist.drawing check` 返回 4。
  - X-09 的 run 是 `tests.test_ledger_split`；该文件没有一条 LedgerBusy 断言（我 grep 过，只有 code table / verify / rotate 等）。真正有 busy 用例的是 `tests.test_drawing_contract` 与 `tests.test_prd_checks`。
- **依据**：
  ```
  with Ledger(root).locked():
    python -m codist.ledger rotate --force --root <root>
      rc=2  stderr='E_SEGMENT_TAMPERED: 另一个写者正持有账本锁'
    python -m codist.drawing check drawings/DRW-0001.md --root <root>
      rc=4  stderr='codist.drawing: 账本被另一个写者持有，可稍后重试：...'
  ```
  `grep LedgerBusy tests/test_ledger_split.py` → 无。
- **建议修法**：把"四个入口"点名；`ledger.py` 加 `except LedgerBusy → 4`（T01 的 `ledger#main` 可以改）；如果确实包括 `plan`，那是 T04 的 `plan#main`，rev22 必须扩展 T04 或把 `plan` 从"四个"里去掉。X-09 改成跑真正含 busy 断言的测试（或在 `test_ledger_split`/`test_ledger_codes` 补 busy 用例），并断言 `code == E_LEDGER_BUSY` 与退出 4 两件事。D-16 的"REQ-06"引用也要改（见 P2-8）。
- **定性**：图纸端（合同事实错）+ 施工端（入口实现）。

### P1-6 D-15 的 X-08 是空断言；`append` 现在报的是 E_SEGMENT_TAMPERED，不是 E_CAPABILITY；REQ-03 也没有进 traces

- **位置**：T01 D-15（L867-872）、X-08（L935-940）、step 14 C-14（L1075-1082）；`ledger_core._CAPABILITIES` L86-97、`allowed_roles` L235-237；`ledger_store.append` L311-317；T01 traces L1128-1134；图纸 scope L153-163。
- **现象**：
  - 现状 `EVENT_TYPES` 31 个；`_CAPABILITIES` 只显式登记 10 个；`allowed_roles` 未登记默认 `{"supervisor"}`。所以 X-08 的"31 个类型逐个返回非空角色集"**今天就已经全过**——它区分不了 10/31 与 31/31。真正会变的只有 `allowed_roles("not.a.type") == frozenset()`。
  - `append` 对未登记事件类型走的是 `raise LedgerError(...)`（默认 `E_SEGMENT_TAMPERED`），不是 `E_CAPABILITY`。X-08 的第三条断今天必红；D-15 的 shape 只讲"能力表补 31/31 + 未知空集"，没有把"改 append 的拒绝码"写成独立变更。
  - D-15 只说"按 REQ-03 登记"，但 REQ-03 明确"正文不枚举角色与事件的对应关系"；图纸没有给出 31 条映射的来源（保留现有 10 条 + 其余 supervisor？）。X-08 只查非空，任何错误映射都能过。
  - REQ-03/AC-05 不在图纸 `scope.req_refs/ac_refs`（L153-163），也不在 T01 `traces`（L1128-1134）。机器块校验不要求每个 D 有 REQ 认领（REQ-42 未实现），所以 pass；但这条 D 实际在实现一个图外需求。
- **依据**：
  ```
  EVENT_TYPES 31
  types with empty roles: []
  allowed_roles("not.a.type") -> frozenset({'supervisor'})
  explicitly registered: 10 个
  append("not.a.type", supervisor) -> LedgerError E_SEGMENT_TAMPERED
  ```
- **建议修法**：X-08 改成断言 31 个类型的**精确**角色集合（或断言 `set(_CAPABILITIES) == EVENT_TYPES`，且保留现有 10 条映射不变、其余 21 条明确为 supervisor），并加一条"未登记 → E_CAPABILITY"的 append 断言。D-15 的 shape 必须写明"先把 31 条补满，再把默认值改成空集，且现有 10 条映射原样保留"；否则只改默认值会让 21 个类型立刻不可写（`system.recovered`/`drawing.validated`/`prd.registered`/`milestones.confirmed` 这 4 条现有写路径是 validator，必须保留）。同时把 `ledger_store.append` 的 `raise` 改成 `CapabilityError`。把 REQ-03/AC-05 加进图纸 scope 与 T01 traces；如果本轮只想修"表"，就不要在 D-15 里声称覆盖 REQ-03，另记欠账。
- **定性**：图纸端（收据/合同）+ 需求端（REQ-03 追溯）。

### P1-7 T06 D-03 要求撤掉 `missing_ok=True`，照做会把干净克隆的 X-02 直接打红

- **位置**：T06 D-03（L1749-1753）、X-02（L1763-1768）、step 5 C-12（L1816-1822）；`tests/test_cli_exit.py` L97-102。
- **现象**：T06 的半账本夹具其实**已经**自己造 HEAD：`half_ledger()` 在 `HEAD.json` 不存在时调用 `Ledger(root).last()`（L43-49），rev21 的 T06 r1 review 也是这么建议的。`missing_ok=True` 只服务于 `test_half_ledger_rebuilds_missing_ignored_head` 里那行"显式删 HEAD"——在干净克隆里 HEAD 本来就不存在，没有 `missing_ok` 就是 `FileNotFoundError`。D-03 却写"必须撤掉 missing_ok=True"，并给了一个相反的理由（"干净克隆里根本没有 HEAD 可删"——这正是需要容错删除的场景）。
- **依据**（临时干净克隆，无 `ledger/HEAD.json`）：
  ```
  原样：python -m unittest tests.test_cli_exit -> Ran 6 / OK
  把 .unlink(missing_ok=True) 换成 .unlink()：
    ERROR test_half_ledger_rebuilds_missing_ignored_head
    FileNotFoundError ... tests/test_cli_exit.py", line 99
    FAILED (errors=1)
  ```
- **建议修法**：把要求改成"夹具不得依赖工作区缓存 HEAD；HEAD 缺失时自行重建"（已经是事实），并把那行改成存在性判断（`if head.exists(): head.unlink()`）或保留 `missing_ok=True`。X-02 要真的在"无 HEAD 的干净副本"里跑（例如临时 `git archive` 或复制后删 HEAD），不能只跑当前工作区的 `tests.test_cli_exit`。
- **定性**：图纸端。

### P1-8 T03 D-02 的"撤回"撤不干净：allowlist 还被 e2e 的直读需要，T04 又不在本轮；T03 自己也没有权限改 e2e

- **位置**：T03 D-02（L2071-2076）、X-08（L2128-2131）、step 14 C-16（L2257-2264）；`tests/test_plan_segments.py` L24-38、L189-199；`tests/test_ledger_e2e.py` L42-69、L121-124、L139-140、L162-164；T03 `authority_of: []`（L2330）。
- **现象**：
  1. D-02 说"tests/test_plan_segments.py 白名单里的 tests/test_ledger_e2e.py（T04 的规则）……两处都撤回，由属主任务按自己的合同处理"。但 rev22 明确"T02、T04 不动"（prose L74），T04 没有扩展合同；T03 自己改这个文件就是又一次越界。两句话不能同时成立。
  2. 即使把 e2e 的"事件数断言"改走 `Ledger.events()`，`tests/test_ledger_e2e.py` 仍然直接引用 `current.jsonl`/`archive`（seed、HEAD 断言、字节不变断言，L46/49/63/121/123/139/164）。`test_plan_segments.test_current_segment_references_have_explicit_repository_allowlist` 会把这些行全部报成"未登记的 current.jsonl 代码引用"——所以 allowlist 项不能撤，除非把字节级断言也删掉（那又违反 T03 的 "不得为了通过自检放宽校验"）。
  3. T03 自己的 `tests/test_ledger_e2e.py` 修改：`authority_of: []`，`_test_owner` 判给 `ledger`，不在 allowed 里 → `E_SCOPE_DRIFT`（见 P1-1）。
- **依据**：
  ```
  在临时克隆里删掉 test_plan_segments.py 的 "tests/test_ledger_e2e.py" 白名单项：
    python -m unittest tests.test_plan_segments.PlanSegmentsTest.test_current_segment_references_have_explicit_repository_allowlist
    FAILED (failures=1)
    报错列出 tests/test_ledger_e2e.py:46/49/63/121 ... 未登记的 current.jsonl 代码引用
  ```
- **建议修法**：把 allowlist 的处置正式交给 T04（rev22 必须扩展 T04 的合同，或至少给 T04 一条"接收 T03 撤回"的收据），并明确 e2e 的字节断言保留、allowlist 项保留；不要要求 T03 撤它。T03 的 e2e 若必须改，给 integration 任务一条可声明自己测试文件的规则（见 P1-1），否则 D-02 无法完成。
- **定性**：图纸端（任务归属与撤回对象）。

### P1-9 D6 落错编号、T07 的文档修改没有属主、简报里的 T07 D-04 整条丢了

- **位置**：缺陷映射表 L22（"D6 → T07 D-03"）、prose L74（"T07（D-03 `_read_secret`…）"）；T07 实际新交付是 D-05（L1903-1908）；`docs/DSH-BRIDGE.md` §2 L30-37；`M1-CLOSE-BRIEF.md` §2 T07 的 D-04（服务端拒绝只报 `DSH operation rejected`，与 docs §5"按 message 报"矛盾，要二选一）。
- **现象**：
  1. T07 已有的 D-03 是 `tests/test_dsh_bridge.py`（L1891-1896），新增的 `_read_secret` 交付是 D-05。映射表与 prose 都说 D-03，worker 按编号会改错对象。
  2. D-05 要求"docs/DSH-BRIDGE.md §2 的样例同步改"，但 docs 不是模块、不是测试、不是 import_only，`scope_drift` 判 `E_SCOPE_DRIFT`（P1-1 已实测）。T07 没有权限改它。
  3. 简报 §2 T07 的第二项（简报里也叫 D-04，与图纸已有的 D-04“tests/fixtures/dsh/”撞号）要求处置"服务端拒绝只报 `DSH operation rejected`，与 docs §5 '按 message 报'相反"；rev22 的缺陷表只到 D-03，T07 也没有对应的新交付/收据。这条在 `T07 r2 review` 里已被列为 p2 债务，rev22 应该处置或明确推迟。
- **依据**：机器块 L22/L74 与实际 D-05 的编号；`scope_drift check --task T07` 对 docs 的退出 2；`M1-CLOSE-BRIEF.md` §2 T07 的 D-04 列。
- **建议修法**：把映射表/prose 改成 "D6 → T07 D-05"；给 docs 修改一个可声明的归属（或把 docs 更新拆到 DRW-0002 并在 D-05 里注明"本轮只改代码/夹具，文档同步归第二轮"）；把 D-04 补成 T07 的 D-06/X-04/C-06，或在本稿"不做什么"里明确推迟并给出理由。
- **定性**：图纸端。

### P1-10 T05 D-06 对"空的 prd/** 新文件"不可满足，且说错了字段名

- **位置**：T05 D-06（L1565-1569）、X-04（L1591-1595）；`scope_drift._finding` L201-202；`_judge_file` L240-263。
- **现象**：X-04 要求"同形状的空文件在 prd/** 下仍判 E_SCOPE_DRIFT；finding 的 message 含行摘要且 ≤60 字符"。但空的 `prd/**` 新文件是 `changes=()`（git 对空文件只发 `new file mode`），没有"该行"可取摘要；`_judge_file` 的 `line = min(..., default=1)`，detail 只能是"文件命中 forbidden"。两个断言不能同时成立。另外 `scope_drift` 的 finding 字段叫 `detail`，不是 `message`；CLI 打印的也是 `detail`（L325），测试断言的也是 `detail`（现有测试）。按"message"实现会多出一个字段或改错输出。
- **依据**：
  ```
  parse_diff("diff --git a/prd/NEW.md ...\nnew file mode 100644\nindex ...") ->
    FileDiff(path='prd/NEW.md', changes=(), is_new=False, ...)
  judge 该文件 -> E_SCOPE_DRIFT '文件命中 forbidden'（无行可摘要）
  ```
- **建议修法**：D-06 明确"仅当 finding 有变更行时附摘要；无变更行（空新文件、纯 mode 变更）用固定文案，不要求摘要"，并把字段名改成 `detail`；X-04 把"prd 空文件仍拒"与"有变更行的 finding 带摘要 ≤60 字符"拆成两个断言。摘要按字符（不是字节）这条本身是写清楚了的。
- **定性**：图纸端。

---

## p2（该改）

### P2-1 `confirmation.at` 没有随 rev22 更新，重复了 rev13 的"假签名"
- **位置**：`confirmation.at` L2355（`2026-10-22T16:34:14.000Z`）；prose L134；rev13 教训 L5。
- **现象**：rev22 的 `drawing_hash` 变了（`e81209c1…`），但 `at` 仍是 rev21 的 `2026-10-22T16:34:14.000Z`；账本 seq 39 的实际登记时间是 `2026-10-23T04:28:04.639Z`，相差约 12 小时。prose 说"rev22 是手工升版……重算 hash 写回 confirmation"，但 `at` 没动——正是 L5 说的"只换哈希，没动 confirmation.at"。另：`dispatch/DRW-0001/dry-run.md` 的 mtime 是 `2026-10-23 00:34:20 +0800`（= `2026-10-22T16:34:20Z`），比 `confirmation.at` 晚 6 秒；将来 REQ-44 的"干跑早于确认"检查会拿这条说话。
- **建议**：按实际重签时间更新 `at`（`drawing_hash` 排除 `confirmation`，改 `at` 不影响哈希），并补一条 rev22 的干跑/修订记录；如果确实要保留原 `at`，必须在 prose 里说明"这是初版确认时间，不是 rev22 重签时间"，不能继续用"每改一稿都重新盖章"的口径。
- **定性**：图纸端/流程。

### P2-2 D-16 的 4→5 还有两处副本没跟着改
- **位置**：`tests/test_ledger_codes.py` L14-17（精确集合 4 个）；`src/codist/prd_consistency.py` L22-24（硬编码 5 个账本码，不含 `E_LEDGER_BUSY`）；T01 D-10 L840-841（仍写"登记 4 个"）。
- **现象**：加 `E_LEDGER_BUSY` 后，`test_ledger_codes` 的精确集合断言会红（D-16 说"配 tests/test_ledger_codes.py 兜底"但没有 X 指它）；`prd_consistency.LEDGER_CODES` 是第二份账本码表，未更新，且它在 T01 的 `import_only` 里，T01 只能改 import 行、不能改这个实现行——没有任何任务能改它。D-10 的"4 个"也成了过期口径。
- **建议**：D-16 明确列出要改的三处（`ledger_codes`、`test_ledger_codes`、`prd_consistency.LEDGER_CODES`），并把 `prd_consistency` 从 import_only 升级为可声明的模块/或去掉重复表；D-10 改成"rev22 前 4 个，D-16 加第 5 个"。
- **定性**：图纸端（R4 单一事实源）。

### P2-3 X-09 的收据跑错文件；X-08 也跑错文件
- **位置**：T01 X-08→C-14（`tests.test_ledger_codes`）、X-09→C-15（`tests.test_ledger_split`）。
- **现象**：`test_ledger_codes` 现有 6 条用例里没有"31/31 精确映射"；`test_ledger_split` 里没有 LedgerBusy 用例。两条新 X 的结论都落到没有对应断言的测试文件上，除非施工时顺手加进去；合同没有说要加。
- **建议**：把 X-08/X-09 的 run 指到真正的断言文件，或在 D-15/D-16 的 shape 里点名要新增哪些测试（`test_ledger_codes` 加能力表，`test_ledger_codes`/`test_ledger_split` 加 busy）。
- **定性**：图纸端。

### P2-4 T03 X-08 的"diff 不含两个文件"不是 C-16 能证明的
- **位置**：T03 X-08（L2128-2131）、step 14 C-16（L2257-2264）。
- **现象**：`{python} -m unittest tests.test_ledger_e2e tests.test_plan_segments tests.test_cli_exit` 只证明三组测试跑绿，不检查 T03 提交的 diff 是否含 `tests/test_cli_exit.py`/`tests/test_plan_segments.py`。要证明后半句必须跑 `git show --name-only` 或 C-17 的 `scope_drift`（按 T03）。
- **建议**：X-08 只保留"三组测试绿"，另加一条 X-09→C-17 或一条 `git show --name-only` 的 C，断言 diff 不含那两个文件。
- **定性**：图纸端。

### P2-5 T06 X-02 的"干净克隆"没有被 C-12 证明
- **位置**：T06 X-02（L1763-1768）、C-12（L1816-1822）。
- **现象**：C-12 是 `python -m unittest tests.test_cli_exit`，跑在当前工作区（有 `ledger/HEAD.json` 的忽略文件）；它不能证明"在没有 HEAD.json 的干净克隆里"成立。D-03 的夹具本身可以，但收据没有跑那个条件。
- **建议**：加一条在临时干净根（复制仓库后删 HEAD）里跑 C-12 的步骤/收据，或让测试自己断言"HEAD 缺失时也能重建"，并在 X-02 里点名该断言。
- **定性**：图纸端。

### P2-6 T05 D-05 的"判据是 new file mode 本身"会打断现有测试夹具
- **位置**：T05 D-05（L1560-1563）；`tests/test_scope_drift.py` L23-32 的 `diff(new=True)`（不带 `new file mode`，只有 `--- /dev/null`）。
- **现象**：如果把 `is_new` 改成"只认 `new file mode`"，现有 `test_new_files_are_allowed_except_prd_and_forbidden` 的 `diff(path, new=True)` 会从"新增放行"变成"未声明文件"，测试红。D-05 没有说要同步改测试夹具，X-03 又要求"改动前通过的用例一条不少"。
- **建议**：要么 `is_new = new_file_mode or old is None`（兼容两种真实/手写 diff），要么明确要求更新 `diff(new=True)` 助手让它发 `new file mode`；在 D-05 的 shape 里写清楚。
- **定性**：图纸端/施工端。

### P2-7 T07 D-05 的"按记录键认 / 也认 @ 下标"会与 X-03 冲突
- **位置**：T07 D-05（L1903-1908）、X-03（L1923-1928）。
- **现象**：如果"记录键名不对"时仍可按 `@` 下标认（list 形状），那么一个单条 `kind: grant` + 错误键名的记录会被接受，X-03 的"键名不对 → E_DSH_AUTH"就不成立；如果只认规范键，`@` 下标又没意义（list 形状没有 `client-connection/browser-session` 键）。D-05 需要写清优先级/组合条件（例如：规范键优先；list 形状只接受 `kind ∈ {client-connection, grant}` 且恰好一条）。
- **建议**：改写成可判定的规则，并补"两条候选 / 错误键名 + 单条 grant"的用例；同时保留旧形状 fixture。
- **定性**：图纸端。

### P2-8 D-16 引用的 REQ-06 不对
- **位置**：T01 D-16（L877）"REQ-06 的可重试分类靠退出码"。
- **现象**：PRD rev8 的 REQ-06 是施工串联（worker→completed→review→accepted），没有退出码/可重试分类。退出码 4 的口径来自 `reqdiscuss/codist/DRAWING.draft.md` §7.1（`0 pass / 2 reject / 3 内部错误 / 4 账本被占用（可重试）`）与 `docs/PRD.draft.md` §5.1，不是 REQ-06。
- **建议**：改引 DRAWING.draft §7.1，或把"退出码 4"写成图纸自己的约定；如果需求端确实要一条 REQ，先在 PRD 里补，不要借 REQ-06。
- **定性**：需求端/图纸端。

### P2-9 新交付 D-15/D-16 没有 REQ 追溯
- **位置**：图纸 scope L153-163、T01 traces L1128-1134。
- **现象**：D-15 声称实现 REQ-03（AC-05），D-16 引 REQ-06；两者都不在 scope/traces。REQ-42 未实现，所以 `drawing check` 不报；但按本图"机器块是权威"的口径，这两条交付没有需求回指。
- **建议**：把 REQ-03/AC-05 加进 scope 与 T01 traces；D-16 若要 REQ，先确定是哪一条，否则用图纸约定并在 traces 里注明。
- **定性**：需求端/图纸端。

### P2-10 T03 D-02 与 T06 D-03 对 `missing_ok` 双重归属，先后顺序会互相踩
- **位置**：T03 D-02（L2075）、T06 D-03（L1753）。T03 依赖 T06，T03 在 T06 之后跑。
- **现象**：T03 说"撤回两处越界"（含 test_cli_exit 的 missing_ok），T06 说"撤掉 missing_ok 并重做夹具"。如果 T03 在 T06 之后按字面"撤回"，会把 T06 的修复改回去；如果 T03 不动，那 D-02 的"撤回"就只是不碰（可以，但合同应这么写）。X-05/X-08 也没说 T03 到底改不改那个文件。
- **建议**：明确 T03 的 D-02 是"不碰这两个文件，由 T06 修复；T03 只检查自己的 diff 不含它们"，不是"撤销 T06 的改动"。
- **定性**：图纸端。

### P2-11 D-18 没有可复核的收据
- **位置**：T01 D-18（L885-890）；T01 steps（L955-1092）没有 D-18 的 C。
- **现象**：D-18 要求"两种处置都必须留下实测输出"，但 T01 没有对应的 C/X；`git status` 也不是 `{python}` 开头的可执行收据。按"计划检查不算检查"（AGENTS/M1），这条无法在 done_when 里落地。
- **建议**：补一条 C（例如在临时克隆里 `rotate` 后 `git status --porcelain`，期望只有 `.gitignore`），并把输出落 `dispatch/DRW-0001/T01/r*/`；或把它降级为 prose 决策，不放在 D 里。
- **定性**：图纸端。

### P2-12 编号/简报对不上：C-13、C-06/C-07、X-05/X-08
- **位置**：简报 §2 T01（C-13）、T05（C-06）、T03（X-05）；图纸 T01（无 C-13，C-14/C-15）、T05（C-07）、T03（X-08）。
- **现象**：图纸的编号是任务内唯一，这一点本身可以接受；但简报和三处交叉引用把"哪个 C 属于哪个任务"搞混，尤其 T03 的 C-14 实际是 C-17。施工/评审按简报找收据会找错。
- **建议**：以图纸为准统一一次编号表（任务→C 列表），或在图纸里给每个 C 加 `task_id` 前缀；至少把简报同步到 rev22 的实际编号。
- **定性**：图纸端/流程。

### P2-13 T07 D-04 整条丢失
- **位置**：简报 §2 T07 D-04；rev22 T07 只有 D-05（L1903-1908），缺陷表 L22 只到 D-03。
- **现象**：T07 r2 review 已经把"`result.ok=false` 的 detail 固定为 `DSH operation rejected`，与 docs §5 '按 message 报'相反"列为 p2 债务；rev22 没有处置，也没有在"不做什么"里说明推迟。
- **建议**：要么补 D-04/X-04/C-06（二选一并写进收据），要么在 rev22 的"不做什么"里明确"D-04 留给下一轮"。
- **定性**：图纸端。

---

## p3（可议/不急）

1. **新文件规则放得太宽**（§越界判定规则①）：`prd/**` 空文件确实被 forbidden 先拦（实测 `E_SCOPE_DRIFT '文件命中 forbidden'`），但 `.github/**`、`pyproject.toml` 之外的新配置、`tests/conftest.py` 等非 forbidden 路径都会被"新文件"放行；"新文件改不了既有行为"对 CI/配置不成立。建议给规则①加一个路径白名单/黑名单。
2. **D-06 的摘要边界**：多条变更行时摘哪一行、纯 mode 变更（无行）时怎么写、摘要里是否保留原始前导空格，都没写；`≤60 字符`按字符是写清楚了的。
3. **D-18 的"树脏"判据**：`git status --porcelain` 会把未跟踪的非锁文件也算脏（如 `dispatch/.../cli.log`，目前被 `*.log` 忽略）；"树脏"应定义成"出现未忽略的、由本次运行新增/修改的路径"。
4. **"第一批"范围**：C-14 说"对第一批的每个提交"，但没说是 rev22 之后的 5 个修复提交，还是 rev21 的 7 个提交。若含 rev21，`31d1d34`（T02 改 ledger.py）必红；若只含 rev22，请写明 SHA 范围和枚举方式。
5. **T06 的测试名/行为**：`test_half_ledger_rebuilds_missing_ignored_head` 在干净克隆里 HEAD 本来就不存在；测试名说"rebuilds missing"，实际是"删掉（可能存在的）再重建"。改成条件删除后名字更准。
6. **T07 多条记录**：`_read_secret` 在 list 形状下如果有多条 `kind: grant`/`client-connection`，按什么选？D-05 的"或 @ 下标"没有说；建议只认规范键，list 形状要求"恰好一条候选"，并补两条候选的负例。
7. **`allowed_roles` docstring**（`ledger_core.py:236`）仍写着"未列出的只有 supervisor 能发"，D-15 改默认值后必须同步；D-15 的 shape 没提。
8. **M1 欠账的推迟声明**：rev22 prose L140 列了 REQ-37/41/42/43/44/45/46 + doctor/portability，但没有点名 REQ-20/AC-30、REQ-49；简报 §3 把它们分别给了 DRW-0002 T03/T08。建议在"不做什么"里补齐，避免被读成"本轮已覆盖"。
9. **`_ledger_recover.py` 的模块归属**：T02 r1 review 已指出它是新文件、不在 `architecture.modules` 里；规则①让它当时能过，但未来修改它没有任何任务能认领。rev22 不碰 T02，可以留，但应在 known-gap 里记一笔。
10. **T05 的 header-only diff**：T05 r2 review 的 p2 还在——只有 `diff --git` + `index`、没有 `---/+++`/hunk 的段仍被当零变更接受；D-05 只修了"空新文件"，这条没修。建议要求至少一个 `---/+++` 或显式 mode/rename 元数据。
11. **T01 r5 的 `type_members=21 > 15` 债务**：`ledger_store.Ledger` 仍 21 个方法（T01 r5 review p2，留给 T03 收口）；T03 rev22 没有对应交付。不是 D1-D6，但"收口"没有收它。
12. **`scope_drift check` 没有无参自检**：题面第 9 条的命令实际退出 3；如果评审流程需要"跑一遍"，应写成 `--diff ... --drawing ... --task ...`，或给工具加一个显式的 `--self`（不建议在 rev22 扩入口）。

---

## 确认项（查过且成立）

- rev22 已注册：`ledger/current.jsonl` seq 39 `drawing.validated`，`drawing_hash=e81209c1…`，与机器块重算一致；`drawing check` full/list 都是 0。
- 全量测试 400 条通过；`tests.test_ledger_e2e`/`test_plan_segments`/`test_cli_exit`/`test_dsh_bridge`/`test_scope_drift`/`test_ledger_split`/`test_ledger_codes` 单跑均 0。
- **D1 成立**：`git diff` 对空新文件只发 `new file mode`（实测 `diff --git ... / new file mode 100644 / index ...`，无 `---/+++`）；`parse_diff` 返回 `is_new=False`；`tests/fixtures/no-ledger/.gitkeep` 确为 0 字节。D-05 的方向（用 `new file mode` 置位）是对的，问题在边界（P1-10/P2-6）。
- **D2 成立**：`EVENT_TYPES` 31 个，`_CAPABILITIES` 显式 10 个，`allowed_roles("not.a.type") == {'supervisor'}`。D-15 的"未知为空"是独立于"append 拒未登记类型"的第二道闸：`append` 先按 `EVENT_TYPES` 拒（现在报 E_SEGMENT_TAMPERED），能力表再按角色拒；两者不是同一句话的两种说法。既有写路径（`prd.registered`/`drawing.validated`/`milestones.confirmed`/`system.recovered`，actor 都是 validator）只要保留现有 10 条映射就不会变红——但合同没写"保留现有映射"，所以这一点目前不可证。
- **D4 成立**：rev21 T03 的提交 `d8214ef` 确实改了 `tests/test_cli_exit.py`（+1/-1）并给 `tests/test_plan_segments.py` 加了 `tests/test_ledger_e2e.py` 白名单。T03 r2 review 也记录了干净克隆的 `test_cli_exit.py:99` 失败。
- **D5 成立**：`LedgerBusy("busy").code == E_SEGMENT_TAMPERED`；`ledger rotate` 在持锁下退 2 并打印"篡改"，`drawing` 退 4；`E_LEDGER_BUSY` 不在 `LEDGER_CODES`（当前 4 个）。
- **D6 成立（症状细节与简报有出入）**：当前 `_read_secret` 只认 `kind == client-connection`；把同一记录改成 `kind: grant` 会失败。但当前 CLI 的实际输出是 `E_DSH_AUTH: DSH credentials unavailable`（退出 2），不是简报写的 `E_DSH_UNREACHABLE: ValueError...`；`main` 已经把 `_read_secret` 的 `ValueError` 包成 AUTH（`dsh_bridge.py:255-258`）。所以 D-05 的"键名不对报 AUTH"今天已成立，真正要修的是"接受 grant 形状"。
- **`prd/**` 下的空新文件不会被规则①放行**：`_judge_file` 先判 forbidden（L243-244），实测返回 `E_SCOPE_DRIFT '文件命中 forbidden'`。规则①的风险在非 forbidden 的新配置/CI 文件（p3 #1），不在 prd。
- **摘要截断按字符**：D-06 的 `≤60 字符（按字符不按字节）`写清楚了；Python `len(str)` 是码点，符合。问题在"没有变更行时"和字段名（P1-10）。
- **任务内编号唯一**：T06 的 C-12 与 T01 的 C-12 不冲突——`expected[].run` 与 `done_when.evidence` 都在 task 对象内解析，`drawing_task._check_machine_run` 只在本任务 `run_ids` 里找；机器块 pass 也证明这一点。真正有问题的是 T03 的 C-14/C-17（同一个任务内名字与 id 不一致）以及简报跨任务引用（P1-2/P2-12）。
- **D-17 不是"改图纸让事实自洽"**：`EP-03.created_by` 仍是 T02（L338），T01 的 authority 本来就有 `ledger#main`，所以 D-17 没有改到任何机器事实；历史 T02 提交仍会被判越界（P1-3）。
- **D-18 第 7 行是覆盖者**：`git check-ignore` 证明第 7 行同时匹配 `ledger/.lock` 与 `tests/fixtures/replay/ledger/.lock`；第 6 行只匹配前者。撤第 7 行 → nested 变 `??`；撤第 6 行 → 两者仍被忽略（P1-4）。
- **T03 的 allowlist 不是"多余"**：`tests/test_ledger_e2e.py` 仍有 4 处以上 `current.jsonl` 引用（seed/HEAD/字节断言），删掉白名单项会让 T04 的 `test_current_segment_references_have_explicit_repository_allowlist` 红（实测 `FAILED (failures=1)`）。所以 D-02 的"撤回白名单"与"e2e 改走读取面"不是同一件事（P1-8）。
- **C-14 的占位符不可执行**：原样运行退 3；`git show` 默认输出不能直接喂 `parse_diff`（P1-2）。
- **M1 的 11 条欠账**：REQ-03 由 D-15 部分覆盖（只覆盖能力表，未覆盖 AC-05 的 `capability.denied` 留痕）；其余 REQ-05/20/37/41/42/43/44/45/46/49 都未在本稿实现，简报 §3 把它们分给 DRW-0002（REQ-05→T08、REQ-20/AC-30+REQ-46→T03、REQ-37→T01、REQ-41→T07、REQ-42→T06、REQ-43→T02、REQ-44→T04、REQ-45→T05；REQ-49 由 T08 的"无 PYTHONPATH 也 0"间接覆盖）。rev22 的"不做什么"没有逐条点名 REQ-20/AC-30 与 REQ-49，建议补齐（p3 #8）。

---

## 附：D1-D6 覆盖对照

| 缺陷 | rev22 声称落点 | 实际落点 | 结论 |
|---|---|---|---|
| D1 空新文件 is_new | T05 D-05 / X-04 / C-07 | T05 D-05、X-04、C-07 存在，方向对 | 覆盖，但 X-04 的空 prd 摘要不可满足（P1-10） |
| D2 能力表 10/31 + 默认放行 | T01 D-15 / X-08 / C-14 | T01 D-15、X-08、C-14；X-08 空断言、append 码不对、REQ-03 无 trace | 部分覆盖（P1-6） |
| D3 EP-03 属主 | T01 D-17 | EP-03.created_by 仍 T02；无 C-13；历史 T02 提交仍 drift | 未覆盖（P1-3） |
| D4 T03 两处越界 | T03 D-02 + T06 D-03 + T04 | T06 的 missing_ok 合同反了；T04 未动；allowlist 不能撤；T03 无权限改 e2e | 部分/不可执行（P1-7/P1-8） |
| D5 LedgerBusy 码 | T01 D-16 / X-09 / C-15 | LedgerBusy.code 可改；但"四个入口退 4"不成立；X-09 跑错文件 | 部分覆盖（P1-5/P2-3） |
| D6 `_read_secret` kind | T07 D-03 / X-02 / X-03 / C-05 | 实际新交付是 D-05；代码/收据内容在；docs 改不动；D-04 丢失 | 内容部分覆盖，编号/归属错（P1-9） |

## 附：本稿的 5 个任务与 C-14 结果（按当前图纸字面）

| 任务 | 要改的关键文件 | 当前 scope 判定 | C-14 |
|---|---|---|---|
| T01 | `ledger_core.py`、`ledger_codes.py`、`ledger_store.py`、`tests/test_ledger_codes.py`、`.gitignore` | 前四放行，`.gitignore` 拒 | 不通过 |
| T05 | `scope_drift.py`、`tests/test_scope_drift.py`、新 diff 夹具 | 全部放行（新文件按 D1 修后） | 可通过（除 D-06 边界） |
| T06 | `drawing.py`、`milestones.py`、`tests/test_cli_exit.py` | 前两放行，`test_cli_exit.py` 拒 | 不通过 |
| T07 | `dsh_bridge.py`、`tests/test_dsh_bridge.py`、新 dsh 夹具、`docs/DSH-BRIDGE.md` | 前几项放行，docs 拒 | 不通过 |
| T03 | `tests/test_ledger_e2e.py`、`tests/test_plan_segments.py` | 两项都拒（T03 `authority_of=[]`；`test_ledger_e2e` 归 ledger，`test_plan_segments` 归 plan/T04） | 不通过 |

**结论再说一次：不能收。** 最小的可收路径不是"再改几句散文"，而是先把三件事定下来：(a) `scope_drift` 能不能声明/认领 `.gitignore`、`docs/**`、integration 自己的测试文件；(b) C-14 的提交枚举与 diff 取数方式；(c) D-17/D-18/D-16 的机器块事实与收据。否则 5 个任务里有 4 个会在收口时被自己的工具判红。
