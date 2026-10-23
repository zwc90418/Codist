# DRW-0001 rev22 独立评审（independent-b）

> 对象：`drawings/DRW-0001.md` rev22（`drawing_hash` `e81209c1…`，账本 seq 39 `drawing.validated`）
> 基线：`docs/M1-CLOSE-BRIEF.md` §1–§2、`prd/PRD-0001.md` rev8、工作树 `506ee42`
> 方法：只读评审。门禁实跑；`scope_drift` 既拿机器块判合成 diff，也拿 `git show` 的真实 rev21 提交反向判；不读其它评审意见，不改图纸/PRD/代码/账本。

## 结论

**不能收。**

D1–D6 都找到了落点，方向对。但这一稿把"修缺陷"押在 `scope_drift` 自判（C-14/C-17）上，而 5 个任务里有 4 个必须改的文件，在图纸自己的越界规则下**不属于它们**；另外 D-15 的 `append` 收据与现状不符、D-16 的"四个入口退出 4"不成立、D-17 只是散文改称、T03 的 D-02 与 X-08 自相矛盾、C-17 是占位符。照此施工，C-14/C-17 会在 T01/T06/T07/T03 上红；T03 无论撤不撤白名单，C-16 都过不了。

## 0. 实跑记录

```
$env:PYTHONPATH='src'
python -m codist.drawing check drawings/DRW-0001.md --stage list   -> pass, 0
python -m codist.drawing check drawings/DRW-0001.md                -> pass, 0
python -m unittest discover -s tests -t .                          -> Ran 400 tests, OK, 0
git clone F:\codist <tmp> ; 无 ledger/HEAD.json ; discover          -> Ran 400 tests, OK, 0
python -m codist.scope_drift check                                 -> exit 3（EP-05 需要 --diff/--drawing/--task；仓库级没有"裸 check"门禁）
python -m codist.prd check prd/PRD-0001.md                         -> exit 0（E_AC_UNREACHABLE 全是 warn）
python -m codist.sources check / milestones check / plan --check   -> 0 / 0 / 0
```

`drawing_hash` 重算与 `confirmation.drawing_hash` 相等；账本 39 条，最后一条 `drawing.validated` seq 39。**注册与机器块校验都没问题——问题在合同本身。**

用真实的 rev21 五个提交跑 `scope_drift.judge`（与 CLI 同一函数）：

| 提交 | 任务 | 文件数 | findings | 被判越界的文件 |
|---|---|---|---|---|
| `fe9bb76` | T01 | 36 | 3 | `.gitignore`、`tests/fixtures/no-ledger/.gitkeep`、`tests/fixtures/replay/ledger/current.jsonl` |
| `31d1d34` | T02 | 9 | 1 | `src/codist/ledger.py` |
| `9a002b9` | T04 | 13 | 1 | `tests/fixtures/stale-plan/drawings/.gitkeep` |
| `22a5540` | T05 | 12 | 0 | — |
| `ac59b13` | T07 | 17 | 0 | — |
| `2765b52` | T06 | 8 | 0 | — |
| `d8214ef` | T03 | 10 | 2 | `tests/test_cli_exit.py`、`tests/test_plan_segments.py` |

T01/T04 的 4 条是 D1（空文件没有 `--- /dev/null`），T02 的 1 条是 D3，T03 的 2 条是 D4——审计的 6 条全部可复现。下面判的是 rev22 的修法能不能落地。

## 1. D1–D6 覆盖表

| 缺陷 | rev22 落点 | 目标文件能被该任务合法修改吗 | 收据 | 判定 |
|---|---|---|---|---|
| D1 空新文件 | T05 D-05 / X-04 / C-07 | 能（`scope_drift.py`、`test_scope_drift.py`、新夹具） | 空文件放行、`prd/**` 仍拒 | **覆盖成立** |
| D2 能力表 10/31 | T01 D-15 / X-08 / C-14 | 能（`ledger_core.py`、`ledger_codes.py`、`test_ledger_*`） | 31/31 + 未知为空 + `append` 报 `E_CAPABILITY` | **收据写错**（见 p1-3） |
| D3 EP-03 属主 | T01 D-17 | 无文件改动；`EP-03.created_by` 仍是 T02 | 无（C-13 缺失） | **名义覆盖，实际未修**（见 p1-5） |
| D4 T03 两处越界 | T06 D-03；T03 D-02 | **不能**：`test_cli_exit.py` 无属主；T03 `authority_of: []` | X-02/C-12；X-08/C-16 | **落错属主且自相矛盾**（见 p1-1、p1-2） |
| D5 LedgerBusy 码 | T01 D-16 / X-09 / C-15 | 能（`ledger_core.py`、`ledger_codes.py`） | 码对；"四个入口退出 4" | **退出码口径错**（见 p1-4） |
| D6 `_read_secret` | T07 D-05（散文写成 D-03）/ X-02、X-03 / C-05 | 代码能；`docs/DSH-BRIDGE.md` **不能** | 两种 kind 同 cookie | **代码覆盖，docs 越界**（见 p1-1、p2-1） |

## 2. p1（阻断）

### p1-1 越界自判与五个任务的交付物系统性冲突（D4/D6/D18 都中）

**位置**：T01 D-18（L888）；T06 D-03（L1750）；T07 D-05（L1904）；T03 D-01/D-02（L2068、L2072）。规则见 L92–L104。

**现象**：rev22 要求这些任务改的文件，在图纸自己的规则 ②③④ 里都不归它们，`scope_drift` 判 `E_SCOPE_DRIFT`。而 T03 D-03/C-17 又要求"对第一批的每个提交"判越界并退出 0，于是任务无法同时满足"改这个文件"和"这个提交不被判越界"。

合成 diff 实判（同一 `judge` 函数，机器块 rev22）：

| 任务 | 文件 | 判定 |
|---|---|---|
| T01 | `.gitignore` | `E_SCOPE_DRIFT`（"文件未被本任务声明或 authority 符号的出边认领"） |
| T06 | `tests/test_cli_exit.py` | `E_SCOPE_DRIFT` |
| T03 | `tests/test_cli_exit.py` | `E_SCOPE_DRIFT` |
| T03 | `tests/test_plan_segments.py` | `E_SCOPE_DRIFT` |
| T03 | `tests/test_ledger_e2e.py` | `E_SCOPE_DRIFT` |
| T07 | `docs/DSH-BRIDGE.md` | `E_SCOPE_DRIFT` |
| T05 | `src/codist/scope_drift.py` | PASS（对照） |
| T01 | `tests/test_ledger_codes.py` | PASS（对照） |
| T02 | `src/codist/ledger.py` | `E_SCOPE_DRIFT`（见 p1-5） |

**依据**：
- `scope_drift.py:232-237` 的测试属主只认 `tests/test_<模块>[_后缀].py`，`test_cli_exit` 没有模块前缀；`test_ledger_e2e` 的最长前缀是 `ledger`（T01），不是 T03。
- `scope_drift.py:164-193` 的 `_contract` 只从 `authority_of` 符号出发沿**出边**认模块；`docs/**`、`.gitignore` 不在 `architecture.modules` 里，没有任何规则能认领。
- PRD 口径（REQ-51，`PRD-0001.md:703`）也只给了"测试文件随模块属主"这一条，没有给集成任务或配置文件开的口子。
- 真实提交复核：T01 `fe9bb76` 的 `.gitignore`、T03 `d8214ef` 的两个测试文件、T02 `31d1d34` 的 `ledger.py` 都被判越界；这与审计 §1 的结论一致。

**为什么是阻断**：C-17 的收据是"每个提交退出 0"。T01 若撤 `.gitignore` 第 7 行→`.gitignore` 是修改→红；T06 若撤 `missing_ok`→`test_cli_exit.py`→红；T07 若同步文档→`docs/DSH-BRIDGE.md`→红；T03 的撤回动作本身就是红。四个任务的收口会同时卡住。

**建议修法**（任选其一，但必须写进机器块）：
1. 给 `declarations` 增加一个显式的、按任务列出的路径清单（`paths` / `tests`），并让 `scope_drift` 规则 ③ 先查这份清单；`docs/` 与 `.gitignore` 也走这份清单；或
2. 把 `docs/DSH-BRIDGE.md` 与 `.gitignore` 的改动移出任务提交，作为操作员的单独提交，并在 T03 D-03 里显式排除；测试文件的撤回分别写进 T06/T04 自己的合同（见 p1-2）；或
3. 最省事的组合：T01 只保留 `.gitignore` 的"保留"分支（不改文件）；T07 不改文档，只在 D-05 里记"文档待操作员同步"；T06/T04 各自持有自己的测试文件。

**定性**：图纸端（属主/越界规则与交付物不匹配）；施工端（C-14/C-17 必红）。

---

### p1-2 T03 D-02 与 X-08/C-16 直接矛盾，白名单也撤不干净

**位置**：T03 D-02（L2072-2076）、X-08（L2128-2132）、C-16（L2261-2263）；T04 D-03（L1367-1369）。

**现象**：
- D-02 说"两处都撤回"——即 T03 的提交要改 `tests/test_cli_exit.py` 与 `tests/test_plan_segments.py`；
- X-08 又说"T03 的提交 diff **不含** `test_cli_exit.py` 与 `test_plan_segments.py`"。

两条不可能同时成立。若 T03 真做撤回，它的 diff 就含这两个文件；若不做，D-02 没完成。

更麻烦的是 T04 那一半：`tests/test_plan_segments.py` 的白名单条目由 T03 在 `d8214ef` 加入，撤回需要一个属主。T04 的合同（L1367-1369）只说"除 ledger_store 外不得出现直读 current.jsonl 的代码（夹具与测试名录白名单）"，**没有**"移除 `tests/test_ledger_e2e.py`"这一交付；rev22 又明写 T04 不动（L74）。于是这一半没有属主。

**依据**：
- `git show d8214ef -- tests/test_cli_exit.py tests/test_plan_segments.py` 只有两行：`.unlink(missing_ok=True)` 与 `"tests/test_ledger_e2e.py",`。
- 在干净克隆里把白名单条目删掉后跑 `python -m unittest tests.test_plan_segments`，失败，报：

  ```
  tests/test_ledger_e2e.py:46: write_events(directory / "current.jsonl", ...
  tests/test_ledger_e2e.py:49: "segment": "archive/segment-000001.jsonl" if empty_current else "current.jsonl",
  tests/test_ledger_e2e.py:63: paths.append(directory / "current.jsonl")
  tests/test_ledger_e2e.py:121: current = self.replay / "ledger/current.jsonl"
  ```

  也就是说：D-02 只要求"事件数断言改走 `Ledger.events()`"，并不能消掉 e2e 里对段文件的**字节级/物理**引用（造 HEAD、断言 current 为空、比较 archive 字节）。撤掉白名单条目，`test_plan_segments` 的直读检查就红。
- 反过来，保留条目，X-08 的"diff 不含"又红。

**建议修法**：
- 把"移除白名单"写进 T04 自己的合同（新增一条 D-05 或并入 D-03），由 T04 的提交完成；T03 只在 D-02 里改成"T03 不再改这两个文件，两处由 T06/T04 各自撤回"。
- 同时把 `test_ledger_e2e.py` 剩余的 `current.jsonl` 字面量改成不依赖段名的写法（如 `ledger.path`）或保留白名单条目，并在合同里写明为什么保留；X-08 的"diff 不含"随之改成"不含 `test_cli_exit.py`"，`test_plan_segments.py` 由 T04 持有。

**定性**：图纸端（属主与收据互斥）。

---

### p1-3 T01 D-15：`append` 的 `E_CAPABILITY` 是收据编出来的，不是现状

**位置**：T01 D-15（L868-871）、X-08（L936-940）、C-14（L1076-1082）。

**现象**：D-15 写"`append` **仍**先拒未登记类型并报 `E_CAPABILITY`"，但现状不是：

```
allowed_roles("not.a.type")           -> frozenset({'supervisor'})
len(EVENT_TYPES)                      -> 31
Ledger.append("not.a.type", {"role":"supervisor",...})
                                       -> LedgerError  code=E_SEGMENT_TAMPERED
                                           detail=未登记的事件类型：not.a.type
```

`ledger_store.py:311-312` 的守卫 `raise LedgerError(...)` 用的是默认码 `E_SEGMENT_TAMPERED`；`E_CAPABILITY` 只在 `ledger_store.py:316-317`（角色不在 `allowed_roles` 里）才出现。

**更精确地说**：D-15 把两件不同的事当成一件——
- 类型不在 `EVENT_TYPES`：先命中守卫，报 `E_SEGMENT_TAMPERED`（错码）；
- 类型在 `EVENT_TYPES` 但不在能力表：守卫放过，`allowed_roles` 返回空集，报 `E_CAPABILITY`（D-15 想要的）。

所以"未知返回空集"只能影响后者；对 `append`，前者永远先发生。X-08 断言的是前者报 `E_CAPABILITY`，不真。

**另一个后果**：现有 11 处测试用 `loop.started`/`loop.stopped` + `supervisor` 追加（`test_ledger.py:56,57,80,93`、`test_ledger_split.py:118,146,179,224`、`test_ledger_read.py:27`、`test_plan_segments.py:92`、`test_layers.py:70`）。把默认改成空集后，若 31/31 表没有把这两个类型登记成 `{supervisor}`，这些用例当场红。D-15 只写"逐个登记发起者"，没写 31 行的角色值；PRD REQ-03（L93）还明说"正文不枚举角色与事件的对应关系"。这不是"能不能落地"的问题，是**落成什么值没有权威**。

**建议修法**：
1. 把 `append` 的守卫改 `raise CapabilityError(...)` 写进 D-15 的 shape（或在 X-08 里改断言为 `E_SEGMENT_TAMPERED`，二选一，但别两头都写）；
2. 在 D-15 里给出 31 行的角色映射（或引用一份可判的权威），至少钉住 `loop.started`/`loop.stopped`/`task.*`/`dispatch.*` 等 21 个当前走默认的类型；X-08 只断言"非空"不足以证明表对。

**定性**：图纸端（合同描述与现状不符，且缺映射权威）；施工端（X-08 必红或表写错）。

---

### p1-4 T01 D-16："四个入口退出 4"不成立

**位置**：T01 D-16（L874-877）、X-09（L942-946）、C-15（L1084-1091）；正文 L123。

**现象**：
- `ledger.py` 没有 `except LedgerBusy` 分支，只有 `except LedgerError -> return 2`（`ledger.py:40-43`）；
- `prd.py:313`、`drawing.py:274`、`milestones.py:292` 有 `-> 4`；`plan.py` 只有 `except LedgerError -> 2`（只读，正常不会遇锁）。

实跑：先持 `.lock`，再跑 `ledger rotate --force`：

```
ledger rotate exit= 2  'E_SEGMENT_TAMPERED: 另一个写者正持有账本锁'
```

也就是说，最可能遇到 `LedgerBusy` 的写入口（rotate/append）不但不是 4，连码都是错的。D-16 说"四个入口对 LedgerBusy 的退出码 4 不变"——"不变"是假的；X-09 的"四个入口…仍退出 4"也没有对应实现。

**另外**：D-16 引"REQ-06 的可重试分类靠退出码"，但 PRD REQ-06（L129-130）整条讲施工串联与任务状态，和退出码无关；PRD 全文没有"退出码 4"或"可重试"的码表口径。T01 的 `error_taxonomy`（L1172-1177）也只有 `input/conflict/not_found/system`，没有 `retryable`——退出 4 在 T01 的分类里无处安放。

**建议修法**：
- D-16 明写"四个入口"是哪四个；若含 `ledger`，把 `except LedgerBusy -> 4` 与首行 `E_LEDGER_BUSY: {detail}` 写成交付，并在 `test_ledger_split` 或 `test_cli_exit` 里落一条真持锁的子进程断言；若不含 `ledger`，把"四个"改准，X-09 同步。
- 更正需求引用（删掉 REQ-06，或改到真正定义"可重试"的那条；PRD 目前没有，就别引）；把 `retryable` 加进 T01 的 `error_taxonomy`。

**定性**：图纸端（收据与现状不符）；施工端（X-09 无法证明）。

---

### p1-5 T01 D-17 是散文改称，机器块仍写 EP-03 属 T02，且 T01 没有 recover 收据

**位置**：T01 D-17（L880-883）；EP-03（L336-347，`"created_by": "T02"`）；T01 `done_when.evidence`（L1094-1111）。

**现象**：
- D-17 说"rev21 把 EP-03 记在 T02 名下……rev22 改正图纸"，但机器块的 `EP-03.created_by` **没改**，仍是 `T02`（实读机器块：`created_by EP-03 T02`）；`git show 506ee42` 也没动它。
- T01 的 `authority_of` 本来就有 `ledger#main`（L1151），所以"认领这条解析"不需要改任何声明；D-17 没有带来任何机器可判的变化。
- T01 的步骤里没有 recover：C-00…C-12、C-14、C-15，**C-13 被跳过**。T01 的收口证据里也没有 recover。M1-CLOSE-BRIEF §2 要求的 `C-13: recover --root tests/fixtures/replay -> 0`（外加无子命令 -> 3）没有落进图纸。

**T02 的提交会不会因为改 `ledger.py` 被判越界？会，而且 D-17 没改变它。** 实判：`T02 + src/codist/ledger.py -> E_SCOPE_DRIFT`。原因：T02 的唯一 authority 符号是 `ledger_store#recover`，W-07 是 `ledger#main -> ledger_store#recover`（入边），`_contract` 只沿 authority 符号的**出边**认领，所以 `ledger` 永远不在 T02 的 allowed 里。

**这意味着**：如果 T01 的验收不要求 recover 子命令存在，T02 在 C-02 发现没有 recover 时，唯一能改的地方（`ledger.py`）会被自己的门禁挡住。当前代码里 recover 已经存在，所以这一批不会立刻红；但合同没有把"T01 必须先有 recover"变成可验收事实，D-17 就没有真正修掉 D3。

**建议修法**：
1. 把 `EP-03.created_by` 改成 `T01`（与 D-17 的散文一致），并补 `C-13`：`{python} -m codist.ledger recover --root tests/fixtures/replay` -> 0，放进 T01 的 `expected` 与 `done_when.evidence`；无子命令 -> 3 已有 C-09。
2. 在 T01 的 D-06/D-17 shape 里明写"`ledger.py` 的子命令表必须含 `recover`，T02 不得改 `ledger.py`"。
3. 若确实要允许 T02 碰 `ledger.py`，就改声明（把 `ledger` 加进 T02 的可改模块），但那等于承认越界；不推荐。

**定性**：图纸端（改称未落到机器块，且缺收据）。

---

### p1-6 T01 D-18：撤错了行，两个分支的收据都不可执行

**位置**：T01 D-18（L888-889）；正文 L125；`.gitignore` L6/L7。

**现象**：
1. **撤错行**。`ledger/*.lock`（第 6 行）是 `**/ledger/*.lock`（第 7 行）的子集；第 7 行不是冗余，它是唯一覆盖嵌套夹具账本的规则。实查：

   ```
   git check-ignore -v --no-index tests/fixtures/replay/ledger/.lock
     -> .gitignore:7:**/ledger/*.lock
   git check-ignore -v --no-index ledger/.lock
     -> .gitignore:7:**/ledger/*.lock
   ```

   根账本同时命中两条，git 报最后一条（7）。所以"前者覆盖后者"成立，但**冗余的是第 6 行，不是第 7 行**。D-18 让撤第 7 行，正好撤掉唯一管嵌套的那条。

2. **判据不是可确证事实**。"撤掉第 7 行跑一次全量 discover 加 git status：树不脏就撤掉"——`git status` 的"脏"没定义（untracked？ignored？modified？），且图纸自己的写盘步骤（T01 C-02、T02/T03 C-02 都是 `--root tests/fixtures/replay`）会创建 `tests/fixtures/replay/ledger/.lock`（`ledger_store.py:356-358` 的 `_lock` 必建 `ledger/.lock`）。这个锁文件只被第 7 行匹配。只跑 `discover` 可能显示干净，但按图纸跑 e2e 就脏——判据取决于你跑哪组命令，属于自我裁量，不是事实。

3. **两个分支的收据都不够**：
   - "撤掉"分支：要求"在本任务的 must_not 里记明"（L889）。`must_not` 是禁令列表（一串"不得…"），不是证据位；把"实测输出"塞进去语义不对，也没有格式可判。留下的实物只有一份 `.gitignore` 的 diff，而这份 diff 本身让树变脏，撤掉后 e2e 又会生成未忽略的锁文件，`git status` 说不清。
   - "保留"分支：要求"在本图 known-gap 里写明依据"（L889）/"写在这里（正文）"（L125）。`drawing_schema` 没有 `known_gap` 字段；`drawings/**` 在 `forbidden` 里，T01 根本不能改图纸。这个分支没有可执行人，只能由操作员另开一版。

4. 还有一层：T01 + `.gitignore` 本身就被 `scope_drift` 判越界（见 p1-1），而 `.gitignore` 第 7 行正是 T01 在 `fe9bb76` 加的。

**建议修法**：
- 正确的去重是删第 6 行（第 7 行保留），不是第 7 行；或者两条都保留但把第 6 行标成死规则。
- 判据改成可确证的事实：`git check-ignore -v --no-index`（或 `git check-ignore --no-index` 对 `ledger/` 与 `tests/fixtures/*/ledger/` 两组路径），不需要"跑一遍看脏不脏"。
- D-18 若必须保留，作为操作员的单独提交（不进 T01 的任务提交、不进 C-17），并在正文"环境前提"里记依据；不要写进 `must_not`（它不是禁令）。

**定性**：图纸端（撤错对象 + 判据不可确证 + 收据无落点）。

---

### p1-7 T03 C-17 是占位符，且没有任何 X 绑定它

**位置**：T03 D-03（L2078-2081）、C-17（L2266-2273）、`done_when.evidence`（L2292）。

**现象**：

```
{ "id": "C-17",
  "cmd": "{python} -m codist.scope_drift check --diff <提交的 diff> --drawing drawings/DRW-0001.md --task <T0x>",
  "expect_exit": 0 }
```

`<提交的 diff>` / `<T0x>` 是占位符。直接跑会走 `_read_input` 的失败路径 -> `ValueError` -> `exit 3`，不是 0。`drawing check` 不查命令里的占位符，所以能 pass。

另外：T03 的 `expected` 里 X-08 绑的是 C-16；**没有 X 绑 C-17**。C-17 只在 `done_when.evidence` 里出现。也就是说，D-03 这条"本轮最好的自检"没有一条 machine 断言说明它成立。

"第一批的每个提交"也没有定义：若包含 rev22 的图纸提交 `506ee42`，`drawings/DRW-0001.md` 命中 `forbidden`，必红；若包含 docs 提交，`docs/**` 无属主，必红。必须先给出一份"提交 -> 任务"的清单。

**建议修法**：
- 把 C-17 换成可执行的收据：例如 `tests/test_scope_drift_commits.py`（固定列出 `fe9bb76`…、按任务判、断言 0），或一张在派工单里给出的显式表 + 每行一条具体命令；并新增一条 `X-10` 绑定它。
- 明确"第一批"= 哪几个提交、哪个任务；排除图纸/docs 提交。

**定性**：图纸端（收据不可执行、无断言）。

## 3. p2（该改）

### p2-1 T07 的 D6 落点编号：散文写 D-03，机器块是 D-05

**位置**：L22（D6 行）、L74（"T07（D-03 `_read_secret`…）"）、L24（"D-03 在 T06 与 T07 里各有含义"）vs 机器块 L1904（`"id": "D-05"`）。

**现象**：`git show 506ee42` 新增的是 T07 `D-05`（`_read_secret` 的记录键判定）；T07 的 `D-03` 一直是 `tests/test_dsh_bridge.py`。所以散文里的"D-03"指向了错误的交付物，而 L24 拿"D-03 在 T07"当编号习惯的例子也不成立。brief §2 同样写的是 D-03。

**建议**：把散文与 brief 改成 D-05；或把机器块的新交付改回 D-03（但那会与已有的测试文件交付撞号）。**定性**：图纸端（散文与机器块不一致）。

### p2-2 T03 的冒烟号：散文/派工书写 C-14，机器块是 C-17；C-14/C-15 在 T03 是空号

**位置**：L74（"…= C-14"）、T03 D-03（L2078 "（C-14）"）、步骤 C-17（L2270）vs T01 的 C-14（L1080）。

**现象**：编号按任务内唯一是合同接受的（`drawing_task._run_ids` 按任务收集，`expected[].run` 也按任务解析），所以 T01 的 C-14 与 T03 的 C-14 在机器上不冲突。但 T03 的步骤里根本没有 C-14/C-15，只有 C-17；散文却说"= C-14"。人按散文去找 T03 的 C-14 会找到 T01 的能力表测试。T03 的 C-14/C-15 是空号。

**建议**：散文统一写 C-17（或把 T03 的冒烟改名为 C-14，把 T01 的能力表测试挪到空着的 C-13——后者还能顺手补上 p1-5 的 C-13）。**定性**：图纸端（人读路径歧义）。

### p2-3 D-17 的"改正图纸"没有落到 `created_by`

**位置**：EP-03（L336-347）。

**现象**：机器块仍 `"created_by": "T02"`；D-17 的散文说改正了。今天 `created_by` 只被 schema 当字符串校验，不参与 `scope_drift`；但 DRW-0002 的 REQ-43（`E_ENTRY_CREATED_TWICE`）会消费它，届时这张图会自相矛盾。

**建议**：改成 T01，或删掉 D-17 里"改正图纸"的措辞。**定性**：图纸端。

### p2-4 rev22 的签名时间被回填，重复了它自己批判的 rev13 错误

**位置**：`confirmation.at` = `2026-10-22T16:34:14.000Z`（L2355）。

**现象**：账本 seq 38（rev21）的时间是 `2026-10-22T16:35:59.193Z`，seq 39（rev22）是 `2026-10-23T04:28:04.639Z`。rev22 的 `confirmation.at` 比 rev21 的注册还早 1 分 45 秒，比自己的注册早约 12 小时。图纸 L5 自己写"rev13 的签名是假的：只换了哈希，没动 `confirmation.at`"；rev22 的"手工升版三步"（L134）也只换了 `drawing_hash`，没动 `at`。

**建议**：操作员按真实确认时间重签（`at` 改到 rev22 确认时），或在 L134 明说"沿用旧 `at` 是已知妥协"并给出理由。**定性**：图纸端（登记事实不实）。

### p2-5 D-15/D-16 的需求引用没进 scope/traces

**位置**：`scope.req_refs`（L154-163）、T01 `traces.req_refs`（L1128-1135）、`ac_refs`（L1136-1143）。

**现象**：D-15 明写"按 REQ-03"，D-16 明写"REQ-06"，但两处列表都没有 REQ-03/REQ-06；REQ-03 的 AC-05 也不在 `ac_refs`。REQ-42 落地后（DRW-0002 T06）`E_FIELD_NO_REQUIREMENT` 会咬这一口；现在只是靠人看。

**建议**：把 REQ-03/AC-05 加进 scope 与 T01 traces；D-16 的需求引用要么改准（见 p1-4），要么删掉。**定性**：图纸端（可追溯性）。

### p2-6 D-15 的 31/31 没有角色映射，X-08 只验"非空"

**位置**：D-15（L868-871）、X-08（L936-940）。

**现象**：`_CAPABILITIES` 目前 10 条；31 个类型里 21 个走默认。"逐个登记发起者"不说各自是谁。`reqdiscuss/codist/REQUIREMENTS.draft.md §3.3` 有"validator 3 / worker 3 / reviewer 1 / supervisor 其余"，但那是讨论记录，不是 PRD 权威；PRD REQ-03 明说"正文不枚举角色与事件的对应关系"。X-08 只断言"返回非空"，所以把 21 个全登记成 `{supervisor}` 也能过——那等于把默认值显式化，D2 的"漏登记立刻拒绝"只在未来漏登记时起作用，对这张图的 31 行内容不构成证明。现有测试又要求 `loop.started`/`loop.stopped` 能以 supervisor 追加（见 p1-3）。

**建议**：在 D-15 里给出 31 行映射（或指向一个可判的权威），X-08 至少对"3 个 validator 组 / 3 个 worker 组 / 1 个 reviewer 组 / 其余 supervisor"分别断言，而不只是非空。**定性**：需求端 + 图纸端（缺权威映射）。

### p2-7 T06 X-02 的"干净克隆"没有被 C-12 真正执行

**位置**：T06 X-02（L1764-1767）、C-12（L1816-1822）。

**现象**：C-12 的命令是 `{python} -m unittest tests.test_cli_exit`，当前工作区里 `ledger/HEAD.json` 存在（167 字节，`.gitignore` 第 8 行忽略但文件在）。`test_cli_exit.copy_root` 复制的是 `ROOT/"ledger"`（`test_cli_exit.py:36-40`），所以它会带着 HEAD.json 跑；"没有 HEAD.json 的干净克隆"这个条件没有被这条收据触发。我在干净克隆里跑过全量（400 OK，`HEAD.json` 不存在），但那是我的额外动作，不是 C-12 的证据。

**建议**：C-12 改成在 `git clone` 到临时目录后跑（或加一条 `tests/test_cli_exit.py` 内的断言证明"夹具自己造 HEAD"而不依赖复制源）；否则 X-02 的"干净克隆"只是措辞。**定性**：图纸端（收据不覆盖断言）。

### p2-8 `prd_consistency.LEDGER_CODES` 是另一份账本草表，D-16 没提

**位置**：`src/codist/prd_consistency.py:22-24`；T01 `import_only`（L1181）。

**现象**：硬编码 `{"E_LEDGER_MISSING","E_SEGMENT_TAMPERED","E_HEAD_MISMATCH","E_USAGE","E_CAPABILITY"}`。加 `E_LEDGER_BUSY` 后这里缺一项；如果哪天 PRD 文本引用 `E_LEDGER_BUSY`，`prd check` 会报 `E_REQ_REF_UNKNOWN`。而 `prd_consistency.py` 在 T01 的 `import_only` 里，T01 只能改 import 行，改这一行会被规则 ④ 判越界。D-10 还说"码表只在一处"（R4），这里已经是第二处。

**建议**：让 `prd_consistency` 从 `ledger_codes.LEDGER_CODES` 派生（需要一次代码改动，得给它属主），或把 `E_LEDGER_BUSY` 同步写进去并把 `prd_consistency.py` 从 T01 的 `import_only` 里移出/单列。**定性**：图纸端 + 代码现状。

### p2-9 D-18 的证据落点不一致

**位置**：D-18（L889：撤掉→"本任务的 must_not"；保留→"本图 known-gap"）、正文 L125"写在这里"、brief §2"图纸 known-gap"。

**现象**：`drawing_schema` 没有 `known_gap`；`must_not` 是禁令列表，不是证据位置；正文在 `drawings/**` 里，任务不能改。must_not / 正文 / known-gap 三种说法没有一个是 T01 能写、且格式可判的。

**建议**：统一到"操作员在正文『环境前提（已知缺口）』记一行 + 附 `git check-ignore` 输出"，不进任务收据。**定性**：图纸端。

### p2-10 "第一批的每个提交"没有清单

**位置**：T03 D-03（L2081）、C-17（L2271）。

**现象**：若把 `506ee42`（rev22 图纸提交）或 docs 提交算进"第一批"，`drawings/**` 命中 forbidden、`docs/**` 无属主，C-17 必红。brief §4 的顺序里还有"DRW-0002 出了、三路评审过、注册"等提交，都不属于任何 T0x。

**建议**：在 T03 D-03 里列出"提交 hash -> 任务"的表（或让收据脚本只跑白名单里的 hash），并明确排除图纸/docs/账本提交。**定性**：图纸端。

## 4. p3（可议）

1. **T05 D-04 的 ⑧⑨⑩ 没有 X**：D-04 列了十条断言，X-01 只说"①—⑦ 全绿"，X-04 补了④⑤ + D-06；⑧删除、⑨T02 判 `test_ledger.py`、⑩`SCOPE_CODES` 恰好 2 个，没有 machine 收据。rev22 顺手可以补一条 X，但这不是本稿新增的缺陷。
2. **`new file mode` 只信 diff 头**：按合同"判据是 `new file mode` 这一行本身"，一份手写 diff 可以给已存在路径加 `new file mode` 而放行。输入约定是 `git show` 输出，所以是已知取舍；建议在正文点明"不防伪造 diff"。
3. **D-06 用"message"，finding 字段是 `detail`**：`_finding` 产出 `detail`，CLI 打印 `detail`。措辞统一一下，测试断言别找错字段。
4. **T03"13 步"已过时**：L72 说"它 13 步里有近一半是别人的收据"，rev22 加到 15 步。改正文。
5. **D-10 仍枚举 4 个码**：L841 只列四个，D-16 说 4→5；同一份图纸里两处数字，D-10 自己还说"数字别抄进图纸"。建议 D-10 改成"见 `ledger_codes.py`"，D-16 只写增量。
6. **`tests/test_ledger_recover.py` 的属主是 `ledger`，不是 `ledger_store`**：按 REQ-51 最长前缀，`test_ledger_recover` → `ledger`（T01）。T02 目前不需要改它；若哪天要改，会被判越界。可接受但记一笔。
7. **T01 的 `authority_of` 没有 `ledger_store#append`**：D-04 改的是 `Ledger.append`。规则按模块判，所以不影响 gate；但与"属主按符号分"（L64）的措辞不一致。
8. **D6 的审计症状对不上**：brief §1 写"实测 `E_DSH_UNREACHABLE: ValueError: missing or ambiguous browser-session record`"，但当前代码 `dsh_bridge.main` 把 `_read_secret` 的 `ValueError` 统一转成 `BridgeError(AUTH, ...)` → `E_DSH_AUTH`。实跑真实凭据：

   ```
   $ python -m codist.dsh_bridge new ... --base 127.0.0.1:9
   E_DSH_AUTH: DSH credentials unavailable
   ```

   真实凭据确实是 `kind: grant`（只看了结构行，未读 secret）。所以 D6 的根因（只认 `kind: client-connection`）成立，但它"已经报成 AUTH"——D-05 的"键名不对是 AUTH 不是 UNREACHABLE"是现状，不是要修的东西。X-03 今天就能过。建议把 D-05 的收据重心放在"两种 kind 同 cookie"，别再拿"不是 UNREACHABLE"当新增证据。
9. **`capability.denied` 仍未实现**：REQ-03 第二句"被拒的发起动作本身也留痕"没有落点（`append` 拒绝时不写事件）。它不在 brief §1 的 11 条欠账里，但 D-15 声称按 REQ-03 修表，会让读者以为 REQ-03 已清。建议在"不做什么"里点名留给哪张图。
10. **REQ-49 在第二批没有任务**：rev22 说"本图不解决"（L132），但 brief §3 的 DRW-0002 九行里没有 REQ-49；§5 判据 7 却要求"无 PYTHONPATH 也成立"。这是计划缺口，不是 rev22 的缺陷，收口时要回答。

## 5. 确认项（查过且成立）

- **D1 是真的**：`git diff --cached` 对空新文件只发 `new file mode` + `index`，没有 `---/+++`（我在临时仓库里实测）。`scope_drift.py:143` 的 `is_new = old_seen and old is None` 正是按 `--- /dev/null` 判；T01 的 `.gitkeep`/空 `current.jsonl`、T04 的空 `.gitkeep` 都被判"修改"。T05 D-05 的落点与描述准确。
- **D2 是真的**：`allowed_roles("not.a.type") == frozenset({'supervisor'})`；`EVENT_TYPES` 31 个；`_CAPABILITIES` 10 个。
- **D3 是真的**：T02 的 `31d1d34` 改了 `src/codist/ledger.py`；`scope_drift` 判 T02 + `ledger.py` 为 `E_SCOPE_DRIFT`，且 D-17 之后仍然如此（规则②只沿 authority 出边）。
- **D4 是真的**：`d8214ef` 只改了 `unlink(missing_ok=True)` 与白名单一行；反向判为 2 条 drift。
- **D5 是真的**：`LedgerBusy` 没有覆盖 `code`，继承 `LedgerError` 的默认 `E_SEGMENT_TAMPERED`；持锁跑 `ledger rotate` 得到 `E_SEGMENT_TAMPERED` + exit 2。注意 `LedgerError.__init__` 会 `spec(code)` 先校验，所以 D-16 的"加码 + 改 `LedgerBusy`"必须同一提交，不能只改 `LedgerBusy`。
- **D6 的根因成立**：`_read_secret` 过滤 `value == "client-connection"`（`dsh_bridge.py:146-151`）；真实凭据是 `kind: grant`。但失败码已经是 `E_DSH_AUTH`（见 p3-8）。
- **`prd/**` 下的空新文件仍然会被拒**：`_judge_file` 先判 forbidden（`scope_drift.py:243`），再判 `is_new`（`:247`）；合成 diff 实判 `prd/EMPTY.md` → `E_SCOPE_DRIFT`（"文件命中 forbidden"）。D-05 不会打开这个口子。
- **摘要按字符不按字节说清楚了**：D-06（L1566-1569）明写"≤60 字符（按字符不按字节），换行与制表替换成空格"。现状 `_judge_file` 的 `detail` 只有固定文案、不含行内容，所以 D-06 是新增能力而不是修文案；X-04 要新增一个能证明"摘要出现且 ≤60"的夹具。
- **编号按任务内唯一是机器接受的**：`drawing_task._run_ids` 按任务收集；T06 的 `C-12` 与 T01 的 `C-12` 不冲突；`expected[].run` 在任务内解析。撞号只在散文层面造成歧义（p2-2）。
- **T01 X-08/C-14、X-09/C-15 的引用在本任务内可解析**，且都在 `done_when.evidence` 里；`drawing check` 因此 pass。
- **T03 X-08 的 C-16 可解析**；C-17 只在 evidence，无 X（p1-7）。
- **`E_LEDGER_BUSY` 的码表计数只有一处测试硬断言**：`tests/test_ledger_codes.py:15-17` 精确等于 4 个；它归 T01（`ledger_codes` 属主），D-16 也点名要它兜底，可改。`tests/test_drawing_codes_have_fix.py` 的 48 是图纸码表，不受影响。
- **v22 的机器块没动 PRD 钉版本**：`prd.rev 8` + `38f4e15c…` 与磁盘 PRD 一致；11 个模块、24 条 wiring 未变；`forbidden` 未变；`milestone` 仍是 M1。
- **400 条测试全绿，干净克隆也全绿**（无 `ledger/HEAD.json`）；`drawing check`、`prd check`、`sources`、`milestones`、`plan --check` 都退出 0。**测试绿不等于合同对**——这次 6 条缺陷全部是在测试绿的情况下被外部审计抓到的，rev22 这 4 个任务的 p1 也是同样性质的。

## 6. rev21 遗留：哪些是故意推迟的

| REQ | rev22 处置 | 第二批（DRW-0002） | 判断 |
|---|---|---|---|
| REQ-03 | D-15 只补表 + 未知为空 | 无 | **半覆盖**；`capability.denied`（REQ-03 第二句）无人认领 |
| REQ-05 | 不做 | T08 `doctor`/`portability` | 故意推迟 ✓ |
| REQ-20 / AC-30、REQ-46 | 不做 | T03 | 故意推迟 ✓ |
| REQ-37 | 不做 | T01（必须第一个收口） | 故意推迟 ✓ |
| REQ-41 | 不做；PRD rev9 由操作员在 T07 后写 | T07 | 故意推迟 ✓ |
| REQ-42 | 不做 | T06 | 故意推迟 ✓ |
| REQ-43 | 不做 | T02 | 故意推迟 ✓ |
| REQ-44 | 不做 | T04 | 故意推迟 ✓ |
| REQ-45 | 不做 | T05 | 故意推迟 ✓ |
| REQ-49 | 不做（L132"本图不解决"） | **无对应任务** | **计划缺口**，收口前要补一个归属 |

另外两笔 rev21 遗留、rev22 该修而没修：
- **签名回填**（p2-4）：rev21 的 `confirmation.at` 没动，rev22 又沿用；这是"重签"没做到，不是 M1 欠账，属于图纸自身的登记事实。
- **D3/D4 只做了名义修复**（D3 → p1-5，D4 → p1-1/p1-2）：D3 的 `created_by` 没改、D4 的 T04 一半没属主。这两条是审计 §1 明确要求本轮修的，不能算"故意推迟"。

---

**一句话给派工**：D1 与 D5 的修法基本可照抄；D2 要把 `append` 的码和 31 行映射补实；D3/D4 先把属主与收据对齐再谈施工；D6 的代码改动最小，但文档那一行得换人。**在这四条改掉之前，C-14/C-17 不是自检，是自伤。**
