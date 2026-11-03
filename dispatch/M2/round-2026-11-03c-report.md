# M2 第 6 轮报告（fix-round-2026-11-03c）

> **结论先行**
>
> - **DRW-0005 rev4 已注册**：`operator.override` seq **113**、`drawing.validated` seq **114**、`drawing_hash=682704d1aea9a16af0a16a664d7485061a61575d356b4a4cbf4d627ad8959719`；账本 112 → **114**，seq108（M2 收口）一字未动。
> - **round5d 的 P1 两半都已处置**：EP-05 删除（`codist.prd check` 已由 DRW-0002 EP-08 / DRW-0004 EP-02 登记，本图不再第三次登记）；REQ-62 的实现（`drawing_selfproof.check_deliverable_trace`）/ AC-81 / 步骤归 **T02**，入口面接在 EP-04 上（W-05）。
> - **两条 P2 已修**：W-04/05/06 换成三份**合法参数**夹具（各自只触发目标规则的一条 block，断开目标检查器后同一命令 exit 0）；`drawing_selfproof.py` 进 T02 交付物清单 + 架构模块 + 接线。
> - **机器验收全绿**：full check `[]` 连跑两次（事件数保持 114）；**1123 tests OK**；9 张图 `--stage list` 全 pass；ledger / plan / claims / sources 全 exit 0。
> - **R2 不报“已收口”**：codex round6 只读复审因 **API 配额 403** 未能执行（两次），已写 `dispatch/M2/round-2026-11-03c-blocked.md`；`created_by` 语义仍待 codex 明确接受。
> - 提交：`59c1038`（rev4 注册 + 夹具 + 评审记录）、`f335e7c`（文档归零）；本报告文件另提交。

## 1. 结果总表

| 项 | 状态 | 关键事实 |
|---|---|---|
| R2：DRW-0005 rev4 | **已注册，待复审** | `@3` rev4；override 113 / validated 114；full check `[]`；幂等 |
| round5d **P1**（EP-05 换属主） | **已处置** | 删除 EP-05；REQ-62 归 T02；W-05 = EP-04 → `drawing_selfproof#check_deliverable_trace` |
| round5d **P2**（W-04/05/06 负例） | **已关闭（机器）** | 三份夹具、合法参数、目标码唯一、断开即失效 |
| round5d **P2**（drawing_selfproof 交付物） | **已关闭** | T02 D-03 + `architecture.modules.drawing_selfproof` + W-05 |
| 账本 | 112 → **114** | 只追加 override 113 + validated 114；seq108 未动 |
| 全量测试 | **1123 tests OK** | 注册后复跑（150.932s） |
| codex round6 | **未执行** | 403 `Insufficient user quota`（¥-0.015426），两次 request id 已记入 blocked |
| 边界 | 未越权 | 只此一条 override、只改 DRW-0005；未 push、未重启 DSH、未改其它图/里程碑 |

## 2. 关键决定：EP-05 与 REQ-62 的入口层

本轮没有“新建一条真 CLI”的授权（M2 已冻结、`codist.drawing` 属 DRW-0002），所以按**写实**处理：

- `codist.prd check` 是**既有入口**，已由 DRW-0002 EP-08（created_by T08）与 DRW-0004 EP-02（created_by T04）登记；本图第三次登记 + 记 T03 就是换属主。**删除 EP-05**，同时删掉 T05 的 `prd check` 入口 e2e。
- REQ-62 的判定在 `drawing_selfproof.check_deliverable_trace`，由本图 T02 建设：D-03 交付物（REQ-62/REQ-69）、AC-81 与步骤 C-03（`tests.test_deliverable_trace`）一起归 T02；`prd_checks.py` 退为 T03 的 `infrastructure{owner,reason}`，不再冒充 REQ-62。
- **入口层回答**：REQ-62 的入口层承载面 = **EP-04**（`codist.drawing check drawings/DRW-0005.md --stage list`，`run_checks` 对 `@3` 图无条件调用 `check_deliverable_trace`）；规则层 = T02 的 C-03；`codist.prd check` 与 REQ-62 无关。**不再说“入口真实性已关闭”**。

| 变更 | rev3 → rev4 |
|---|---|
| 入口 | 5 → 4（删 EP-05）；EP-01..EP-04 不变 |
| 接线 | W-05 从 EP-05→`prd_checks#check_consistency` 改为 EP-04→`drawing_selfproof#check_deliverable_trace`；W-04/05/06 负例换真夹具 |
| 模块 | 去 `prd_checks`，补 `drawing_selfproof`（domain） |
| 交付物 | T02 +D-03 `drawing_selfproof.py`；T03 `prd_checks.py` 改 `infrastructure`；T03 只留 sources/REQ-70/AC-89 |
| 未变 | `scope`（8 REQ / 8 AC）、`milestone=M2`、`entry`、`forbidden`、schema `@3`、任务数 5 |

## 3. 真实负例（W-04/05/06）

三份新夹具 `tests/fixtures/wiring/`（每份 `@3`、钉 PRD-0001 rev16、只带一条缺陷）。这是本轮唯一新增的文件（授权表没列，但“合法参数 + 目标规则自己拒绝”必须有可跑的输入；旧夹具与旧期望一条未改）。

| wiring | 夹具 | 命令 | exit | 唯一 code | 断开目标检查器后 |
|---|---|---|---|---|---|
| W-04 → `drawing_relations#check_relations` | `relation-defect.md` | `{python} -m codist.drawing check tests/fixtures/wiring/relation-defect.md --stage list` | 2 | `E_MODULE_UNREACHABLE` | exit 0 / `[]` |
| W-05 → `drawing_selfproof#check_deliverable_trace` | `trace-defect.md` | 同前缀 `trace-defect.md` | 2 | `E_AC_NOT_EXECUTED` | exit 0 / `[]` |
| W-06 → `entry_authority#check` | `cross-authority.md` | 同前缀 `cross-authority.md` | 2 | `E_ENTRY_CROSS_AUTHORITY` | exit 0 / `[]` |

“断开”是进程内替换：去掉 `drawing.CHECK_MODULES` 里的 `drawing_relations` / 把 `drawing_checks.check_deliverable_trace` 换成 no-op / 把 `drawing_selfproof.entry_authority.check` 换成空实现，同一命令重跑（见 `reviews/DRW-0005.rev4.md` §2.3）。

## 4. codex 轮次与逐条处置

| 轮次 | 对象 | 结论 | 处置 |
|---|---|---|---|
| 5d | rev3 | 不能收口：P1（EP-05）+ 2 P2 | 转 rev4，本轮处置 |
| **6** | **rev4** | **未执行**：两次 403 `Insufficient user quota`（request id `202611030910034090761428268d9d61JeESqvy` / `202611030910311468183288268d9d61wQYDll4`） | 写 `round-2026-11-03c-blocked.md`；R2 不报收口 |

| round5d 条目 | 本轮处置 | 状态 |
|---|---|---|
| P1：EP-05 是既有入口换属主 | 删除 EP-05 与对应步骤；引用 DRW-0002 EP-08 / DRW-0004 EP-02 的既有登记 | 已处置（待复审接受） |
| P1：EP-05 不承载 REQ-62 | REQ-62 实现/AC/步骤归 T02；入口面接 EP-04（W-05）；`prd_checks` 退为 infrastructure | 已处置（待复审接受） |
| P2：W-04/05/06 负例只证参数解析 | 三份合法参数夹具 + 断开即失效对照 | 已关闭（机器） |
| P2：`drawing_selfproof.py` 未进交付物 | T02 D-03 + 模块 + 接线 | 已关闭（机器） |
| 评审要求：`created_by` 语义被明确接受 | `reviews/DRW-0005.rev4.md` §3.2 写清：本图不创建 CLI，入口面按 REQ-58/69 记 authority 属主、原始 CLI 作者另记；若要求 created_by=CLI 原始作者，需 schema 级“引用”表示法 | **开**（待 codex，见 blocked） |

## 5. 提交清单

| 提交 | 内容 |
|---|---|
| `59c1038` | `M2 R2 rev4: DRW-0005 rev4 注册（删 EP-05、REQ-62 归 T02、W-04/05/06 真负例）`——图纸、三份夹具、rev4 注册产物、账本 2 行、dry-run、评审记录 |
| `f335e7c` | `M2 R3 rev4: 文档归零（PROGRESS/TODO/设计 §8 写 rev4 结果）` |
| 本报告文件 | 另有一个报告提交，不在上表；以 `git log` 为准 |

## 6. 可复核收据（命令 + 当次关键输出）

| 命令 | 结果 |
|---|---|
| `py -m codist.drawing check drawings/DRW-0005.md --stage full --require-checks --json` | `[]`，exit 0；复跑 `[]`，事件数 **114**（幂等） |
| 副本里**不加** override 的 full check | 只剩 `E_MILESTONE_NOT_READY`（冻结门，预期） |
| 副本里 override + full check | `[]`，exit 0；副本事件 112 → 114；产物 `verdict=pass` |
| `py -m unittest discover -s tests -t .` | `Ran 1123 tests in 150.932s` / `OK`（注册后） |
| 8 条 AC 的同签名命令（8 模块） | `Ran 102 tests` / `OK` |
| `py -m codist.ledger verify --full` | exit 0 |
| `py -m codist.plan --check` | `docs\PROGRESS.md 与派生结果一致`，exit 0 |
| `py -m codist.claims check` / `py -m codist.sources check --prd prd/PRD-0001.md` | exit 0 / “codist：全部章节都有判定” |
| 9 张图 `--stage list` | DRW-0001/0002/0003/0004/0005/0007/0008/0009/0010 全 pass |
| 三份夹具命令 | `E_MODULE_UNREACHABLE` / `E_AC_NOT_EXECUTED` / `E_ENTRY_CROSS_AUTHORITY`，均 exit 2 |
| 断开目标检查器后同三条 | 均 `[]`、exit 0 |
| `py -m codist.portability check --all` | `清理 0 处，冻结 69 处`，exit 0 |
| `py -m codist.prd check` / `milestones check` / `doctor --json` | 全 exit 0（doctor：interpreter/package/repository/credentials/host 全 ok） |

**中间态说明（不隐瞒）**：注册前工作树是“未注册的 rev4”，`_latest_blocks` 会排除未注册块、PROGRESS 也派生为“未注册”，套件因此出现 9 个失败（PROGRESS 5 + owner handover 3 + portability 1）。其中 portability 是我初稿误写盘符路径，已删；其余在注册 + `plan --write` 后消失，复跑 1123 OK。

## 7. 仍开着什么

1. **codex round6 未执行（最高优先）**：配额 403，两次；`created_by` 语义未获评审确认，R2 不报收口。需要 operator 恢复配额或指定替代评审通道，见 blocked。
2. **DRW-0002 handover 的 `capability_ref` 语义错**：把 `prd_checks` 移交 T03 时写的是 REQ-62，但实现不在那；本轮授权只改 DRW-0005，未动 DRW-0002。已记进 `docs/TODO.md`（owner：DRW-0002 下次升版；到期：下一个里程碑开工前）。
3. **`codist/drawing@3` 缺“引用既有入口”表示法**：`created_by` 必须指本图 task_id，无法表达“引用别人的已登记入口”；若复审要求该语义，需要一次 schema 级改动，超出本轮授权。已记进 TODO。
4. **既有欠账**（不动）：L1.5 四条、claims 条款级细判、旧图整仓 `discover` 证据、M1/M2 摘要历史漂移。

**未做**：没有第二条 override、没有 rev5、没有改其它图/里程碑、没有 push、没有重启/新建 DSH 服务、没有伪造 codex 结论。
