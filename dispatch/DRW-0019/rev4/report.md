STATUS: done

# DRW-0019 rev4 报告：测试当入口 → 真实产品入口

## 结论

`drawings/DRW-0019.md` 已从 rev3 升到 **rev4** 并注册：`drawing.validated` seq **240**，
`revision=4`、`reason=repair`、
`drawing_hash=6ad867735236f3cdfc03efefc25f201e8b5aa1ed2db272af8b8d7dec091b5272`。
10 道门禁最终全 exit 0（04 是注册点，03 是注册后的 full 重放；08 首跑因注册后
`docs/PROGRESS.md` 过期退 2，`plan --write` 重生成后重跑 0），全仓套件
**2604 tests / OK**。只读自评审 4 轮，最终 **P0/P1/P2/P3 = 0/0/0/0**。

rev4 只做一件事：把 `dispatch/RUN8/compare.md` 实测出的「**测试当入口、探针当负例**」
换成真实产品入口，并让入口跟着 PRD `verify.kind` 走。

## 差异表（rev3 → rev4）

| 项 | rev3 | rev4 | 判据 |
|---|---|---|---|
| 入口 | 16 | **7** | 全部 `{python} -m codist.<模块>`，无 unittest |
| 其中测试态入口 | 12 | **0** | `invoke` / `e2e.cmd` 各 0 条 `-m unittest` |
| 接线 / 负例 | 16 / 16 | **8 / 8** | `negative.cmd` 全真 CLI、全 exit 2、互不相同 |
| 探针负例 | 12 | **0** | 无 `-m unittest` 负例 |
| `e2e.covers` | 0 条 | **8/8 条边** | W-01…W-08 全覆盖 |
| 负例码 | 8 种（含近似码） | **5 种已登记码** | 每个码字面成立 |
| 步骤 | 27（11 red / 16 green） | **27（8 red / 19 green）** | red 仍是测试、`expect_exit=1`、点名断言 |
| scope / milestone / 任务 / traces | — | **逐字段不变** | 12 AC / 8 REQ、M6、T01–T03 |

7 条入口与它支撑的 AC：

| EP | 命令 | 支撑 |
|---|---|---|
| EP-01 | `codist.findings --severity p2 --open` | AC-26（command，PRD 原文） |
| EP-02 | `codist.closure check --milestone M6 --root …/closed` | AC-73（command） |
| EP-03 | `codist.review run --type drawing --artifact … --root …` | AC-27、AC-28/c3·c4（cases） |
| EP-04 | `codist.review tick --root …` | AC-28/c1·c2（cases） |
| EP-05 | `codist.rules check` | AC-41（command，PRD 原文） |
| EP-06 | `codist.plan --check` | AC-42（command，PRD 原文） |
| EP-07 | `codist.doctor --skills` | AC-48（command，PRD 原文） |

`file`（AC-22）与 `manual`（AC-40/43/46/47）**没有 CLI 入口**：它们的证据是文件与人工
记录，挂命令等于把人工判据伪装成可执行。AC-73 在 PRD rev31 是 `command` 型（不是
cases），所以没有 case id 可点名；它的业务拒绝由 C-06 原样执行 PRD `verify.cmd` 证明。

## 证据表

| 门 | 命令 | 退出 | 证据 |
|---|---|---|---|
| 01 | `drawing check --stage list` | 0 | `run/01-stage-list.out`（`pass`） |
| 02 | `drawing audit` | 0 | `run/02-audit.out`（`pass：0 findings`） |
| 04 | `drawing amend --reason repair --of 3 --no-strict` | 0 | `run/04-amend.out`（seq 240） |
| 03 | `drawing check`（full 重放） | 0 | `run/03-full.out` |
| 05 | `drawing registry rebuild --check` | 0 | `run/05-registry.out`（109 条） |
| 06 | `drawing check drawings/DRW-0016.md --stage list` | 0 | `run/06-drw0016.out` |
| 07 | `prd check prd/PRD-0001.md` | 0 | `run/07-prd.out`（190 warn / 0 block） |
| 08 | `plan --check` | 0 | `run/08-plan.out`（`与派生结果一致`） |
| 09 | `claims check` | 0 | `run/09-claims.out` |
| 10 | `unittest discover -s tests -t .` | 0 | `run/10-unittest-all.out`（2604 tests OK） |

注册事实与反查：`drawing_hash` 在 `confirmation` / 重算 / `DRW-0019.rev4.json` / 账本
事件四处全等；registry 109 条与账本一致；占位
`reviews/DRW-0019.rev4.placeholder.json` 通过 `review_placeholder check`；干跑
`dispatch/DRW-0019/dry-run.md` 追加 rev4 段。

## 评审计数

| 轮 | 结论 | 修了什么 |
|---|---|---|
| r1 | `P0/P1/P2 = 0/1/1` | 负例近似码（W-06/W-08）、`review run/tick --root` 出处 |
| r2 | `0/2/2` | W-08 码语义、W-02 结构码 vs 业务拒绝、W-04 字段级类型、D-06 与 T07 重叠 |
| r3 | `0/0/1` | W-08 移出的 SKILL_DRIFT 断言没有落点（C-11 只跑 SkillInventory） |
| **r4** | **`0/0/0/0` pass** | 无 |

评审者只读、不跑测试套件；结论是“图纸静态合同通过”，不代表实现/测试已通过。原文在
`codex-r1.md`…`codex-r4.md`，每轮修法进图 §8。

## 已知边界（决定与缺口）

1. **人工 AC 不挂入口**：AC-22 是 `file`、AC-40/43/46/47 是 `manual`。本图只交机器半，
   人工记录由督导在 M6 收口前写 `dispatch/M6/manual.jsonl`；没有记录即未验证。
2. **负例用窄码**：`E_REVIEW_DEBT_OPEN`（p1/p2 未关闭）、`E_RULE_STALE`、`E_SKILL_DRIFT`、
   `E_PROGRESS_STALE` 四个业务码未登记。W-02/W-06/W-08 绑的是字面成立的窄码，业务面由
   C-06/C-02/C-11 的测试证明；码表补登记见 `propose.md` 的 `propose(repair)`。没有新造码。
3. **T02 消费 T07 的 `review run/tick`**：命令解析/type/能力表权威在 DRW-0016 T07；本图
   只提供 `review_channel` 的判定，把 `--root` 与仓库相对 `--artifact` 写成**消费前置**。
   前置不满足时施工停住、由 DRW-0016 侧 repair，本图不代改 `review.py`。
4. **AC-28/c3 的代码评审半边**：REQ-19 明写代码评审在 M8 复用；M6 没有 `--type code`
   （REQ-127 闭集），W-04 只证配置字段类型，复用漂移由 C-04 测试证明。
5. **收口夹具**：EP-02 的正例需要一个能过收口的小夹具根（`…/closed`），反例是
   `…/p2-malformed`；不能拿真实 M6 仓库当正例（M6 未收口）。
6. **cases 的“认领步骤”拆法**：c1–c3 这类“0/6 组被拒、探针失败不发起、全失败不放行”
   在 CLI 上只能以 2 退出，那是 negative；green 步骤必须 `expect_exit=0`、red 必须是
   测试（`E_STEP_RED_NOT_TEST`）。所以 case 由 **green 测试步骤**（C-02/C-04/C-06）点名
   并证明，CLI 步骤只点名它真能证明的正例 case（AC-27/c4、AC-28/c4）。不把 CLI 拒绝
   冒充成 green 步骤，也不在 CLI 步骤的 `expect` 里冒领 c1–c3。

## 没做的

- 没写任何实现（`src/`、`tests/` 未动），没跑施工；
- 没新增/修改任何错误码，没改 `drawing_codes.py` / `DRAWING-CODES.md`；
- 没改 `drawings/DRW-0016.md`、其它图纸、PRD、ARCH、reqdiscuss；
- 没有 Git 提交/分支/checkout。

## 偏离与恢复（诚实记录）

1. 注册前置产物落在 rev4 目录之外：`dispatch/DRW-0019/dry-run.md`（追加 rev4 段）与
   `reviews/DRW-0019.rev4.placeholder.json`。它们是校验器硬编码的注册前置，不是实现。
2. `docs/PROGRESS.md` 用 `py -m codist.plan --write` 重生成（只改 DRW-0019 一行），否则
   gate 08 过不了。
3. **误写已恢复**：早期为看收口输出跑过 `codist.closure check --milestone M6`，它执行
   PRD 证据命令，触发了一次 `prd.resigned`（当时 seq 240）并改写
   `tests/fixtures/audit/resign/PRD-0001.md`。发现后按 HEAD 恢复
   `ledger/current.jsonl`、`ledger/HEAD.json`（seq 239 / `716c32c9…`）与 fixture，
   `ledger verify --full` 退 0；随后注册事件落在 seq 240。`closure check` 不是只读命令，
   这条已记进收据。
