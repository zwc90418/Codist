# 派工：DRW-0002 / T05「PRD 升版不追溯与失效求交」

> 你是施工 worker。工作区 `F:\codist`（Windows，PowerShell 7）。只做这一件事：按已注册的施工合同完成 **T05**，逐条交回收据。
> 合同：`drawings/DRW-0002.md` **rev14**，`drawing_hash = 953991a67afbe233a59d71fc13601a82f07255663434110d73bc982c7fba8c12`，账本 seq 60，钉 PRD-0001 **rev11**。
> 前置：T01/T02/T03/T04 与修正轮全部复核通过（**596 tests OK，0 skip**，派工时 HEAD = `e41dde4`）。
> 必读：`dispatch/DRW-0002/T-R1/review.md`（检查器签名改为三参）、`T01/review.md` §3（引导期注册自锁）、`T04/review.md` §6（对你的五条约束）、`docs/DRAWING-CODES.md` §8.3/8.14。

## 0. 环境

- Python：`E:\python\python.exe`（3.12.9）；`PYTHONPATH=F:\codist\src`；`PYTHONIOENCODING=utf-8`。
- 只本地提交、**永不 push**；小步提交（信息带 C 编号）。不重启 DSH，不建会话。
- **自审基线 = 开工时 `git rev-parse HEAD`**（自己记，写进收据；别写死哈希）。
- 派工时工作树干净。

## 1. 你在造什么

| id | 交付物 | 关键要求 |
|---|---|---|
| D-01 | `src/codist/prd_revision.py` | `changed_refs(old, new)` 给 REQ/AC 差集（新增/删除/改动都算）；`stale_drawings(root)` 逐图求交，非空即失效，结果按图 id 排序。**不追溯历史**：旧图读它钉的那一版产物 |
| D-02 | 里程碑门 `check_milestone(block, findings, root)` | 读 `docs/plan.milestones.json`：milestone 不在已确认划分 → `E_MILESTONE_UNKNOWN`；前置未收口 → `E_MILESTONE_NOT_READY`；唯一例外是收口器图 `DRW-0003`（DEC-10，写死在代码里、只对 0003） |
| D-03 | 命令 `{python} -m codist.prd_revision scan [--root PATH]` | 只读：打印失效图与未就绪里程碑；全绿 0，有失效或未就绪 2，输入缺失 3。不写账本、不写 `plan.milestones.json`、不写任何产物 |
| D-04 | `tests/test_prd_revision.py` + 四份夹具 | AC-54/AC-30/AC-62 收据；夹具根 `stale/`、`early/`、`unknown/`、`close-bootstrap/` |

## 2. 步骤（C-01…C-08 全要交收据）

| C | 命令 | 期望退出码 |
|---|---|---|
| C-01 | `{python} -m unittest tests.test_prd_revision` | 0 |
| C-02 | `{python} -m codist.prd_revision scan --root .` | 0 |
| C-03 | `{python} -m codist.prd_revision scan --root tests/fixtures/prd-revision/stale` | 2 |
| C-04 | `{python} -m codist.prd_revision scan --root tests/fixtures/prd-revision/early` | 2 |
| C-05 | `{python} -m codist.prd_revision scan --root tests/fixtures/prd-revision/unknown` | 2 |
| C-06 | `{python} -m codist.prd_revision scan --root tests/fixtures/prd-revision/close-bootstrap` | 0 |
| C-07 | `{python} -m codist.drawing check drawings/DRW-0002.md` | 0 |
| C-08 | `{python} -m codist.milestones check` | 0 |

## 3. 写权限

- `authority_of` → `prd_revision#main`、`prd_revision#stale_drawings`、`prd_revision#check_milestone`：可**新建** `src/codist/prd_revision.py`。
- `created` → `tests/fixtures/prd-revision/{stale,early,unknown,close-bootstrap}/` 四个目录（含子文件），以及 `tests/test_prd_revision.py`。
- **禁止写**：`src/codist/drawing.py`、`drawing_registry.py`、`prd_registry.py`、`prd.py`、`prd_parse.py`、`drawing_prd.py`、`milestones.py`、`checklist.py`、`drawing_codes.py`、`docs/DRAWING-CODES.md`、`docs/plan.milestones.json`、共享夹具 `tests/support.py` 与 `tests/drawing_support.py`、`tests/test_check_registry.py`、`prd/**`、`drawings/**`、`ledger/**`、`reqdiscuss/**`、其他任务的文件与测试。
- 合同有缺口：写 `dispatch/DRW-0002/T05/proposal-<n>.md`（gap / options / 影响 / 建议），**停下等裁**，别自己改合同或改码表。

## 4. 已经定死的语义边界（照着写，别另立）

### 4.1 图集合
`scan` 枚举 `drawings/DRW-*.md`（按 id 升序），不看 `drawings/REGISTRY.json`。理由：未注册草稿也不许静默通过；真实仓库里两张图都已注册，判定不变。`drawings/` 目录缺失 → 退 3。

### 4.2 版本绑定（不追溯）
- 「最新已注册 PRD 版本」= `prd/REGISTRY.json` 里该 `prd_id` 的最大 `revision`（`prd_registry.load_registry`）；registry 缺失则退回正文 `prd/<id>.md` 的 `revision`。
- 读旧版机器块用 `drawing_prd.read_prd_block(root, block)`（它已实现"正文同版就用正文，否则读 `prd/<id>.rev<n>.json`"）。**不要自己再写一份**，也不要重算历史哈希。
- `pinned == latest` → 不判失效（差集为空）。
- 否则算差集（`statement` / `criterion`+`verify` 任一变化即"改动"，新增与删除都算），与 `block.scope.req_refs ∪ block.scope.ac_refs` 求交；非空 → 报 `E_PRD_HASH_MISMATCH`（路径 `/prd`），message 要**点名具体 REQ/AC** 并说"需升 revision 重钉 rev<latest>"。

### 4.3 新 revision 必须钉最新（AC-54 第 4 步）
这条判在 `check_milestone` 里，边界**只看真升版**：

- 取 `drawings/REGISTRY.json` 里该 `drawing_id` 的最大 `revision`（用 `drawing_registry.load_registry`；registry 缺失或无该图条目 → 视为「没有已注册版本」）。
- **只有 `block.revision > 该最大 revision`** 时，才要求 `block.prd` 的 `(rev, hash)` 等于最新已注册 PRD 版本；不等 → `E_PRD_HASH_MISMATCH`（路径 `/prd`），message 写"新 revision 必须钉最新已注册的 PRD rev<N>"。
- 其他两种情况**不判**：已注册版本的重复校验（历史图不许因升版变红，REQ-37）、以及从未注册过的首版（无"升级"事实可比）。这两条要用测试钉住，并在收据点名"这是收窄"。
- 判「哪些版本已注册」的权威仍是 `drawing.py`（`check_revision` + 账本），你**只读** registry 问方向，不要重复实现单调性或门禁。

### 4.4 里程碑门
- `docs/plan.milestones.json` 读不到、坏 JSON、`milestones` 不是数组 → `E_MILESTONE_UNKNOWN`（message：读不到已确认划分）。**不许静默跳过**——这是 codex 第 3 轮第 5 条的同型教训（`E_PREREQUISITE_UNKNOWN` 那条）。
- `block.milestone` 不在划分 id 里 → `E_MILESTONE_UNKNOWN`。
- 前置：该 milestone 的 `after` 列表。已收口 = 账本里有 `milestone.closed` 事件且 `payload.milestone_id` 命中（用 `ledger_store.Ledger(root).events()` 读；**不许**直接打开 `ledger/current.jsonl`，REQ-47）。账本目录不存在 → 视为零事件。账本读失败（`LedgerError`/`OSError`）→ 也按未收口处理，message 要写清"账本不可读"。
  现状事实：`milestone.closed` 属于 REQ-56（M2），**当前码表里没有这个事件类型**，所以已收口集合恒为空 —— 任何 `after` 非空的里程碑都会被判未就绪，这正是 DEC-10 引导期例外的存在理由。**不要去 `ledger_codes.py` 里加这个类型**。
- 例外：`BOOTSTRAP = {"DRW-0003": "DEC-10"}` 常量写死，**只跳"前置未收口"这一条**，不跳"未知里程碑"和"钉最新"。注释里写到到期日 = M1 收口。
- 判定顺序：plan 可读 → milestone 存在 → 前置收口（含例外）→ 钉最新。同一图内先出的先报。

### 4.5 输出与退出码
- 人类可读格式沿用仓库惯例：`CODE path: message`，下一行 `  fix: <DRAWING_CODES[code].fix>`；全绿打 `pass`。**X-04 要求首行就是 `E_MILESTONE_NOT_READY`**，X-05 首行 `E_MILESTONE_UNKNOWN`。
- 排序：图 id 升序；同一图内里程碑 findings 在失效 findings 之前。
- 退出码：0 全绿；2 有 findings；3 输入问题（root 不存在/不是目录、`drawings/` 缺、`prd/<id>.md` 缺或解析失败、钉住版本的产物读不到、`prd/REGISTRY.json` 坏）。参数错误也退 3（学 `drawing.py` 的 `_ArgumentParser`，别用 argparse 默认的 2 与"被拒"混淆）。stdout 用 UTF-8（`sys.stdout.reconfigure`，学 `milestones.main`）。
- 不加 `--json`（合同没要，别扩面）。

### 4.6 我算过的真实仓库事实（C-02 必须真能退 0，不许为过它加豁免）
- `DRW-0001` rev23 钉 PRD **rev8**；rev8→rev11 的变更：改动 REQ-02/25/27/52、新增 REQ-56…61；改动 AC-03/35/68、新增 AC-72…80。0001 的 scope 是 REQ-01/03/04/06/47/48/50/51/54/55，ac_refs 是 AC-01/05/06/07/63/64/66/67/70/71 → **交集为空**，不失效。
- `DRW-0002` rev14 钉 rev11 = 最新 → 不失效。
- 两图 `milestone = M1`，plan 里 M1 的 `after` 为空 → 不触发 `NOT_READY`。
- 所以 C-02 = 0。若你的实现给了 2，先怀疑自己的差集口径（例如把"改动的 REQ"算成了"全部 REQ"）。

## 5. 六条硬约束

1. **签名**：检查器统一 `(block, findings, root)`。`drawing.py` 按 `(block, findings, root)` 调用，函数名必须是 `check_milestone`（`CHECK_MODULES` 已这么写）。**不许改 `drawing.py`**。
2. **`check_milestone` 会跟着 `drawing check` 在真实仓库跑**：`drawings/DRW-0001.md`（@1，钉 rev8）和 `DRW-0002.md` 都必须仍然 `pass`。`--stage list` 也会跑它，所以不能依赖 `confirmation`。
3. **码名以 `docs/DRAWING-CODES.md` 为准，不新造**。可用的只有 `E_MILESTONE_UNKNOWN`、`E_MILESTONE_NOT_READY`、`E_PRD_HASH_MISMATCH`、`E_TRACE_UNKNOWN` 等既有码。要新码 → proposal，别改码表；码表归督导。
4. **不许动共享夹具与别人的测试**。`tests/test_check_registry.py` 的缺项断言是派生的，T05 落地后缺项从 2 变 1（只剩 `drawing_relations`），它应当自己变绿；若它红了，报告，不要改它。
5. **AC-54 的"旧图升 revision 必须钉新版"只能在临时目录/夹具里证**：不许在真仓库造 PRD rev2，不许改 `prd/**`，不许改 `drawings/**`（包括别给 DRW-0003 建真图——它的替身在夹具里）。
6. **收据必须含 `scope_drift` 自审**（基线 = 开工 HEAD），命令见 §7。

## 6. 夹具规格（四份，最小但真实）

每份都是独立项目根，`scan --root <夹具>` 能直接跑：

| 夹具 | 内容 | 期望 |
|---|---|---|
| `stale/` | `prd/PRD-9999.md`（rev2）+ `prd/PRD-9999.rev1.json`（`{"schema","prd_id","revision","prd_hash","machine"}`，`machine` 是 rev1 块）+ `prd/REGISTRY.json`（rev1、rev2 两条，schema `codist/prd-registry@1`）+ `docs/plan.milestones.json`（只有 M1，`after: []`）+ `drawings/DRW-9999.md`（钉 rev1，scope 含 rev2 里被改动的那个 REQ，milestone M1） | 2，点名 `DRW-9999` 与具体 REQ |
| `early/` | 同上但只有 rev1；`plan` 有 M1、M2（M2 `after: ["M1"]`）；`drawings/DRW-9998.md` 钉 rev1（= 最新）、`milestone: M2` | 2，首行 `E_MILESTONE_NOT_READY` |
| `unknown/` | 同上 rev1；`drawings/DRW-9997.md` 钉 rev1、`milestone: M9` | 2，首行 `E_MILESTONE_UNKNOWN` |
| `close-bootstrap/` | 同上 rev1；`plan` 有 M1、M2（M2 `after: ["M1"]`）；`drawings/DRW-0003.md` 钉 rev1、`milestone: M2` | 0 |

- 夹具里**不要**放 `ledger/`（零事件即可）；`early`/`unknown` 的图画必须钉**最新** PRD，否则失效判定会抢在里程碑码前面（首行就对不上了）；`stale` 的 milestone 必须是 M1，否则会被 `NOT_READY` 盖住。
- 图画 md 只需能被 `drawing_parse.parse_document` 解出机器块，字段含 `schema/drawing_id/revision/title/milestone/prd/scope/entry/architecture/tasks`（`architecture` 可以是最小层+模块+wiring）。

## 7. 自审配方（写进收据）

```powershell
$base = git rev-parse HEAD          # 开工时先记下来
git worktree add F:\codist-t05-base $base
git diff $base HEAD > F:\codist-t05-base\t05.diff
cd F:\codist-t05-base
{python} -m codist.scope_drift check --diff t05.diff --drawing drawings/DRW-0002.md --task T05 --root .
git worktree remove F:\codist-t05-base --force
```

期望 0 条；四个夹具目录与 `tests/test_prd_revision.py` 必须落在 `created` 覆盖内（目录条目以 `/` 结尾）。若报 `E_SCOPE_DRIFT`，在收据点名并说明是哪个路径、属于哪条声明。

## 8. 测试要求（D-04）

`tests/test_prd_revision.py`，全离线、无网络、无子进程依赖时钟；至少覆盖：

1. X-01 的一对：临时根里已注册 rev1 的图钉 rev1（旧版产物）→ 通过、不报 `E_PRD_HASH_MISMATCH`；同图升到 rev2 仍钉 rev1 → 被拒；rev2 钉 rev2 → 通过。
2. `changed_refs`：新增/删除/改动三类各一条。
3. `stale_drawings`：相交 → 失效；不相交 → 不失效；按图 id 排序。
4. 缺 plan / 坏 plan → `E_MILESTONE_UNKNOWN`（不是跳过）。
5. 前置已收口的分支：临时根里手写一条 `milestone.closed` 事件（直接写 JSONL，哈希链算对），证明"已收口 → 放行"；再删掉它 → `NOT_READY`。
6. 例外只对 0003：`DRW-0003` + M2 → 放行；`DRW-0004` + M2 → `NOT_READY`。
7. 四个夹具的 CLI 出口：`main([...])` 返回值与首行码（用 `contextlib.redirect_stdout`）。
8. 输入缺失 → 3（root 不存在、`drawings/` 缺、`prd/<id>.md` 缺、钉住版本产物缺）。
9. 只读性：对一份仓库副本跑 `scan`，跑前跑后目录快照（相对路径+sha256）逐字相同。
10. 排序与 `pass` 输出。

跑全量：`{python} -m unittest discover -s tests -t .`，报修前/修后条数（派工时 **596 OK / 0 skip**）。

## 9. 收据

写 `dispatch/DRW-0002/T05/receipt.md`：结论、C-01…C-08 步骤表（命令 / 退出码 / 关键输出首行）、修前修后测试条数、改动文件与行数、`scope_drift` 自审结果、§4.3 的收窄声明、夹具清单、债务与风险、`proposal`（若有）。最后一行写 `T05 回执结束。`

## 10. 不许做

- 不许改 `drawings/**`、`prd/**`、`docs/plan.milestones.json`、`ledger/**`、`reqdiscuss/**`、码表与 `drawing.py`。
- 不许实现 `drawing_relations`（T07 的事）；`--require-checks` 里它仍会缺，**这是预期的**，不要为了消掉它去动别的东西。
- 不许为了让 C-02 变绿而给真实仓库加特殊分支（§4.6 已给出事实）。
- 不许替督导做 KPI：测试条数不是目标，"断言对得上合同"才是。

## 11. 停下来的条件

遇到下列情况写 proposal 并停：合同与码表/事实冲突；需要新错误码；需要改 `drawings/**` 或 PRD；`check_milestone` 引出的既有测试红掉而修法要越过 §3 的写权。
