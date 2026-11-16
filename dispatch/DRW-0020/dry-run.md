# DRW-0020 rev1 干跑记录（REQ-144 只读执行）

- 图纸：`drawings/DRW-0020.md` rev1，`drawing_hash` 前 8 位 `89312655`
- 干跑 at：`2026-11-16T03:06:30+08:00`
- 执行窗口：`03:02:42`–`03:06:30`（`Asia/Shanghai`）
- 三轴：artifact_kind=drawing / stage=已出图未开工 / runner=只读
- 判定口径：REQ-144 干跑；`review=not_applicable`（不提交、不进提交门、不写评审记录、不跑 codex）
- `drawing_hash` 复算：`PYTHONPATH=src py -B -c "from codist import drawing_parse, drawing_schema; …"` 得全值
  `89312655a8ec83e87ac7ca6f78237b317adc780155d8a91daafcf444c7d0c5dc`，与机器块
  `confirmation.drawing_hash` 逐字相同；`revision=1`、`schema=codist/drawing@7`、`milestone=M7`。
- 执行的只读命令与真实退出码（全部 `py -B` 禁字节码写入，`PYTHONPATH=src`；`{python}` 的真实解释器是
  `py` = Python 3.12.9）：

| # | 命令 | 真实退出码 |
|---|---|---|
| 1 | `py -B -m codist.worker_config --help` | 1（No module named codist.worker_config） |
| 2 | `py -B -m codist.worker_receipt --help` | 1（No module named codist.worker_receipt） |
| 3 | `py -B -m codist.worker_runtime --help` | 1（No module named codist.worker_runtime） |
| 4 | `py -B -m unittest tests.worker_config.type_map.probe` | 1 |
| 5 | `py -B -m unittest tests.worker_runtime.check_axes.probe` | 1 |
| 6 | `py -B -m unittest tests.worker_runtime.round_budget.probe` | 1 |
| 7 | `py -B -m unittest tests.worker_receipt.check_receipt.probe` | 1 |
| 8 | `py -B -m unittest tests.worker_runtime.require_role.probe` | 1 |
| 9 | `py -B -m unittest tests.test_worker_contract.Types` | 1 |
| 10 | `py -B -m unittest tests.test_worker_contract.PromptDocs` | 1 |
| 11 | `py -B -m unittest tests.test_worker_contract.Stage` | 1 |
| 12 | `py -B -m unittest tests.test_worker_contract.Budget` | 1 |
| 13 | `py -B -m unittest tests.test_worker_contract.Events` | 1 |
| 14 | `py -B -m unittest tests.test_worker_contract.Receipt` | 1 |
| 15 | `py -B -m unittest tests.test_worker_contract.Authority` | 1 |
| 16 | `py -B -m unittest tests.test_worker_contract.SelfReview` | 1 |
| 17 | `py -B -m unittest tests.test_worker_contract.Docs` | 1 |
| 18 | `py -B -m unittest tests.test_worker_contract.Types … PromptDocs … Stage … Budget … Events … Receipt … Authority … SelfReview`（C-08 八类同轮） | 1（8 个 E） |
| 19 | `py -B -c "import codist.worker_config"` | 1 |
| 20 | `py --version` / `py -B -m codist.drawing --help` / `py -B -c` 读 `drawing_hash`、`flow_model.BLOCKED_CODES`、`code_registry.KNOWN_REJECT_CODES`、`DispatchSpec` 字段、`review_checks.gates` | 均 0 |

- 未执行：`py -B -m codist.drawing check …`。该命令通过时会写 `drawing.validated` 与图纸派生物
  （`src/codist/drawing.py:1082-1095`），干跑只读，故不跑；这也意味着本记录**不含** `check` 的裁决。

**豁免与不构成缺口的事项**：本段干跑是 `artifact_kind=drawing` / `stage=已出图未开工` / `runner=只读`，
**「必须已激活」与「有 current 任务」两条前置是 REQ-144 的豁免项，不是缺口**。可复核事实：账本
`ledger/current.jsonl` 末条 `seq=247`，`DRW-0020` 只有一条 `drawing.validated`（seq246，
`drawing_hash` 同上），**没有任何 `drawing.registered`**；`drawings/REGISTRY.json` 里也搜不到
`DRW-0020`。所以本段不需要激活事件、不挑 current 任务、不写任何状态。

**本段的时间戳与并发事实**：干跑期间有另一路在同一工作区写文件（`drawings/DRW-0020.md` 03:02:08、
`ledger/current.jsonl` 03:02:27、`reviews/DRW-0020.rev1.review.json` 03:03:39、
`src/codist/prd_revision.py` 03:04:14），这些**不是本 worker 写的**：本 worker 全程用 `py -B`
（禁字节码），写权只落在本文件与 `dispatch/DRY-RUN/`。图纸 hash 在写记录前复算两次，两次都是首 8 位
`89312655`（与上文全值一致），所以本记录绑的就是当前这一稿。

## 任务边界与判据映射

| 任务 | 目标 | 判据（run.cmd） | 当前仓库事实 | 预期（红/绿/不可判） |
|---|---|---|---|---|
| T01/1 | 类型闭集与 `{artifact_kind, 写权}` 映射表的 red 探针 | `py -m unittest tests.worker_config.type_map.probe`（expect 1） | `codist.worker_config` 不存在；`tests/worker_config/` 不存在；实测 **1**，原因是 `ImportError: Failed to import test module`，不是 `AssertionError` | 红（red 步，符合；但红的形态与 `expect` 原文不同） |
| T01/2 | Types c1…c4：未知类型拒、类型/制品不匹配拒、四类各派一次记三轴、doctor 报三者漂移（AC-165） | `py -m unittest tests.test_worker_contract.Types`（expect 0） | `tests/test_worker_contract.py` 不存在；实测 **1**（ImportError） | 红（green 步，施工前应为红） |
| T01/3 | PromptDocs c1…c4：md 全文内联+`worker_md.sha256`、改一行不追溯、md 不覆盖门禁、无 md 记 none（AC-172） | `py -m unittest tests.test_worker_contract.PromptDocs`（expect 0） | 同上；`worker/` 目录不存在，无 md 样本；实测 **1** | 红（green 步） |
| T02/1 | 三轴独立校验的 red 探针 | `py -m unittest tests.worker_runtime.check_axes.probe`（expect 1） | `tests/worker_runtime/` 不存在；实测 **1**（ImportError） | 红（red 步，符合） |
| T02/2 | Stage c1…c4：stage 与 next 不符→`BLOCK_ROUTE_MISMATCH` 且无 started、缺 stage→`E_DISPATCH_NO_STAGE`、两制品→`E_DISPATCH_MULTI_ARTIFACT`、无自判阶段落点；三轴进 `dispatch.parse_spec`（AC-166） | `py -m unittest tests.test_worker_contract.Stage`（expect 0） | `dispatch.parse_spec` 存在（`src/codist/dispatch.py:130`）但 `_require_keys` 白名单只有 9 键，三轴今天会被 **拒**；`BLOCK_ROUTE_MISMATCH` / `E_DISPATCH_*` 全仓无定义；实测 **1** | 红（green 步） |
| T03/1 | 单轮预算与「无 started 的 ended 拒」的 red 探针 | `py -m unittest tests.worker_runtime.round_budget.probe`（expect 1） | `tests/worker_runtime/` 不存在；实测 **1**（ImportError） | 红（red 步，符合） |
| T03/2 | Events：三事件进闭集、payload 可核、缺 started 的 ended 拒、dispatch.* 只许督导、真实 `once`+假 runner+注入时钟（AC-171/c1…c5 的前置） | `py -m unittest tests.test_worker_contract.Events`（expect 0） | `ledger_core` 事件闭集只有 `dispatch.requested`/`dispatch.ended`；`once` 现在**先跑 runner 再写** requested+ended（`src/codist/dispatch.py:486-498`）；实测 **1** | 红（green 步） |
| T03/3 | Budget c1…c5：无 started 的 ended 拒、超时落 timeout 且耗尽、三轮独立、探针/排队不计入、历史两事件只回放（AC-171） | `py -m unittest tests.test_worker_contract.Budget`（expect 0） | `worker_runtime.round_budget` 不存在；实测 **1** | 红（green 步） |
| T04/1 | 收据字段闭集与缺字段拒绝的 red 探针 | `py -m unittest tests.worker_receipt.check_receipt.probe`（expect 1） | `tests/worker_receipt/` 不存在；实测 **1**（ImportError） | 红（red 步，符合） |
| T04/2 | Receipt c1…c5：缺字段列键、config_digest 不一致拒、两序列化逐字节同、`require_receipt_for_submit` 拒无收据、时间取事件 at（AC-173） | `py -m unittest tests.test_worker_contract.Receipt`（expect 0） | `codist.worker_receipt` 不存在；`codist.submit`（消费方）也不存在；实测 **1** | 红（green 步） |
| T05/1 | 权限边界 red 探针 | `py -m unittest tests.worker_runtime.require_role.probe`（expect 1） | `tests/worker_runtime/` 不存在；实测 **1**（ImportError） | 红（red 步，符合） |
| T05/2 | Authority c1…c5 + REQ-149 非 case 断言（AC-174） | `py -m unittest tests.test_worker_contract.Authority`（expect 0） | `worker_runtime.worker_events`/`require_role`/`self_review_scope` 不存在；实测 **1** | 红（green 步） |
| T05/3 | SelfReview c1…c4（AC-176） | `py -m unittest tests.test_worker_contract.SelfReview`（expect 0） | `worker_runtime.self_review_scope` 不存在；实测 **1** | 红（green 步） |
| T06/1 | 集成复跑 EP-01 Types | `py -m unittest tests.test_worker_contract.Types`（expect 0） | 同 T01/2；实测 **1** | 红（green 步） |
| T06/2 | 集成复跑 EP-02 PromptDocs | `py -m unittest tests.test_worker_contract.PromptDocs`（expect 0） | 同 T01/3；实测 **1** | 红（green 步） |
| T06/3 | 集成复跑 EP-03 Stage | `py -m unittest tests.test_worker_contract.Stage`（expect 0） | 同 T02/2；实测 **1** | 红（green 步） |
| T06/4 | 集成复跑 EP-04 Budget（AC-171/c1…c5） | `py -m unittest tests.test_worker_contract.Budget`（expect 0） | 同 T03/3；实测 **1** | 红（green 步） |
| T06/5 | 集成复跑 EP-05 Receipt | `py -m unittest tests.test_worker_contract.Receipt`（expect 0） | 同 T04/2；实测 **1** | 红（green 步） |
| T06/6 | 集成复跑 EP-06 Authority | `py -m unittest tests.test_worker_contract.Authority`（expect 0） | 同 T05/2；实测 **1** | 红（green 步） |
| T06/7 | 集成复跑 EP-07 SelfReview | `py -m unittest tests.test_worker_contract.SelfReview`（expect 0） | 同 T05/3；实测 **1** | 红（green 步） |
| T06/8 | 八类同轮复跑（X-01） | `py -m unittest tests.test_worker_contract.Types … PromptDocs … Stage … Budget … Events … Receipt … Authority … SelfReview`（expect 0） | 8 个类同在不存在的一个文件里；实测 **1**，输出 8 个 `ERROR`（不存在"多数通过"的掩盖，但现在也没有一类可跑） | 红（green 步） |
| T06/9 | Docs：`docs/WORKER.md` 七节+每节一条命令；`cross-drawing.md` 五行覆盖 §5.2（X-02） | `py -m unittest tests.test_worker_contract.Docs`（expect 0） | `docs/WORKER.md` 不存在；`dispatch/DRW-0020/T06/cross-drawing.md` 不存在；实测 **1** | 红（green 步） |

### 任务字段（task_id / done_when / expected / must_not / deliverables / traces）

- **T01**（build，REQ-140、REQ-147；AC-165、AC-172）：`done_when.evidence`=C-01/C-02/C-03；
  `expected`=X-01（run C-02）/X-02（run C-03），两条 machine；`must_not` 5 条（四类不得开放枚举、
  不只判类型不判写权、漂移不得降级 warning、md 哈希不得只记收据/不得让 md 覆盖门禁、不得依赖 worker 自读 md）；
  `deliverables`=D-01 `worker_config.py`、D-02 `tests/test_worker_contract.py`、D-03 `tests/fixtures/worker/config/`、
  D-04 `worker/code.md`、D-05 `ledger_shapes.py`（跨图①）、D-06 `doctor.py`（跨图⑤）、D-07 T01 收据；
  `traces`=PRD-0001 rev33 `133accf1…`、REQ-140/147、AC-165/172。
- **T02**（build，REQ-141；AC-166）：evidence=C-01/C-02；expected=X-01（run C-02）；must_not 5 条
  （worker 不自判 stage、不得先写 started 再回滚、不得 warning 取代拒绝、不把三轴合成一根、不只判在
  `worker_runtime` 内部）；deliverables=D-01 `worker_runtime.py`、D-02 Stage 类、D-03 `tests/fixtures/worker/dispatch/`、
  D-04 `dispatch.py`（跨图③a）、D-05 收据；traces=REQ-141、AC-166。
- **T03**（build，REQ-146；AC-171）：evidence=C-01/C-02/C-03；expected=X-01（C-02）/X-02（C-03）；
  must_not 5 条（锚点不得放 requested、三层预算不互抵、不为历史记录补 started、无 started 不写预算字段、
  不读墙钟）；deliverables=D-01 `worker_runtime.py`、D-02 Budget 类、D-03 `tests/fixtures/worker/budget/`、
  D-04 `ledger_core.py`（跨图②）、D-05 `ledger_shapes.py`、D-07 `dispatch.py`（跨图③b）、D-06 收据；
  traces=REQ-146、AC-171。
- **T04**（build，REQ-148；AC-173）：evidence=C-01/C-02；expected=X-01；must_not 4 条（不放宽字段闭集、
  不自行声明 config 段、不写墙钟/不依赖 dict 顺序、不得"没有收据也能提交"）；deliverables=D-01
  `worker_receipt.py`、D-02 Receipt 类、D-03 `tests/fixtures/worker/receipt/`、D-04 收据；traces=REQ-148、AC-173。
- **T05**（build，REQ-149、REQ-151；AC-174、AC-176）：evidence=C-01/C-02/C-03；expected=X-01（C-02）/X-02（C-03）；
  must_not 5 条（不自裁/不改图/不挑任务/不选通道/不改报告/不 waive、越权必须留 capability.denied、
  不得自己挂 P2 债、不按角色一刀切、改报告字节不得靠 mtime）；deliverables=D-01 `worker_runtime.py`、
  D-02 Authority+SelfReview 类、D-03 `tests/fixtures/worker/authority/`、D-04 收据；traces=REQ-149/151、AC-174/176。
- **T06**（integration，交叉复跑 AC-171）：evidence=C-01…C-09；expected=X-01（C-08）/X-02（C-09）；
  must_not 4 条（不得整文件一条命令代替逐入口复跑、不得把跨图五处写成"已完成"、不得删类/跳入口、
  Docs 不得冒充教学评审）；deliverables=D-01 `docs/WORKER.md`、D-02 Docs 类、D-03
  `dispatch/DRW-0020/T06/cross-drawing.md`、D-04 收据；traces=REQ-146、AC-171。

### wiring 负例（15 条）的真实退出码

W-01…W-11、W-12、W-13、W-14、W-15 的 `negative.cmd` **全部**指向
`tests.test_worker_contract.<Class>.<method>`（如 `Types.test_worker_type_not_string_rejected`、
`Receipt.test_c4`），今天一律退 **1**，失败原因是 `ImportError`，不是各条声明的 `E_*` 断言。
绑定的码本身已登记（`code_registry.KNOWN_REJECT_CODES` 实测成员为 True）：`E_TYPE_MISMATCH`、
`E_FIELD_OUT_OF_RANGE`、`E_FIELD_MISSING`、`E_FIELD_UNKNOWN`、`E_DOCTOR_MISSING`、`E_CAPABILITY`。
所以这一面缺的不是码，而是被测符号与测试方法。

## 缺口

1. 缺口 1：三个源码模块不存在 —— `py -B -m codist.worker_config/worker_receipt/worker_runtime --help` 均退 **1**（`No module named codist.worker_config` 等），本图的全部实现面（T01/T02–T05）今天为零。（处置：已处置 —— 干跑只登记不实现，实现按 D-01 归 T01/T04/T02–T03–T05。）
2. 缺口 2：`tests/test_worker_contract.py` 不存在（D-02 说它是 T01 首建）—— 22 条步骤命令里 17 条直接指向它，实测退 1 的失败原文是 `ERROR: test_worker_contract (unittest.loader._FailedTest.test_worker_contract)` / `ImportError: Failed to import test module`；各 `expect` 写的 `AssertionError` 今天**一条都不成立**。（处置：已处置 —— 施工轮第一动作建文件与探针；收据必须照抄真实 ImportError 原文，不得写成"预期 AssertionError 已验证"。）
3. 缺口 3：五个 red 探针目录不存在（`tests/worker_config/`、`tests/worker_runtime/`、`tests/worker_receipt/`），且 `-m unittest tests.worker_config.type_map.probe` 要求三层都是包（需 `__init__.py`），图纸 `declarations.created` 只登记了目录、没写包文件。（处置：顺延到 T01/T02/T03/T04/T05 —— 建目录时一并建 `__init__.py`，否则红步命令永远不是"断言红"。）
4. 缺口 4：`dispatch.requested` 今天没有任何三轴/md/config 字段：`ledger_shapes` 的 `dispatch.requested` 形状只到 runner/prompt/fingerprint；`dispatch.DispatchSpec` 只有 9 个字段（无 `worker_type`/`artifact_kind`/`stage`）；`parse_spec._require_keys` 的白名单会**拒绝**未知键，所以三轴今天连 spec 都进不去。D-05 只点名了 `ledger_shapes.py`，而真正写 payload 的 `requested_payload` 与 `DispatchSpec` 字段面没被任何交付物 shape 点名。（处置：需要督导决策 —— 确认"改 `DispatchSpec` + `requested_payload`"仍算 T02 的 D-04 范围；若不认，则要补一条交付物或顺延 T03。）
5. 缺口 5：`dispatch.started` / `dispatch.deferred` 不在 `ledger_core` 事件闭集（闭集只有 `dispatch.requested`/`dispatch.ended`，能力表也只有这两条允许 supervisor），"ended 必须有 started"在入口不存在；`once` 的真实顺序是**先跑 runner，再在同一把锁里写 requested+ended**（`src/codist/dispatch.py:486-498`），与 T03 要求的"runner 执行时 started 已落账"正好相反。（处置：顺延到 T03 的 D-04/D-05/D-07；这条是 T03 的核心施工面，不是干跑能补的。）
6. 缺口 6：`BLOCK_ROUTE_MISMATCH` 在仓库里**没有任何定义** —— 不在 `flow_model.BLOCKED_CODES`（实测 8 码：`BLOCK_AMEND_BUDGET`/`BLOCK_AUTH_REQUIRED`/`BLOCK_CONFIRM_REQUIRED`/`BLOCK_LEDGER_UNRECOVERABLE`/`BLOCK_REQUIREMENT_CONFLICT`/`BLOCK_REVIEW_WAIVER`/`BLOCK_SCOPE_CHANGE`/`BLOCK_VERDICT_CONFLICT`），也不在 `code_registry.KNOWN_REJECT_CODES`。图纸 §4.4 与 §6.1 把它当作"已存在的阻塞码"来描述，与仓库事实不符。（处置：需要督导决策 —— 要么在 T02 里把它定义成阻塞码并进 8 码闭集（那就同时改了 `flow_model`），要么把 AC-166/c1 的判据改成已登记码；无论哪条，§4.4/§6.1 的口径都要改，本干跑不代决。）
7. 缺口 7：四条业务拒绝码 `E_WORKER_TYPE_UNKNOWN`、`E_WORKER_KIND_MISMATCH`、`E_DISPATCH_NO_STAGE`、`E_DISPATCH_MULTI_ARTIFACT` 都不在 `code_registry.KNOWN_REJECT_CODES`（实测 False）。（处置：顺延 —— 图纸 §6.1 已把它们登记为码表债，owner=supervisor、到期=M7 收口前；干跑照抄该处置，不新增"登记后自动收紧"的承诺。）
8. 缺口 8：类型 md 与漂移判定的输入面都不存在 —— 仓库根没有 `worker/` 目录（`worker/code.md` 待 D-04 新建）；`skill_drift` 要读的 skill 描述目前只有 `skills/` 5 片 + 1 片路由，而 `doctor.check_skills`（`src/codist/doctor.py:722`）只统计切片行数、不做"映射表 ↔ `worker/` 目录 ↔ skill 描述"三者比对。（处置：顺延到 T01 —— D-03 夹具、D-04 md 样本、D-06 doctor 接线三件一起落；读不到 skill 清单按漂移 fail-closed。）
9. 缺口 9：五组夹具目录全部不存在：`tests/fixtures/worker/`（含 `config/`、`dispatch/`、`budget/`、`receipt/`、`authority/`）。（处置：顺延到 T01/T02/T03/T04/T05 各自的 D-03。）
10. 缺口 10：`docs/WORKER.md` 不存在（T06/D-01 新建）；`dispatch/DRW-0020/T06/cross-drawing.md` 不存在（D-03 新建）。（处置：顺延到 T06；注意 DRW-0021 的 T06/D-04 也声称"更新"同一份 `docs/WORKER.md`，见 DRW-0021 缺口 11。）
11. 缺口 11：`worker_receipt#require_receipt_for_submit` 的消费方 `codist.submit` 不存在（`§5.3` 说"提交入口必须调用它"，今天没有对象可调）。（处置：顺延到 DRW-0021 的 T02 —— 本图只交付被判定的那一侧，跨图消费由 DRW-0021 的 Submit 类证明；本图不越界实现。）
12. 缺口 12：八类同轮命令（C-08）今天退 1，因为八个类都在同一个不存在的文件里；`{python}` 的真实解释器是 `py`（3.12.9），点号导入依赖 `tests` 是包 —— `tests/__init__.py` 存在，这一条成立。（处置：已处置 —— 施工后再复跑；包结构今天已满足，不需要额外动作。）

## 缺口处置表

| # | 处置 | 证据/去向 |
|---|---|---|
| 1 | 已处置：干跑不实现，实现归 T01/T04/T02–T05 | 三条 `--help` 实测退出码 1（本记录命令表 #1–#3） |
| 2 | 已处置：施工轮首动作建文件；收据照抄 ImportError 原文 | 命令表 #4–#17 的真实报错行；`tests/test_worker_contract.py` `Test-Path` = False |
| 3 | 顺延 T01/T02/T03/T04/T05：建目录 + `__init__.py` | `Test-Path tests/worker_config`、`tests/worker_runtime`、`tests/worker_receipt` 均 False；`tests/__init__.py` 存在 |
| 4 | 需要督导决策：`DispatchSpec` + `requested_payload` 是否算 T02/D-04 | `src/codist/dispatch.py:130-136`（白名单）、`:202-207`（`requested_payload`）、`DispatchSpec` 字段实读 |
| 5 | 顺延 T03：D-04/D-05/D-07 | `src/codist/ledger_core.py:83-84`（闭集）、`:141-142`（能力表）、`src/codist/dispatch.py:486-498`（`once` 顺序） |
| 6 | 需要督导决策：定义/登记 `BLOCK_ROUTE_MISMATCH` 或改 AC-166/c1 判据；同步改 §4.4/§6.1 | `flow_model.BLOCKED_CODES` 实读 8 码（无该码）；`KNOWN_REJECT_CODES` 成员 False |
| 7 | 顺延（M7 收口债，owner=supervisor，到期 M7 收口前） | 四个码在 `KNOWN_REJECT_CODES` 实测 False；图纸 §6.1 已登记 |
| 8 | 顺延 T01：D-03/D-04/D-06 | `Test-Path worker` = False；`doctor.check_skills` 源码 `src/codist/doctor.py:722`；`doctor --skills` 只输出切片行数 |
| 9 | 顺延 T01/T02/T03/T04/T05 的 D-03 | `Test-Path tests/fixtures/worker` = False |
| 10 | 顺延 T06：D-01/D-03 | `Test-Path docs/WORKER.md` = False；`Test-Path dispatch/DRW-0020/T06/cross-drawing.md` = False |
| 11 | 顺延 DRW-0021/T02（跨图消费方） | `py -B -m codist.submit --help` 类同缺模块；`src/codist/submit.py` 不存在 |
| 12 | 已处置：施工后复跑 C-08 | 命令表 #18 实测退 1；`tests/__init__.py` 存在 |

## rev2 干跑

- 图纸：`drawings/DRW-0020.md` **rev2**，机器块 `drawing_hash` 前 8 位 `b0fbcd5f`
  （全值 `b0fbcd5f0cdf004b33d9ade6aa5a711ea6144b8add95e288040b87271a3daf82`）。
- 本段 `at`：`2026-11-17T01:18:48+08:00`（`Asia/Shanghai`）。执行顺序可核：rev2 评审记录
  `reviews/DRW-0020.rev2.review.json` 先落盘；本段在它之后、**督导注册之前**执行。干跑开始时账本
  末条是 `seq=249`（`operator.override`，2026-11-16T17:01:27Z）；最后一次 `milestones.confirmed`
  是 `seq=248`；没有 `DRW-0020` rev2 的 `drawing.validated`。
- 隔离副本：`%TEMP%\codist-dryrun-20261117-011832`（`%TEMP%` 下；复制 `src / tests / prd / arch / ledger / drawings /
  reviews / docs / skills / reqdiscuss` 与两图 dispatch 目录；排除 `.git`、`run`、`__pycache__`、
  日志）。三轴：`artifact_kind=drawing` / `stage=已出图未开工` / `runner=只读`。
- 不写真账本：真实 `ledger/current.jsonl` 的 sha256 在干跑前后同为 `304c5e25f74cdbe39b2ca852551fdb0be0cf7eee7e7806901c31a0c59338a142`；
  副本内的账本另行计算，不回流。
- 解释器：`{python}` = `py`（Python 3.12.9）；全部 `py -B`，`PYTHONPATH=src`。

### 步骤命令与真实退出码（22 步，逐任务）

| # | 任务/步 | 命令 | exit | 这一步现在能跑到哪 |
|---|---|---|---|---|
| 1 | T01/1（red，expect 1） | `{python} -m unittest tests.worker_config.type_map.probe` | 1 | red 步：exit 1；失败形态是 `ModuleNotFoundError`，不是 `AssertionError`；ModuleNotFoundError: No module named 'tests.worker_config' |
| 2 | T01/2（green，expect 0） | `{python} -m unittest tests.test_worker_contract.Types` | 1 | green 步：exit 1；AttributeError: module 'tests.test_worker_contract' has no attribute 'Types' |
| 3 | T01/3（green，expect 0） | `{python} -m unittest tests.test_worker_contract.PromptDocs` | 1 | green 步：exit 1；AttributeError: module 'tests.test_worker_contract' has no attribute 'PromptDocs' |
| 4 | T02/1（red，expect 1） | `{python} -m unittest tests.worker_runtime.check_axes.probe` | 1 | red 步：exit 1；失败形态是 `ModuleNotFoundError`，不是 `AssertionError`；ModuleNotFoundError: No module named 'tests.worker_runtime' |
| 5 | T02/2（green，expect 0） | `{python} -m unittest tests.test_worker_contract.Stage` | 1 | green 步：exit 1；AttributeError: module 'tests.test_worker_contract' has no attribute 'Stage' |
| 6 | T03/1（red，expect 1） | `{python} -m unittest tests.worker_runtime.round_budget.probe` | 1 | red 步：exit 1；失败形态是 `ModuleNotFoundError`，不是 `AssertionError`；ModuleNotFoundError: No module named 'tests.worker_runtime' |
| 7 | T03/2（green，expect 0） | `{python} -m unittest tests.test_worker_contract.Events` | 1 | green 步：exit 1；AttributeError: module 'tests.test_worker_contract' has no attribute 'Events' |
| 8 | T03/3（green，expect 0） | `{python} -m unittest tests.test_worker_contract.Budget` | 1 | green 步：exit 1；AttributeError: module 'tests.test_worker_contract' has no attribute 'Budget' |
| 9 | T04/1（red，expect 1） | `{python} -m unittest tests.worker_receipt.check_receipt.probe` | 1 | red 步：exit 1；失败形态是 `ModuleNotFoundError`，不是 `AssertionError`；ModuleNotFoundError: No module named 'tests.worker_receipt' |
| 10 | T04/2（green，expect 0） | `{python} -m unittest tests.test_worker_contract.Receipt` | 1 | green 步：exit 1；AttributeError: module 'tests.test_worker_contract' has no attribute 'Receipt' |
| 11 | T05/1（red，expect 1） | `{python} -m unittest tests.worker_runtime.require_role.probe` | 1 | red 步：exit 1；失败形态是 `ModuleNotFoundError`，不是 `AssertionError`；ModuleNotFoundError: No module named 'tests.worker_runtime' |
| 12 | T05/2（green，expect 0） | `{python} -m unittest tests.test_worker_contract.Authority` | 1 | green 步：exit 1；AttributeError: module 'tests.test_worker_contract' has no attribute 'Authority' |
| 13 | T05/3（green，expect 0） | `{python} -m unittest tests.test_worker_contract.SelfReview` | 1 | green 步：exit 1；AttributeError: module 'tests.test_worker_contract' has no attribute 'SelfReview' |
| 14 | T06/1（green，expect 0） | `{python} -m unittest tests.test_worker_contract.Types` | 1 | green 步：exit 1；AttributeError: module 'tests.test_worker_contract' has no attribute 'Types' |
| 15 | T06/2（green，expect 0） | `{python} -m unittest tests.test_worker_contract.PromptDocs` | 1 | green 步：exit 1；AttributeError: module 'tests.test_worker_contract' has no attribute 'PromptDocs' |
| 16 | T06/3（green，expect 0） | `{python} -m unittest tests.test_worker_contract.Stage` | 1 | green 步：exit 1；AttributeError: module 'tests.test_worker_contract' has no attribute 'Stage' |
| 17 | T06/4（green，expect 0） | `{python} -m unittest tests.test_worker_contract.Budget` | 1 | green 步：exit 1；AttributeError: module 'tests.test_worker_contract' has no attribute 'Budget' |
| 18 | T06/5（green，expect 0） | `{python} -m unittest tests.test_worker_contract.Receipt` | 1 | green 步：exit 1；AttributeError: module 'tests.test_worker_contract' has no attribute 'Receipt' |
| 19 | T06/6（green，expect 0） | `{python} -m unittest tests.test_worker_contract.Authority` | 1 | green 步：exit 1；AttributeError: module 'tests.test_worker_contract' has no attribute 'Authority' |
| 20 | T06/7（green，expect 0） | `{python} -m unittest tests.test_worker_contract.SelfReview` | 1 | green 步：exit 1；AttributeError: module 'tests.test_worker_contract' has no attribute 'SelfReview' |
| 21 | T06/8（green，expect 0） | `{python} -m unittest tests.test_worker_contract.Types tests.test_worker_contract.PromptDocs tests.test_worker_contract.Stage tests.test_worker_contract.Budget tests.test_worker_contract.Events tests.test_worker_contract.Receipt tests.test_worker_contract.Authority tests.test_worker_contract.SelfReview` | 1 | green 步：exit 1；AttributeError: module 'tests.test_worker_contract' has no attribute 'SelfReview' |
| 22 | T06/9（green，expect 0） | `{python} -m unittest tests.test_worker_contract.Docs` | 1 | green 步：exit 1；AttributeError: module 'tests.test_worker_contract' has no attribute 'Docs' |

### 结论口径

- 五条 red 探针都退 1，但失败形态是 `ModuleNotFoundError`，不是 `expect` 写的
  `AssertionError`：红得“对”，却不是施工轮要的断言红；实现与探针都还没落地。
- 指向 `tests/test_worker_contract.<Class>` 的 17 条 green 步全部退 1，失败形态是 `AttributeError`
  （文件存在、类不存在），同样不是 `AssertionError`。
- 本段**不**执行 `codist.drawing check`（会写 `drawing.validated`），也不提交、不进提交门、
  不跑 codex；`review=not_applicable`。

### rev2 缺口

rev1 的 1–12 条缺口与处置**保留**；其中缺口 2 的「`tests/test_worker_contract.py`
不存在」已被下面的缺口 13 更新（文件已存在但缺类），其余事实与处置仍成立：三个模块仍不存在、
五组夹具与 `docs/WORKER.md` 仍不存在、`DispatchSpec` / 事件闭集 / 码表债等事实未变；本轮新增只有
一条，因为共享契约测试文件的**事实变了**（rev1 记“不存在”，本轮记“存在但缺类”）：

13. 缺口 13：`tests/test_worker_contract.py` 已经存在（17786 字节，2026-11-16 20:50），但里面只有
    `ReviewEntry` / `CodeTypeBoundary` 两个类；本图需要的九个类 `Types / PromptDocs / Stage / Budget /
    Events / Receipt / Authority / SelfReview / Docs` 一个都没有。22 条步骤里 17 条指向该文件的类，
    实测全部退 1，失败原文是 `AttributeError: module 'tests.test_worker_contract' has no attribute
    '<Class>'`（T06/8 是 8 个 `AttributeError`），**不是**各步 `expect` 写的 `AssertionError`。
    （处置：顺延到 T01 —— DRW-0020 首建 M7 九类区段；只在该既有文件追加，不整文件重写，T02–T06
    共用同一区段。证据：命令表 #2/#3/#5/#7/#8/#10/#12/#13、#14–#22 的 `AttributeError` 原文；
    `ast` 读出的类名只有 `ReviewEntry` / `CodeTypeBoundary`。）


### rev2 缺口处置表

| # | 处置 | 证据/去向 |
|---|---|---|
| 13 | 顺延到 T01：在既有契约测试文件追加 M7 九类区段，不整文件重写 | 17 条命令的 `AttributeError` 原文；`tests/test_worker_contract.py` = True（17786 字节）；`ast` 类名 `ReviewEntry`/`CodeTypeBoundary` |
