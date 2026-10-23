# DRW-0002 rev5 独立评审（第三路 DSH，只读）

**结论：不能派。** rev5 的 hash 与账本 seq 49 对得上，跨图三张表也确实补齐了；但证据面（至少 10 条 manual AC 没有人工记录、AC-65 与全量 discover 当前就红）、注册链的属主/顺序、`@1` 自举的复验仍未闭环，按现合同施工到 T01/T02 就会卡住。

核对口径：`drawing_hash` 重算 = `e1336d8b…`，REGISTRY rev5 @ `2026-10-23T13:24:08.560Z`，账本 seq 49；PRD 实际为 **rev10**（`a65c4e07…`，`prd/REGISTRY` seq 45），任务书里的“rev9”是旧口径。工作树我只读；`git status` 里只有任务书自身 `M` 与 codex 的 rev5 评审文件，`docs/PROGRESS.md` mtime 仍为 21:13。

## 0. 机械基线（本机可复跑）

```
$env:PYTHONPATH='F:\codist\src'; E:\python\python.exe ...
  -m codist.plan --check                         -> 2  (docs/PROGRESS.md 与派生结果不一致)
  -m unittest discover -s tests -t .             -> Ran 446, FAILED (failures=1)
                                                    失败项：tests.test_cli_exit.test_clean_copy_commands_succeed
                                                    （command=('codist.plan','--check')，rc 2）
  -m codist.milestones check                     -> 0
  -m codist.milestones propose --prd prd/PRD-0001.md -> 2  (argparse: unrecognized arguments: --prd)
  -m codist.drawing check --stage list drawings/DRW-0002.md -> 0
  -m codist.drawing check --stage list drawings/DRW-0001.md -> 0
```

事实面：src 33 个模块、tests 33 个测试文件、`DRAWING_CODES` 48 个；`scope_drift.py` 539 行、`drawing_schema.py` 400 行；`ledger/HEAD.json` 存在，`ledger/snapshot.json` 不存在，src 里除 `drawing_arch` 的同名字段外没有 snapshot 读取实现；`EVENT_TYPES` 31 类，无 `milestone.closed`；`OWNERS.json`、`docs/DRAWING-CODES.md`、`docs/PORTABILITY-EXEMPTIONS.json`、`tests/fixtures/portability/leaky`、`dispatch/M1` 均不存在；`.tmp-secret.txt` 43 B、`.gitignore:10` 忽略、`git log --all` 无记录；被跟踪文件中带盘符的为 **21 个文件、100 处**（不是 67 处/28 个文件）。

## 1. 上一轮 16 条 p1 是否闭环

| # | 上一轮 p1 | 状态 | 事实/依据 |
|---|---|---|---|
| 1 | 自举与签署顺序 | **未闭环** | `dry-run.md` 确在 `confirmation.at`（13:24:00Z）之前（13:16:43Z），形式顺序成立；但记录对象是 **rev2/rev3**，`dry-run.md:5` 明写“只读干跑 rev2”，`:52` 结论是“允许签署 rev3”；签的是 rev5。rev3→rev4 的注册产物只差 revision/hash，rev4→rev5 只差两条 assert 字符串，仍属事后补前提 |
| 2 | T07 用了 REQ-58 | **已闭环** | T07 D-01 改回 `E_STEP_USES_LATER_ENTRYPOINT`（`:184`），`must_not` 明确不实现 REQ-58（`:2634`）；W-07 负例首行正确 |
| 3 | 码表 48→51 冲突 | **机制闭环，收据未闭环** | PRD rev10 的 AC-35/REQ-25 已改成“规模由代码闭集常量决定”（`prd/PRD-0001.md:1183,394`）；T01 D-04 预登记终态码。但 `tests/test_drawing_codes_have_fix.py:11` 仍读 `reqdiscuss/codist/DRAWING.draft.md`、`:35` 仍硬编码 `== 48`；T01 的交付物/声明没列这个测试文件，C-04 在改码后必红 |
| 4 | 18 模块 > 15 | **部分** | DEC-07 四要素齐全（owner/到期日=rev24/capability_ref/理由，`:350`）；但 18 只是本图模块表，模块并集是 23（0001 的 11 + 本图 18 − 6 去重），仓库实际 33；REQ-27 的例外只按 18 登记，没解释 23/33 |
| 5 | 跨图属主对账 | **表已闭环，派生未闭环** | 4 符号/6 模块/4 入口三张表与 0001 rev23 实测完全对得上（`:357-377`），`dsh_bridge` 已正确排除符号重叠；但 `owner_of` 没有图纸作用域（见 p1-5），当前 6 个模块双属主 |
| 6 | AC-02 无人认领 | **未闭环** | scope/traces 已加（`:452,3070`）；但机器半空转（无 snapshot 实现）、人工半无文件（`dispatch/M1` 不存在）；同时 AC-29 被换出，M1 的 41 条 AC 仍只覆盖 40 条 |
| 7 | 10 条先红步骤进 evidence | **已闭环** | 10 条移出机器块，另立「先红回执」（`:243-258`）；各任务 `done_when.evidence` 全是 expect 0/2 且与命令匹配，没有 expect 1 |
| 8 | 三条 L1 门禁没交付 | **未闭环** | AC-29 只记 DEC-11；AC-65 的 C-13 存在但空转/脏树（见 p1-2）；`dispatch/M1/manual.jsonl` 仍不存在，T04 只定义格式不交付文件 |
| 9 | M1 L2 死锁 | **未闭环** | DEC-10 是政策（`:1924-1928`），`EVENT_TYPES` 仍无 `milestone.closed`；0003 的引导期豁免没有任何 0003 夹具或 C 验证 |
| 10 | 声明机制不可用 | **部分** | `modified` 换成 `AGENTS.md:10`（实测第 10 行就是盘符），OWNERS 补到 25 条；但 `writes` 与 OWNERS 互斥、`OWNERS.json` 无写者、T10 的 receipt 新文件用 `writes`（见 p2） |
| 11 | `.tmp-secret.txt` | **处置闭环** | 43 B、未跟踪、`.gitignore:10` 命中、`git log --all` 为空；DEC-05 写成 operator 动作与 M1 收口阻塞条件 |
| 12 | 事实性残留 | **部分** | T03 已 12 条 DEC；但 `:9` 仍说“rev3 是……前滚稿”，`:86` 改成不可证的“rev1…revN”，`:2762` 仍写“本图新增的 8 条 AC”，`:1884` 仍写 67 处/28 文件 |
| 13 | 码表测试读 `reqdiscuss/**` | **未闭环** | 同 #3：文档可移，但测试文件 `tests/test_drawing_codes_have_fix.py:11/35` 未进任何交付物或声明 |
| 14 | `portability --all` 必红 | **未闭环** | 实测 21 个被跟踪文件、100 处盘符；docs/AGENTS 的 35 处可清理，但 `dispatch/**` 61 处、`reqdiscuss/**` 1 处、tests 3 处不在“代码/夹具豁免”的明确排除规则里；D-03（`:2374`）只说豁免表，没说 `dispatch/**`/`reqdiscuss/**` 扫描排除 |
| 15 | 干净副本 12 条失败 | **未闭环** | `:406` 只写“不归本图，交接 rev24”，没有 DEC 的 owner/到期条件；当前工作树已有 1 条失败（`test_cli_exit` 的 `plan --check`），T01 C-06 不是等到干净副本才红 |
| 16 | AC-29 `propose --prd` 退 2 | **已登记移交，未修** | 实测退 2；DEC-11 记了事实与 rev24 动作，但没有写“AC-29 要进 rev24 的 scope/traces/task”，L0 仍缺它 |

**12 条 DEC 是否自洽：** 结构上自洽——12 个 id、五段齐全、引用不悬空；事实与可执行性上不自洽：DEC-03 的“T01 在 @2 下补验”没有对应 C；DEC-04 的 33→23 派生/10 进表与实测 22/11（新增后 31/16）不符；DEC-05 的 67/28/17 与实测 100/21 不符；DEC-07 的 18 与模块并集 23 不符；DEC-08 写“rev3 已照此办”而对象是 rev5；DEC-10 的 0003 豁免无夹具；DEC-11 未写 L0 认领；DEC-12 只覆盖 AC-02，未覆盖同图另外 9 条 manual AC。

## 2. findings

| # | severity | 位置 | 现象 | 依据 | 建议修法 |
|---|---|---|---|---|---|
| 1 | **p1** | `drawings/DRW-0002.md:266-289,355,404,1976`；`prd/PRD-0001.md:852,1201,1213,1222,1396,1489-1520,1586` | 0002 scope 内 10 条 manual AC（AC-02/33/34/37/54/57/58/59/60/61）只有 AC-02 有 DEC-12 的人工半；其余 9 条在映射表里拿 unit test 当收据。AC-72 L1 明写“每条 manual AC 必须有人工判定记录（谁、何时、依据链接），没有记录即未验证”；`dispatch/M1/manual.jsonl` 不存在，T04 的 `created` 也没有它 | AC kind 从 PRD rev10 取；`Test-Path dispatch/M1` = False；T04 D-03（`:1976`）只定义格式 | 建一张 12 条 manual AC 表（含 0001 的 AC-05/07），每条有 owner/到期日；T04 把 `dispatch/M1/manual.jsonl` 放进 `created`；把 AC-33/34/37/54/57/58/59/60/61 的收据从 unit test 改成 manual record（或明确 machine 半 + 人工半两栏） |
| 2 | **p1** | `DRW-0002.md:84,137,175,407,3160,3317,3376` | 当前 `plan --check` 退 2；`discover` 446 条 1 失败（`test_cli_exit` 的 `plan --check`）。`docs/PROGRESS.md` 是 tracked 文件、最后写于 21:13，而 rev3/rev4/rev5 在 21:22:06/21:22:54/21:24:08 注册后过期；T01 C-06、T04 C-04、T06 C-06 都在 T10 之前跑，必红。T10 C-13 先 `plan --write` 再 `--check`：写 repo 就改了未声明的 `docs/PROGRESS.md`（T10 的 `writes` 只有 `receipt.md`），写副本则 AC-65 的字面命令 `plan --check` 在真仓库仍红；而 `:407` 明说“本图不手改进度表” | 命令实测如上；`git ls-files docs/PROGRESS.md` 命中；账本 seq 47-49 | `docs/PROGRESS.md` 进 OWNERS + T01（或 T10）的 `writes`，在 T01 的 C-06 前跑一次 `plan --write`；C-13 在真实仓库跑字面 `plan --check`（`--write` 允许，但必须声明）；否则把 T01/T04/T06 的 full discover 收据移到 T10 之后并说明 |
| 3 | **p1** | `DRW-0002.md:69,74,297,314,1210` | T01 的 `drawing#validate_machine` 挂点要在 `drawing#main` 里接 `declarations/checklist/decision/drawing_relations/prd_revision/ownership`；后四个模块分别在 T04/T03/T07/T05/T02，而 T02–T09 只依赖 T01。后置任务又不能改 `src/codist/drawing.py`（模块 `drawing` 的 `path_prefix` 归 T01，规则①“一个模块只许一个任务”）。结果 T01 的 C-02 要么 ImportError，要么挂点为空、后置检查永远不执行 | EP-01 调用链（`:297`）；T01 D-03（`:74`）；规则①（`:314`） | 把挂点做成显式注册表：T01 定义 `CHECKS`/`register()`，各任务在自己的模块里注册，`drawing.py` 用延迟导入/包扫描；或把 EP-01 全链接线放到 T10 并给 T10 一个 `drawing.py` 的 `modified` 声明；否则重排依赖，T01 只做结构与闭集，T10 做全链 |
| 4 | **p1** | `DRW-0002.md:383,400,413,1109,1147,1333-1343` | rev5 是旧校验器（src 里没有 `E_DECL_*`）注册的，seq 49；C-02 对 rev5 的复验在 `@1` 下不判闭集，C-03 只跑 `--stage list`（`:1147`），全图没有任何 C 把 rev5 的机器块当 `@2` 验。`contracts` 又写 `codist/drawing` v2 breaking（`:1333`），而块 `schema` 仍是 `codist/drawing@1`（`:415`）。负例夹具（`unknown-key.md` 等）没有写 `@2`；按 `@1` 兼容，它们不会触发 `E_DECL_UNKNOWN` | `grep -r "E_DECL" src` = 0；REGISTRY rev5；当前 `schema` | T01 交付 `@2` 后，加一条 C 把 rev5 的机器块复制成 `@2` fixture 跑 full（或直接注册 rev6 `@2` 作为派工对象）；负例夹具明确 `@2`；C-03 改成 full check（保留“旧图在 @1 下仍通过”的断言，但必须真的跑 full） |
| 5 | **p1** | `DRW-0002.md:42,314,368,1399,1854` | 规则①“一个模块只许一个任务”+ 模块集合取两图并集；当前 0001 rev23 与 0002 对 `drawing/dsh_bridge/ledger/ledger_core/prd/scope_drift` 6 个模块各有任务（0001 T06/T07/T01/T01/T01/T05；0002 T01/T06/T09/T09/T08/T02）。DEC-01 说“rev24 让出”，但 rev24 在 0002 之后，T02 的 C-01 在 rev24 前无法绿；若限定本图，又与“仓库级 OWNERS/两图并集”矛盾 | 两图 `authority_of` 逐项比对；`DEC-01`（`:1854`） | `owner_of(drawing_id, path)`：①只在本图任务里判；跨图任务只作历史证据（这正是 DEC-01 的“只保留历史 revision 的证据权限”）。T02 的 C-01 加“两图同名模块不冲突、跨图不参与派生”的断言；或者先做 rev24 再派 0002 |
| 6 | p2 | `DRW-0002.md:321,1527-1573,2524-2532` | `:321` 写“`writes` 不许认领……`OWNERS` 表里的路径”；T06 的 `writes` 恰好是 8 份 OWNERS 文档（`docs/**`），T02 的表里这 8 份都在。按字面，T06 的 portability 工作全部 `E_SCOPE_DECL_INVALID`；按 AC-78，只有 `src/**` 与模块测试被禁，OWNERS 文档本应由 `writes` 声明 | `:321` vs `:2524-2532`；AC-78（`prd/PRD-0001.md:1641`） | 把 `:321` 改成“不得认领其它任务在 OWNERS 里的路径”，或把 T06 的 8 份 docs 改成 `modified` 的整文件区间；AC-78 的收据要能证明 OWNERS 文档可由所有者 `writes` |
| 7 | p2 | `DRW-0002.md:317,1372,1527-1701,3153,3376,174,999,2463` | `OWNERS.json` 被规则④定为校验器产物、任务声明即拒（`:317`），但 T02 D-02 把它列为交付物（`:1372`），T02 的 `created/writes` 都没有它，rev5 又早于 T02——0002 完工后它仍不存在。T10 的 `receipt.md` 是新文件却用 `writes`（`:3376`），违反“新文档走 created”；`tests/fixtures/portability/leaky` 被 C-05 的 `--root` 引用，但 T06 的 `created` 没有它 | `Test-Path OWNERS.json` False；`Test-Path .../leaky` False；T02 `created` 清单一览 | 给 `OWNERS.json` 一个合法写者：要么 T02 写并把它从规则④移出，要么规定校验器在首次 full check 时物化并加一条 C；T10 receipt 改 `created`；T06 的 `created` 补 `tests/fixtures/portability/leaky/`；新入口级测试（`test_declaration_model` 等）要么各任务进 `created`，要么把 T02 前置于 T04/T08/T10 |
| 8 | p2 | `DRW-0002.md:2961,3000,2776` | AC-02 的机器半要“造 `ledger/snapshot.json` 再删/改坏”，但 src 里没有 snapshot 读取路径（`grep snapshot src` 只命中 `drawing_arch.py:40` 的字段），`ledger/snapshot.json` 也不存在；测试只能证明“删掉一个没人读的文件，读面结果不变”，是空转。`ledger/**` 还是本图 `forbidden`，在真仓库造它本身就越界 | `grep -r snapshot src`；`Test-Path ledger/snapshot.json` False；T09 `must_not`（`:3000`） | 把 AC-02 指向真实的缓存 `ledger/HEAD.json`（AC-07 用的就是它），或在 T09 真实现 snapshot 读取；若 PRD 的文件名确实写错，把它记成 DEC 并写明在 PRD 侧修，而不是用“造一个没人读的文件”充当机器半 |
| 9 | p2 | `DRW-0002.md:1884,2374,393` | DEC-05 写“67 处盘符（28 个文件里的 17 个属判定面）”，实测是 21 个被跟踪文件、100 处；docs/AGENTS 35 处可清理，但 `dispatch/**` 61 处、`reqdiscuss/**` 1 处、tests 3 处都不在 D-03 的“代码/夹具豁免表”规则里。`:393` 说 `dispatch/**` 冻结不判，但 D-03 的 `--all` 文件集是 `git ls-files`，没有写明这个排除 | 我跑的 git ls-files 扫描（21 文件/100 处）；D-03（`:2374`） | 在 D-03 里明确 `--all` 的排除集合（`dispatch/**`、`reqdiscuss/**`）并让 C-04 能复跑；豁免表只用于代码/夹具。DEC-05 的 67/28/17 改成实测值或不写数字 |
| 10 | p2 | `dry-run.md:3,5,52`；`DRW-0002.md:9,1910` | 干跑记录对象是 rev2/rev3，结论是“允许签署 rev3”；签的是 rev5。`DRW-0002.md:9` 仍以 rev3 自述“前滚稿、相对 rev2 改了十二处”，`:1910` 写“本图 rev3 已照此办”。AC-60 的门禁只判“文件存在 + 缺口有处置”，不会发现对象错位；`dry-run.md:52` 的“12 条落合同、4 条转 DEC”与它自己表里的 9 行 DEC 引用也不符 | `dry-run.md` 全文；REGISTRY 三次注册时间；rev3→rev4/rev4→rev5 的产物 diff | 要么补一份 rev5 的干跑/增量干跑记录并改掉所有 rev3 自述，要么明确“rev5 相对 rev3 的 delta 已由同一批缺口处置覆盖”并把它写成可复核的 delta 表；`dry-run.md` 的 16 条处置与 DEC 引用逐条对齐 |
| 11 | p2 | `DRW-0002.md:2183,2209,1924-1928` | AC-30/AC-62 的字面 verify 都是 `{python} -m codist.milestones check`（已退 0），而 T05 的新门 `E_MILESTONE_NOT_READY` 在 `prd_revision#check_milestone`；L1 复跑 AC-30/62 不会碰到新门。DEC-10 的“只对 DRW-0003 豁免”没有 0003 夹具，T05 的三个夹具是 stale/early/unknown，X-04（`:2209`）却断言“0003 在同样条件下放行” | PRD AC-30/62；`milestones check` 实测 0；T05 D-04 | AC-30/62 的收据要么改成能穿过新门的命令（需改 PRD/AC，走 operator），要么在 T05 里显式说明“AC-30/62 只证明旧门”；补 `tests/fixtures/prd-revision/close-bootstrap/`（DRW-0003）并让 C 真跑豁免 |
| 12 | p2 | `DRW-0002.md:42,65,1878` | 模块并集 23（0001 的 11 + 本图 18 − 6），仓库实际 33；DEC-07 只按 18 登记例外。DEC-04 的“33 个测试文件里 23 个按规则②派、10 个派生不到（11 份既有 + 5 份新增）”与实测不符：现有 33 个里 22 个派生、11 个进表；新增 14 个里 9 个派生、5 个进表；完工后是 47 → 31 派生 / 16 进表 | 我用两图模块并集跑的派生脚本；`:1878` | 把 DEC-04 写成 47 → 31/16（或让测试从集合派生、不写死）；DEC-07 的“18”改成“本图 18 / 并集 23”，并说明 23 是否也越 REQ-27 的 15、越线例外覆盖哪一个 |
| 13 | p2 | `DRW-0002.md:2604,2610,2700` | AC-61 要求 `kind: baseline` 任务走 completed→reviewing→accepted、`must_not` 含“不得改实现”；全图没有 baseline 任务，T07 的三个夹具（step-uses-later/entrypoint-created-twice/module-unreachable）也没有 baseline 夹具，但 X-01 断言“baseline 缺 must_not 被拒” | T07 D-03/D-04；AC-61 manual（PRD `:1484`） | 加一份 baseline 夹具（含 `must_not` 正反例），并把 AC-61 的人工步骤写成 manual record；否则 AC-61 只有 kind 闭集，没有状态链 |
| 14 | p3 | `DRW-0002.md:2762` | “本图新增的 8 条 AC”与 T08 的 6 条 traces（AC-38/39/57/68/69/76）不符；这是上一轮“事实性残留”的同类 | T08 traces；`:2762` | 改成 6 条，或按实际新增测试数写 |
| 15 | p3 | `DRW-0002.md:86,1141,1417`；`tests/test_drawing_codes_have_fix.py:11,35` | `rev1…revN` 不是可证事实（实际 rev1–rev5）；X-02 断言“事件数不变”但 `run: C-02` 只是一条 `drawing check`，没有前后计数收据；T02 X-04 仍写“有主路径被 `forced` 认领”，而 `forced` 已从闭集删除；测试文件仍读 reqdiscuss + 硬编码 48 | 账本 seq 43-49；`:321`；测试文件 | 改成实际的 rev1–rev5（或“账本中已注册集合”由测试断言）；给事件数断言一条真正的收据（前后 `ledger verify --full` 计数）；X-04 改成“有主路径被 `writes` 认领”；测试文件改读 `docs/DRAWING-CODES.md` 并从常量派生 |

## 3. 判四件事（直答）

**1. 合同自洽：形式上成立，实质上有三个断点。** 10 个任务、64 条 C，每条恰好一条命令和整数 `expect_exit`；`scope.req_refs` 与 `tasks[].traces.req_refs` 并集都是 24，`scope.ac_refs` 与 traces 并集都是 30；8 个入口、22 条 wiring、18 个模块都有 wiring 且创建者唯一；`declarations` 用到的键全在 21 键闭集内。断点是：注册链把后置检查器塞给 T01（p1-3）、`@1` 自举没有 `@2` 复验（p1-4）、`writes`/OWNERS/`OWNERS.json` 三个机制互相打架（p2-6/7）。

**2. 覆盖：REQ 全覆盖，AC 仍差一条。** M1 32 条 REQ 全部有图认领（0001 9 条 + 0002 23 条 + REQ-01）；0002 的 24 条 REQ/30 条 AC 与 traces 完全相等，没有 M2 的 REQ 混入；但 0001（10 条 AC）+ 0002（30 条）的并集仍是 40/41，缺 **AC-29**。上一轮缺的是 AC-02，这一轮 AC-02 进来了、AC-29 出去了，L0 的红只是换了个位置。

**3. 跨图三张表对得上，但派生规则没落地。** 符号 4（`drawing#main`/`prd#main`/`scope_drift#check`/`ledger#main`）、模块 6、入口 4（EP-02/05/07/08 ↔ EP-06/07/08/01）逐项与 0001 rev23 对得上；`dsh_bridge` 只有模块重叠、无符号重叠也正确；W-20/W-21/W-11/W-03 的让出对象正确。缺的是：`owner_of` 没有 `drawing_id` 参数，当前两图对 6 个模块各有任务，按本图自己的规则必须报冲突；DEC-01 的“rev24 让出”是承诺，不是 0002 完工时已成立的事实。

**4. AC-02/AC-29/AC-65 逐条判定：**
- **AC-02：机器半不成立。** 没有 snapshot 读取实现，`ledger/snapshot.json` 不存在，造/删它不改变读面；人工半也没有 `manual.jsonl`。
- **AC-29：移交已登记，但 L0 仍缺。** 命令实测退 2；DEC-11 只写“rev24 修 `--prd` 并复跑”，没写 AC-29 要进 rev24 的 scope/traces/task；0002 完工后 M1 L0 仍是 40/41。
- **AC-65：不成立。** `plan --check` 当前退 2；T10 的 C-13 要么写未声明的 `docs/PROGRESS.md`、要么在副本自证；全量 discover 在 T01 就红，而 T10 在最后。

## 4. 0002 完工 + 001 rev24 后 M1 还差什么

1. **L0**：AC-29 仍无图认领（0002 30 + 0001 10 = 40/41）；rev24 必须把 AC-29 加进 scope、traces 和某个任务，并修 `milestones propose --prd`。
2. **L1**：12 条 manual AC 都没有人工记录——0002 scope 的 10 条（02/33/34/37/54/57/58/59/60/61）+ 0001 的 AC-05/07；`dispatch/M1/manual.jsonl` 不存在，0002 只定义了格式。
3. **L1**：`docs/PROGRESS.md` 仍过期，`plan --check` 红；0002 的 full discover 在 T01/T04/T06 阶段就红（当前 1 条失败）。
4. **L2**：`milestone.closed` 仍不在 31 类事件闭集里，属 REQ-56/M2/DRW-0003；M2 `after:[M1]` 未改，DEC-10 的引导期豁免只是政策，且没有 0003 夹具/C；0003 不能注册 → M1 不能收口，M1 不收口 → 0003 不能开工，环还在。
5. **rev24 自身的欠账**：rev23 的 5 条 p1（`forced`、`created` 死类、`modified` 只认围栏、C-17/C-18、`b786728` 注册后提交）、6 条 red C、AC-05/07 manual、`@2`、OWNERS、REQ-06 越界、真实 `confirmation.at`、`forbidden` 补 `ledger/**`/`reqdiscuss/**`、干净副本 12 条失败——0002 只提供机制，没有做完这些。
6. **0002 自己的收口面**：10 条 manual AC、`writes`/OWNERS 矛盾、`OWNERS.json` 无写者、T10 receipt 的 `created`、`leaky` 夹具、`@2` 复验，都还挂在 0002 上，不能推给 rev24。

## 5. 如果只能改三处

**① 证据面（最优先，改完 L1 才有事实基础）。** 把 0002 scope 的 10 条 manual AC 全部落成 `dispatch/M1/manual.jsonl` 记录（owner、到期日、by/at/evidence），T04 把它加入 `created`；把 `docs/PROGRESS.md` 加入 OWNERS 和一个任务的 `writes`，在 T01 的 C-06 前先 `plan --write`；T10 的 C-13 在真实仓库跑字面 `plan --check`，不要用同一测试里的 `--write` 自证。

**② 属主与接线面（改完 AC-78 和 EP-01 才是真的）。** `owner_of(drawing_id, path)`：①只在本图任务里判，跨图任务只作历史证据；EP-01 的挂点改成“各模块自注册”的显式注册表，或把全链接线放到 T10 并给 T10 `drawing.py` 的 `modified` 声明；同时把 `writes`/OWNERS 的互斥、`OWNERS.json` 的合法写者、T10 receipt 的 `created`、`leaky` 夹具、T02 前置顺序一并修掉。

**③ 自举面（改完 AC-77 才不是空转）。** T01 交付 `@2` 后，用一条 C 把 rev5 的机器块当 `@2` 复验（或注册 rev6 `@2` 作为新的派工对象）；负例夹具明确写 `@2`，C-03 从 `--stage list` 改成 full check；否则“第一次用 owners/decisions/checklist 的图”永远没被新校验器判过。
