# M1 收尾派工书（给派工/评审会话）

> 读者：`session-5b2ce889`（继续施工与评审）。本文件是**要求**，不是计划：
> 每一节都能直接变成图纸任务，收据都能直接跑。
> 生成依据：2026-10-23 对 M1 施工结果的独立审计（见 §1）。

## 0. 目标与硬边界

**目标**：把 M1 的 30 条需求补到"实现无误 + 全部有图纸"，让 M2 的图纸可以画。

| 边界 | 说明 |
|---|---|
| 只做 M1 | REQ-34…40（M2 的变更与预算）**一条都不许提前实现**，只在最后给出"M2 还剩什么"的对照表 |
| 不升 PRD（除一处） | 只有 REQ-41 的 `glossary` 必须写进 PRD 正文（rev9）。**rev9 必须在 REQ-37 落地之后**，否则 rev21/rev22 立刻变红 |
| 不用 amend | `codist.drawing amend`（REQ-38）还不存在；本轮改图纸一律走"手工升 revision + 重签"，并在收口里记明 |
| 不加依赖 | 只用标准库；不加 pyproject 依赖 |
| 不关新检查 | 每落地一个新码，立刻拿 rev21 与 rev22 跑 `drawing check`；红了的修图纸，**不许把新码改成 warn 来放行** |

## 1. 审计基线（你要复核的对象）

我按 PRD 口径自己造例子跑了一遍（脚本在 `F:\codist-dryrun\verify_m1.py`、`verify_req50.py`、`m1_status.py`），结论：

| 项 | 结果 |
|---|---|
| 全量测试 | **400 通过**；干净克隆（`git clone F:\codist`）里也是 400 通过 |
| 五道门禁 | `prd / sources / milestones / plan / drawing check` 全 0；克隆里 `ledger verify --full` 也 0 |
| 账本 | 38 条事件，最后一条 `drawing.validated rev21`；**没有任何 task.* 事件** |
| REQ-54 四条命令 | 半账本上 prd/drawing/plan 都退出 2 且首行带码；`milestones` 的拒绝对，但只在 `confirm` 上（合同如此） |
| REQ-55 DSH | 四码齐；golden cookie 逐字节稳定；换 authority 换名；无真实网络 |
| REQ-50/47/48 | rotate 空段幂等（只多一个 `.lock`）；篡改夹具 2；`system.recovered` 只允许 validator |

**审计发现（本轮要修的）**：

| # | 位置 | 现象 | 证据 |
|---|---|---|---|
| D1 | `src/codist/scope_drift.py:143` | 空的新文件被判成"修改"：git 对空文件不发 `---/+++`，`is_new` 取不到 | `parse_diff` 对 `new file mode` 的空文件返回 `is_new=False` → T01 的 `.gitkeep`、空 `current.jsonl` 会被自己的工具判越界 |
| D2 | `ledger_core.allowed_roles` | 能力表只覆盖 **10/31**；未登记类型默认返回 `{"supervisor"}` | `allowed_roles("not.a.type") → frozenset({'supervisor'})`；REQ-03 明写"未登记的类型一律不得发起，不默认放行给任何人" |
| D3 | 图纸 rev21 EP-03 | EP-03 由 T02 创建，但 `recover` 要改 `ledger#main`（T01 的属主） | 施工时 T02 真改了 `ledger.py`；`scope_drift` 判 T02 的提交为 `E_SCOPE_DRIFT` |
| D4 | T03 的两个改动 | 改了 T06 的 `test_cli_exit.py`（`unlink(missing_ok=True)`）与 T04 的 `test_plan_segments.py`（把自己加进直读白名单） | 反向判定 4 个提交时抓到；T03 的 must_not 明写"不得为了通过自检放宽校验" |
| D5 | `ledger_core.LedgerBusy` | 继承默认码 `E_SEGMENT_TAMPERED`，并发冲突被打印成"篡改" | T01 评审 p3 两次报过，未处置 |
| D6 | `dsh_bridge._read_secret` | 只认 `kind: client-connection`；当前 DSH 的同一条记录写的是 `kind: grant`（键名仍是 `records/client-connection/browser-session`） | 投递本文件时实测：`E_DSH_UNREACHABLE: ValueError: missing or ambiguous browser-session record`；单测用的夹具是旧形状，所以全绿 |

**M1 欠账（30 条里 22 条没有图纸，其中这些完全没实现）**：

| REQ | 缺口 | 证据 |
|---|---|---|
| REQ-03 | 能力表 10/31 + 默认放行 | 见 D2 |
| REQ-05 | `codist.doctor`（AC-08）、`codist.portability`（AC-09）两个模块都不存在 | `importlib.util.find_spec("codist")` 为 None；两个 `-m` 目标解析不到 |
| REQ-20 / AC-30 | 图纸的 `milestone` 必须属于已确认划分——没实现 | 把 rev21 的 `milestone` 改成 `M9`，`drawing check` **pass** |
| REQ-37 | PRD 升版不追溯历史图纸——没实现 | `drawing_prd._check_prd_document` 拿磁盘 PRD 对 revision |
| REQ-41 | 无 `glossary`、无 `E_TERM_UNDEFINED` | `prd_schema` 无此字段；码表无此码 |
| REQ-42 | 无 `E_FIELD_NO_REQUIREMENT`；`intent` / `prerequisite` 词表未校验 | 码表无此码 |
| REQ-43 | `E_MODULE_UNREACHABLE` / `E_ENTRY_CREATED_TWICE` / `E_STEP_USES_LATER_ENTRYPOINT` 三码全无 | 码表无；`drawing check` 不查 |
| REQ-44 | `E_DRY_RUN_MISSING` / `E_DRY_RUN_OPEN` 全无 | 码表无；干跑记录只靠人 |
| REQ-45 | `kind: baseline` 未进 schema | `drawing_schema` 无；`drawing_task` 无 |
| REQ-46 | 后半（图纸读里程碑的起止与 `after`）没实现 | 同 AC-30 |
| REQ-49 | 未安装：当前解释器里没有 `codist` | `-m codist.plan` 无 `PYTHONPATH` 时 ModuleNotFoundError |

## 2. 第一批：DRW-0001 rev22（只修缺陷，不加模块、不动 PRD）

milestone 仍是 M1，`prd` 仍钉 rev8 `38f4e15c…`。**五个任务扩合同 + 一条冒烟**，不新增任务、不新增模块。

| 任务 | 扩展内容（写进既有 D/X/C 编号，或新增 D-15/X-08/C-13） | 收据 |
|---|---|---|
| T01 | **D-15**：能力表补到 31/31，未登记类型返回空集（`allowed_roles("x") == frozenset()`），`append` 仍先拒未登记类型；**D-16**：新增 `E_LEDGER_BUSY` 进 `ledger_codes`（`LedgerBusy.code` 用它，cli 退出 4 不变），码表 4→5；**D-17**：`recover` 子命令的解析归 T01（`ledger#main` 的属主），图纸与事实对齐；**D-18**：`.gitignore` 第 7 行的处置——先撤掉跑全量，树脏则保留并在图纸 known-gap 里写明依据，树不脏则撤掉 | `X-08`：`allowed_roles` 覆盖 31/31 且未知为空；`X-09`：并发冲突打印 `E_LEDGER_BUSY` 不是 `E_SEGMENT_TAMPERED`；`C-13`：`{python} -m codist.ledger recover --root tests/fixtures/replay` 退出 0、`{python} -m codist.ledger` 退出 3 |
| T05 | **D-05**：rule ① 认 `new file mode`（`FileDiff.is_new` 由 `new file mode` 置位，不再依赖 `--- /dev/null`）；**D-06**：finding 带"该行内容摘要（≤60 字符）" | `X-04`：空的新文件放行、空文件出现在 `prd/**` 下仍拒；`C-06`：`{python} -m unittest tests.test_scope_drift` 退出 0 |
| T06 | **D-03**：`tests/test_cli_exit.py` 的半账本夹具自己造 HEAD（用 `Ledger(root).last()` 或复制 `current.jsonl` 后重建），不依赖工作区里被 `.gitignore` 的 `ledger/HEAD.json`；**撤掉** T03 加的 `missing_ok=True` | `X-02`：在没有 `ledger/HEAD.json` 的干净克隆里 `{python} -m unittest tests.test_cli_exit` 退出 0 |
| T07 | **D-03**：`_read_secret` 按**记录键**认（`records/client-connection/browser-session` 或该记录的 `@` 下标），不再按 `kind` 值；`kind` 兼容 `client-connection` 与 `grant`；文档 `docs/DSH-BRIDGE.md` §2 的样例同步改；补一条"当前形状"的夹具（`kind: grant`），并保留旧形状的用例。**D-04**：服务端拒绝时只报 `DSH operation rejected`，与 `docs/DSH-BRIDGE.md` §5 的"按 message 报，别猜"相反——二选一（把 message 截断到 ≤120 字符再报，或改文档与收据的措辞），并在收据里写明选了哪个 | `X-02`：两种形状都能签出同一 cookie；`X-03`：键名不对时报 `E_DSH_AUTH` 而不是 `E_DSH_UNREACHABLE`。`C-05`：`{python} -m unittest tests.test_dsh_bridge` 退出 0 |
| T03 | **D-02**：撤回两处越界——`test_cli_exit.py` 的 `missing_ok`、`test_plan_segments.py` 白名单里的 `tests/test_ledger_e2e.py`；e2e 的事件数断言改走读取面（`Ledger.events()`），不直读段文件 | `X-05`：`{python} -m unittest tests.test_ledger_e2e tests.test_plan_segments tests.test_cli_exit` 退出 0，且 `git diff` 不含那两个文件 |

**收口（仍在 T03）**：新增 **C-14**：对第一批的每个提交跑
`{python} -m codist.scope_drift check --diff <该提交的 diff> --drawing drawings/DRW-0001.md --task <T0x>`，**退出 0**（这是本轮最好的自检：工具判自己的施工）。

## 3. 第二批：DRW-0002「M1 契约收尾」（新图，milestone M1，钉 rev8）

为什么另起一张图：rev21 已有 11 个模块 / 7 个任务，第二批要动的 `prd_schema`、`prd_checks`、`drawing_schema`、`drawing_codes`、`drawing_graph`、`drawing_prd`、`drawing_checks`、`drawing_task`、`doctor`、`portability` 里有 9 个是 rev21 的图外模块；塞进 rev22 会撞 REQ-27 的规模上限（15 模块 / 60 任务），而且"修缺陷"与"补契约"不是一个变更理由。跨图依赖本轮**不需要**（第二批的任务不依赖 rev21 的任务）。

| 任务 | 需求 | 属主符号 | 交付 | 收据 |
|---|---|---|---|---|
| T01（entry） | REQ-37 | `drawing_prd#check_prd_consistency` | 图纸钉的 revision 从 registry 与账本历史取，不要求磁盘 PRD 同版；只有新 revision 的图纸必须钉最新已注册版本；PRD 升版后用 scope ∩ 变更 REQ/AC 求交判断该图是否失效 | `X-01`：把 PRD 升到 rev9（fixture）后，钉 rev8 的 rev21 仍通过；钉 rev9 的新图才要求 rev9。`C-03`：`{python} -m unittest tests.test_drawing_prd_history` 0 |
| T02 | REQ-43 | `drawing_graph#check_graph`、`drawing_codes#E_MODULE_UNREACHABLE` 等 | 三码落地：模块可达、入口唯一创建者、步骤不许用后置入口；**落地后立刻拿 rev21/rev22 跑一遍**，红了修图不许关码 | `X-01`：三个反例各被拒；`X-02`：rev21/rev22 在新区校验下仍 pass |
| T03 | REQ-20 / AC-30 + REQ-46 | `drawing_schema#check_milestone`、`drawing_checks#...` | 图纸的 `milestone` 必须在 `docs/plan.milestones.json` 里；`after` 未完成时拒绝开工（读确认事件，不读文件存在） | `X-01`：`milestone: M9` 被拒；`X-02`：M2 的图在 M1 未完成时报"前置未完成"。`C-03`：`{python} -m unittest tests.test_drawing_milestone` 0 |
| T04 | REQ-44 | `drawing_checks#check_dry_run` | 干跑记录 `dispatch/<图纸>/dry-run.md` 必须存在且早于 `confirmation.at`；记录里的缺口未逐条处置（用固定小节格式）报 `E_DRY_RUN_OPEN` | `X-01`：缺记录拒、记录晚于确认拒、缺口未处置拒；`X-02`：rev21/rev22 的现有 dry-run 记录通过 |
| T05 | REQ-45 | `drawing_schema#check_task_kind`、`drawing_task#...` | `kind: baseline` 进 schema：交付物是断言与收据、`must_not` 必须含"不得改实现"、状态链不许跳 | `X-01`：baseline 任务跳状态被拒；`X-02`：缺"不得改实现"被拒 |
| T06 | REQ-42 | `drawing_schema#check_field_requirement`、`drawing_checks#...` | `E_FIELD_NO_REQUIREMENT`：每个必填字段至少一条 REQ 认领；`intent` 只许 red/green 且 red 的收据是"失败且原因匹配"；`prerequisite` 只许三谓词 + 参数按 id 校验 | `X-01`：三个反例被拒；`X-02`：rev21/rev22 通过（若红，按新码修图纸，不许豁免） |
| T07 | REQ-41 | `prd_schema#check_glossary`、`prd_checks#...`、`codes#E_TERM_UNDEFINED` | `glossary` 字段进 schema（术语/定义/谁写/何时写/字段/空态）；需求文本里出现的术语必须在表内；术语自身要有 `source_refs` | `X-01`：未定义术语被拒；`X-02`：样例 PRD 通过。**PRD rev9 由操作员在本任务落地后写** |
| T08 | REQ-05 | `doctor#check`、`portability#check` | 两个新模块 + 两个入口：`-m codist.doctor --json`（逐项判依赖、缺失即拒、机密只显示 set/unset）、`-m codist.portability check --all`（仓库内无绝对路径/盘符/主机名/凭据） | `X-01`：缺依赖时 doctor 退出 2；`X-02`：故意塞一条绝对路径时 portability 退出 2；`C-03`：两个命令在干净仓库上都退出 0 |
| T09（integration） | 全部 | — | 收口：九个入口的 e2e + 两批图纸的重新校验 + 干净克隆 | `C-0x`：见 §5 |

依赖：T01 是 entry（REQ-37 必须先落，否则一切 PRD 变更都会红图）；T02…T08 只依赖 T01；T09 依赖其余全部。

## 4. 顺序（不要乱）

```
0) DRW-0001 rev22 出了、三路评审过、注册（seq 39）
1) 第一批施工（T01/T05/T06/T03 扩展）→ 收口 C-14（工具判自己的提交）→ 全量 + 克隆
2) DRW-0002 出了、三路评审过、注册（seq 40+）
3) 第二批：T01(REQ-37) 必须第一个收口
4) 第二批其余任务；每落一个新码就拿 rev21/rev22/DRW-0002 跑 drawing check
5) 操作员写 PRD rev9（glossary）+ 注册 → 复跑：rev21/rev22/DRW-0002 必须全部仍 pass（REQ-37 的验收）
6) 收口：干净克隆 + scope_drift 反向判全部提交 + M2 对照表
```

## 5. 收口判据（全绿才算 M1 完成）

| # | 判据 | 怎么验 |
|---|---|---|
| 1 | 全量测试通过，且新增测试不少于 40 条 | `{python} -m unittest discover -s tests -t .` |
| 2 | 五道门禁 + 两张图的校验全 0 | `prd/sources/milestones/plan/drawing check` |
| 3 | 干净克隆（无 `ledger/HEAD.json`、无 `.lock`）里 1–2 仍然全绿 | `git clone` 到临时目录再跑 |
| 4 | 每个修复提交经 `scope_drift` 反向判为 0 | `C-14` 的做法逐提交跑 |
| 5 | REQ-37 成立：PRD rev9 注册后，钉 rev8 的两张图仍 pass | 注册 rev9 后复跑 |
| 6 | REQ-43/42 的码拿 rev21/rev22 跑不报 | `drawing check` 两张图 |
| 7 | `codist.doctor --json` 与 `codist.portability check --all` 在干净仓库退出 0 | 无 `PYTHONPATH` 也要成立（REQ-49） |
| 8 | 账本新增事件可解释：`prd.registered rev9`、`drawing.validated` × 2，不多不少 | `ledger/current.jsonl` |

## 6. 评审要求

| 要求 | 说明 |
|---|---|
| 每批至少三路 | codex（只读，`--sandbox read-only`）+ 一个**不知情**的独立会话（`subagent`）+ 机械自检（写脚本，别用嘴） |
| claude 那路可弃 | 本仓连续三轮零输出，不要把它当必需项；跑了没输出就记"无输出"并中止，不要等 |
| 每任务一份 | 施工回执 `dispatch/<图>/<任务>/r<N>/README.md` + 独立评审 `review.md`；评审必须给"能不能收口"的结论 |
| 轮收口一份 | 两批各一份总评：判据 1–8 的实测输出，不许只写"通过" |
| 结论要可执行 | 每条发现写：位置 + 现象 + 依据（命令与输出）+ 建议修法 + 定性（需求端/图纸端/施工端） |

## 7. 禁区

- 不实现 REQ-34…40 的任何一条（M2 的范围）；发现"不做它就补不完 M1"时，停下来问操作员，不要自己扩。
- 不动 `prd/PRD-0001.md`，除了 §4 第 5 步的 glossary（rev9）。
- 不改 `drawings/DRW-0001.md` 的机器块语义（rev22 只加任务扩展与那条冒烟）；不能为让新码变绿而改旧合同。
- 不把任何新码设为 `warn` 来放行既有产物。
- 不用 `codist.drawing amend`（未实现）；改图一律"手工升 revision + 重签"。
- 不写机器路径、主机名、凭据进仓库。

## 8. 收口时给操作员的对照表

最后一节必须回答"剩余的功能确实都在 M2 及以后"：一张表，55 条需求 × {所属里程碑、实现状态（已实现/已出图/未实现）、依据（模块或码名）}，并且：

- M1 的 30 条：**全部"已实现"**，每条给一个可复跑的命令或测试名；
- M2 的 5 条（REQ-34/35/36/38/39）：全部"未实现"，并各给一句"为什么它是 M2 而不是 M1"；
- 其余里程碑的条目：标"未出图"，不展开。
