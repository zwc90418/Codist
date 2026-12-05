# DRW-0016 / T07 结果：把全量测试收回到这条链的新事实

> worker 自留结果，不是验收结论。合同：`dispatch/DRW-0016/T07/prompt.md`。
> 本轮没有 `git add` / `git commit`；没有改 `prd/`、`arch/`、`drawings/`、真实
> `ledger/`、其它 `reviews/*.json`、`dispatch/AUDIT-2026-11-08/`、`dispatch/DRW-0016/T01…T06/`。

## 1 结论

- 全量：`Ran 2418 tests` / **OK**（0 failures / 0 errors），退出码 0。
  - 数字从 2425 变 2418：T06 的别名文件让 8 条用例被 discover 收了两遍，去重后 −8；
    新增 1 条“同号任务跨图移交”确定性测试，+1。
- 六道门全部 exit 0（见 §5）。
- 范围漂移：**2 个文件**需要补声明；另有 1 个历史提交的 8 个文件（C-17 故意保留）
  与 1 个不构成漂移的别名文件，详见 `declarations-proposal.md`。

## 2 改了什么

| 文件 | 改动 |
|---|---|
| `docs/capability-baseline.json` | 新增 4 条 T02/T03 的 `prd confirm` 开关；`ratchet.total` 333→337；条目按既有格式排序重写 |
| `tests/test_code_capability_trace.py` | 去掉文件头 BOM（U+FEFF）；`FROZEN_BASELINE_DIGEST` 更新为新快照 |
| `tests/test_capability_claim_binding.py` | 硬编码总数 332→337（两处）；方法名同步改成 `…of_337…` |
| `docs/PRD.draft.md` | §5.2 标题「29 个」→「30 个」：表里实际已有 30 行（`E_AC_CASE_UNBOUND` 之前只加行没改数） |
| `reviews/REVIEW-DEBT.json` | 补 `DRW-0016 rev1` 占位债务行（指向真实 `reviews/DRW-0016.rev1.placeholder.json`）；`note`/`updated_at` 同步 |
| `tests/test_review_debt.py` | 图纸覆盖数 14→15（DRW-0016 注册）；docstring 同步 |
| `tests/test_review_record.py` | rev17 世界的图纸副本再排除 `DRW-0016.md`（它钉 rev28） |
| `tests/test_next_stage.py` | 真实根阶段 drawing→dispatch；动作点名 `DRW-0016/T01`；方法改名 |
| `tests/test_owner_handover.py` | 自持移交快照更新为 DRW-0016/T04·T02·T03；方法改名；新增同号任务确定性测试 |
| `tests/test_scope_reverse.py` | 越界由“0 finding”改为**精确名单** `KNOWN_DRIFT`；历史越界不再依赖 finding 排序 |
| `tests/test_arch_impact_channel.py` | 别名不再 `import *`，改 `load_tests` 按 pattern 让位，消除 8 条重复 id |
| `dispatch/DRW-0016/T07/declarations-proposal.md` | 新增：范围漂移声明提案 |
| `dispatch/DRW-0016/T07/full-suite.txt` | 新增：全量原始输出 |

没有改 `src/codist/` 的任何一行：本轮红灯里没有功能缺陷，只有“链的事实没更新”。

## 3 逐处断言更新（原来断什么 / 事实变了什么 / 为什么仍能抓真问题）

| 测试 | 原来断什么 | 链的事实变了什么 | 为什么新断言仍抓真问题 |
|---|---|---|---|
| `test_capability_claim_binding…real_inventory_of_337` | 枚举与冻结基线都是 332 条，未认领为 0 | T02/T03 新增 `--by` / `--authorized-by` / `--at` / `--resign` 四个开关；且 332 本身已旧（`d3490d2` 后基线是 333） | 仍逐条比较枚举与基线**精确条数**并要求未认领为 0；新增开关若只加基线不加认领，`unclaimed_capabilities` 仍会点名 |
| `test_code_capability_trace…frozen_snapshot` | 基线 items 的规范化哈希等于旧常量 | 基线 337 条后的新哈希 | 仍是内容哈希，任何条目增删改（含 `claimed_by`）不更新常量都红；同时保留“加一条就变”的反例 |
| `test_next_stage…dispatch_after_the_m6_drawing` | 真实根在 drawing 阶段，动作里出现 M6 | `DRW-0016` rev1 已注册（M6 首图），下一步是派它的首任务 | 两套阶段判定都断 `dispatch`，并点名 `DRW-0016/T01`（比只断 M6 更紧）；图纸没注册时仍会回到 drawing |
| `test_owner_handover…follow_the_handover_chain` | `HANDOVER` 的 drawing/prd/ledger_core = `DRW-0012/T04`、`DRW-0015/T05`、`DRW-0014/T07` | DRW-0016 的 `handover[]` 把三个模块交给 T04/T02/T03；自持视图按注册序后者胜 | 前半段仍从**注册产物**派生真实属主并要求两图一致；新增测试锁住同号任务按 `(承接图, 承接任务)` 成对解析、注册序最后者胜，防止“只按 task id 猜” |
| `test_review_debt…enumerates_every_drawing` | 真实清单覆盖 14 张图 | DRW-0016 已注册，共 15 张 | 仍逐张图点名；债务清单缺任意一张图，`E_REVIEW_DEBT_COVERAGE` 与这条都会红 |
| `test_review_record…zero_findings` | rev17 世界里除 DRW-0014/0015 外的图都把 PRD 钉在 rev17 | DRW-0016 是 rev28 的图，不属于 rev17 世界 | 断言未动（0 finding、机器 8/8、pending 空）；rev17 世界里任何图真的钉错版本，`drawing.prd_pin` 仍会红 |
| `test_scope_reverse…known_scope_facts` | 清单里每个提交 0 finding | REQ-113 收紧“新建文件也走属主派生”后，rev22 的 T01/T07 两个提交确实各新建了一个 rev23 声明里没有的文件 | 改为逐提交的**精确 path→code 映射**：多一条、少一条、码变了都红；不是放行 |
| `test_scope_reverse…history_out_of_scope_is_still_named` | `findings[0]` 是 `src/codist/ledger.py` | 同一提交按新规则还暴露别的未声明新建文件，排序后 README 在前 | 改为按 path 断言 `src/codist/ledger.py` 仍被点名且码是 `E_SCOPE_DRIFT`；排序本来就不是判据 |
| `test_baseline_gate…unique ids`（未改测试） | discover 到的用例 id 必须唯一 | T06 的别名 `import *` 让同一批 8 条用例以两个模块名各收一次 | 别名改为 `load_tests` 转发：全量发现只收 canonical 一次，`-p "test_arch_impact*.py"` 仍能跑同一批；断言完全没动 |

### 3.1 关于 BOM（层级错误的真正原因）

`test_layers.test_no_module_imports_ledger_cli` 遍历 `src/` 与 `tests/` 的每个 `.py` 做
`ast.parse(path.read_text("utf-8"))`；`tests/test_code_capability_trace.py` 文件头带
U+FEFF，`ast.parse` 直接 `SyntaxError`（Python 导入时能吞 BOM，`ast.parse` 不吃）。
仓库契约要求 UTF-8 无 BOM，所以修的是**文件编码**，不是断言、也不是层依赖方向。
`src/codist/` 没有任何模块 import `ledger`/`codist.ledger`。

### 3.2 关于“同号任务跨图”

`HANDOVER` 是自持移交的只读视图：按 `drawings/REGISTRY.json` 的注册顺序遍历，同一模块
后注册的图覆盖先注册的。DRW-0016 的 T04/T02/T03 与 DRW-0012/T04、DRW-0015/T05、
DRW-0014/T07 撞号，但移交读的是 `(to_drawing, to_task)` 对，所以不会串图。旧断言是把
某个时点的快照写死；本轮更新的是快照，并用合成块把“注册序后者胜 + 成对解析”锁住。

## 4 能力基线登记明细

新增 4 条（`kind=cli`、`owner=supervisor`、`due=M6`）：

| 能力 | claimed_by | 依据 |
|---|---|---|
| `cli:codist.prd#opt:--by` | `AC-133` | REQ-109/AC-133：签署者身份绑定（默认 agent） |
| `cli:codist.prd#opt:--authorized-by` | `AC-133` | REQ-109/AC-133：operator 代签必须有显式授权来源 |
| `cli:codist.prd#opt:--at` | `AC-133` | REQ-109/AC-133：签署时点注入，身份事实可复核 |
| `cli:codist.prd#opt:--resign` | `AC-135` | REQ-111/AC-135：升版后重签，旧签名进历史 |

- `ratchet.total = 337`；当前枚举 337 条（`code` 168 + `cli` 169），基线逐条相等。
- 新 `FROZEN_BASELINE_DIGEST = 6e3cac7e…b32dbd`（由 `content_hash(items)` 重算）。
- **没有删任何基线条目**。
- T0x 没有新增错误码（`code` 条数 168 未变），所以 `docs/PRD.draft.md` §5.2 不需要加行；
  唯一要改的是标题计数（实际 30 行写成 29）。4 个新开关是 CLI 能力，归基线文件，不属于
  错误码表。

## 5 退出条件实跑（`$env:PYTHONPATH='F:\codist\src'`，仓库根）

```text
$ py -3 -m unittest discover -s tests -p "test_*.py" -t .
...
Ran 2418 tests in 325.986s

OK
# exit 0（原始输出：dispatch/DRW-0016/T07/full-suite.txt）

$ py -3 -m codist.prd check prd/PRD-0001.md
# 10 条既有 E_AC_UNREACHABLE warning（与本轮无关），exit 0

$ py -3 -m codist.drawing check drawings/DRW-0016.md --stage list
pass
# exit 0

$ py -3 -m codist.ledger verify --full
# （无输出），exit 0

$ py -3 -m codist.portability check --all
清理 0 处，冻结 73 处
# exit 0

$ py -3 -m codist.plan --check
docs\PROGRESS.md 与派生结果一致
# exit 0

$ py -3 -m codist.review_debt check
评审债务清单可用：18 条，未清 18 条
# exit 0（补充门，债务清单自洽）
```

| 门 | 退出码 |
|---|---|
| 全量 unittest | 0（2418 / OK） |
| `codist.prd check` | 0 |
| `codist.drawing check --stage list` | 0 |
| `codist.ledger verify --full` | 0 |
| `codist.portability check --all` | 0 |
| `codist.plan --check` | 0 |

## 6 评审债

`E_REVIEW_DEBT_COVERAGE` 只缺 `DRW-0016`。补的行指向真实占位：

- `artifact = {kind: drawing, id: DRW-0016, rev: 1, hash: f6089303…2e43}`
  （与 `drawings/REGISTRY.json`、`reviews/DRW-0016.rev1.placeholder.json` 同值）；
- `status = placeholder`（不冒充已评审）、`owner = supervisor`、`due = 2026-12-31`、
  `target_milestone = M6`。

## 7 范围漂移 / declarations-proposal.md 摘要

`E_SCOPE_DRIFT` 的判据是**冻结的 rev23 注册态**，所以补声明不能改冻结快照；测试改为
逐提交精确名单，提案交督导在下一版图纸补声明。提案共 **2 条需要补声明**：

| 文件 | 任务 | created/touches |
|---|---|---|
| `tests/test_capability_table.py` | `DRW-0001/T01` | created（OWNERS 已有主，缺任务级 created） |
| `tests/fixtures/dsh/credentials-grant.yaml` | `DRW-0002/T06`（当前 dsh_bridge 属主） | created（当前无任何属主） |

另列：`31d1d34`（rev21 T02）的 8 个历史越界文件，其中 `ledger.py` /
`test_ledger_recover.py` 已随 handover 归 `DRW-0002/T09`，`_ledger_recover.py` 归
`DRW-0001/T02`，5 个 `dispatch/DRW-0001/T02/r1/*` 无属主；这是 C-17 故意保留的历史事实，
不清零。`tests/test_arch_impact_channel.py` 由规则③派生给 `DRW-0016/T06`，不是漂移。

## 8 需要督导知道

1. `KNOWN_DRIFT` 是冻结名单：督导补完声明并决定把 C-17 快照换到新版本后，要同步删改
   名单，否则新快照下会因“期望有 finding、实际没有”而红（故意的）。
2. `tests/test_arch_impact_channel.py` 保留为别名（不删），但不再是 `import *`；T06 的
   `-p "test_arch_impact*.py"` 口径仍跑同一批 8 条，全量只跑一次。
3. 全量里 `prd check` 的 10 条 `E_AC_UNREACHABLE` warning 是历史存量，未在本轮处理；
   它们不阻断（exit 0）。
