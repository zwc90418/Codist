# DRW-0001 rev24：候选稿、干跑与不签署的理由

> 结论：**rev24 不签署。** 独立干跑判"不可签"（10 条 p1 + 3 条 p2 + 1 条 p3），其中 **5 条必须在代码与收据上真做**（分类器唯一性/顺序、真实持锁、rotate 收据、两条拒绝路径隔离、新 C 的断言），**DEC 文字不能替代**。按 REQ-44"缺口未处置不得签署"，本轮停在这里。
> 时间：2026-10-25 05:30–06:20 +08。执行：督导（候选稿与干跑都由我做，我是作者，所以干跑另找了独立只读评审）。

## 1. 候选稿做了什么（已通过 `--stage list`）

| # | 改动 | 状态 |
|---|---|---|
| 1 | `revision` 23→24；`schema` `@1`→`@2` | 完成（`@2` 是注册门禁对新 revision 的硬要求） |
| 2 | `prd` 与 7 个任务的 `traces.prd` 全部重钉 **PRD rev11**（`975fdf07…`） | 完成（原文钉 rev8） |
| 3 | `scope.ac_refs` 与 T03 的 `traces.ac_refs` 加 **AC-29** | 完成 |
| 4 | 删掉两处 `forced`（T06/T03） | 完成；两个文件的属主在仓库级 `OWNERS.json` 里（`DRW-0001/T06`、`DRW-0001/T03`），不需要 per-task 例外 |
| 5 | C-18 改指 `tests.test_contract_author`（原来 C-17/C-18 都跑 `test_scope_reverse`） | 完成 |
| 6 | 新增 **C-19**（AC-05 `capability.denied`）与 **C-20**（AC-29 `milestones propose --prd`），并进 `done_when.evidence` | 完成 |
| 7 | 新增 **DEC-23…DEC-26**（forced 删除、重号两条路径、`b786728` 顺序、`created/modified/head_paths` 交接给 0002） | 完成 |
| 8 | 真 `confirmation.at` + 重算 `drawing_hash` / `capability_ref` | 完成（`cbae5518…`） |

候选稿：`dispatch/DRW-0001/rev24/candidate.md`。`codist.drawing check <候选> --stage list --root .` = **pass**。

## 2. 干跑（独立只读评审，原文见 `dispatch/DRW-0001/rev24/dry-run.md`）

判**不可签**。它的 p1 分两类：

**A. 文本级（下一稿直接改）**

| # | 位置 | 问题 | 改法 |
|---|---|---|---|
| 1 | 候选:1644（D-07） | 仍要求新增 `forced`，而 `@2` 闭集禁止它 | 删掉该指令；正文 48/155 行同步到 OWNERS 口径 |
| 2 | 候选:2504（DEC-26） | 声称把 `created/modified/head_paths` 判据移走，但 T05 的 D-07/X-05/authority 还在 | 真删/真改那些条款，并写清承接图与收据 |
| 3 | 候选:2227（X-07） | 仍验 rev8 / 55 条需求 | 改成 rev11 / 61 条，并同步四处 rev8 前置条件与正文"依据" |
| 4 | 候选:2394（C-18） | X-09 要求它证明"不碰别人文件"，与分类器收据错配 | 给"不碰别人文件"单独立收据 |
| 5 | 候选:964（C-14） | 断言在 `test_capability_table`，C-14 却跑 `test_ledger_codes` | C-14 改指真实覆盖映射闭集的测试 |
| 6 | 候选:2400 | 新 C 只有步骤与 evidence，没有对应 `expected[]` 断言 | 补 C-19 留痕/C-20 只打印不写盘的断言 |
| 7 | 候选:86 | 正文说收口"13 步"，实际 18 步 | 改数或删掉易过期计数 |

**B. 要有真代码/真收据（这是不能签的真正原因）**

| # | 位置 | 缺口 |
|---|---|---|
| 8 | 候选:2394 / `tests/test_contract_author.py:109` | 分类器仍取 `contracts[-1]`，没证明"同一 rev 至多一条且先于任务提交"（rev23 p1-1 的实质未修） |
| 9 | 候选:970（X-09） | "真实持锁"对应测试仍是 mock，缺一条真实持锁子进程收据 |
| 10 | 候选:976 | 声称跑过 `rotate`、命中第 7 行，但测试没跑 rotate |
| 11 | 候选:2488（DEC-24） | 两条 `E_REVISION_REWRITTEN` 路径没有隔离测试（只登记成 DEC） |

## 3. 我的处置（为什么停）

- A 类七条**我会在下一稿直接改**（纯文本，风险低）。
- B 类四条**必须写代码 + 写收据**：分类器唯一性/顺序、真实持锁、rotate 收据、两条拒绝路径隔离。它们已两次被判 p1（rev23 评审 + 本次干跑），**只在合同里写 DEC 不算处置**——干跑的原话是"DEC-26 声称移除判据，实际没移除"。
- 按 REQ-44 与"沉默不等于同意"，**我不签一稿明知有 4 条未处置缺口的图**；也不把"我代你签"理解成"跳过判据"。

## 4. 下一步（可执行）

1. **rev25 施工轮**：一个 worker，任务就是 B 类四条（分类器、锁、rotate、两路隔离），每条一个 C；A 类七条我在派工前改进候选稿。
2. rev25 注册后再签 rev24 的继任者（届时 `@2` + 六项 + 干跑门禁都已就位）。
3. M1 收口还差 **AC-57**（术语表，T08）——本轮已把 AC-05 的 `capability.denied` 真做出来了，那是原清单上的唯一硬阻塞。

## 5. 第二遍干跑（2026-10-25 06:35）：仍不可签，3 条 p1

第一遍的 7 条文本项与 4 条收据项都做了（新增 `tests/test_ledger_busy_real.py`（4 条真持锁）、`tests/test_revision_rewritten_paths.py`（3 条两路隔离）、`tests/test_gitignore_lock_rule.py` 真跑 rotate 的用例、`segment_errors` 规则 + 5 条合成用例；候选稿改 D-07/X-07/X-09/C-14/C-18 + 新增 X-11/X-12 + DEC-27）。第二遍判"不可签"，理由是**收据与判据的绑定还错着**：

| # | 第二遍的 p1 | 我认不认 |
|---|---|---|
| P1-A | D-07 说"已移交 0002 的 scope_drift"，但 T05 的 X-05/authority 仍在本图判，判据移交与保留冲突 | **认**：要么真删 T05 那几条，要么 DEC-26 不许说"已移交" |
| P1-B | T03 的 X-09 `run` 仍指 C-18（只跑分类器），真实持锁测试没有 C 入口；T01 的 X-09 还要求 `prd` 退 4，而新测试实测 `prd check` 退 0 | **认**：把真实持锁测试接成 C-21，并按实测口径统一 X-09 |
| P1-C | X-12 要求"两个文件 sha256 不变 + 错误路径退 3"，C-20 只跑一次成功 propose | **认**：C-20 改成跑 `tests.test_milestones_propose_prd`（快照与错误路径都在里面） |

另有 4 条 p2（traces 缺 REQ-03/AC-05/REQ-20、DEC-24 未接两路测试、DEC-25 用移动的 HEAD、两路测试写死解释器路径）与 3 条 p3。

**结论不变：rev24 不签。** 第二遍报告原文：`dispatch/DRW-0001/rev24/dry-run-2.md`。这三条都是"判据与收据错绑"，属于我这一稿的结构问题，不是代码缺失；rev25 一并改。

## 6. 第三至五遍干跑与最终签署（2026-10-26 → 10-27）

### 6.1 先纠正一个版本号错误

第二遍之后的计划写的是"rev25"，但 **registry 里 `DRW-0001` 的最大版本是 23**，注册门禁要求 `revision = latest + 1 = 24`；rev24 从未注册，所以它仍可改。**本轮签的就是 rev24，不存在也不需要一个 rev25 来"前一版"**。

### 6.2 三遍追加干跑（都是独立只读 codex）

| 遍 | 对象 hash | 结论 | 主要发现 |
|---|---|---|---|
| 第三遍 | `64b595a4…` | 不可签，4 p1 | 判据移交冲突、C-17 用当前图冒充冻结口径、busy 口径自相矛盾、签前准备未完成 |
| 第四遍 | `45806cca…` | **除签前准备外无阻断** | 只剩干跑归档与 confirmation；p2：wiring 授权残留、C-10 没隔离未知旗标、X-12 措辞、C-15 mock 碰真仓库锁 |
| 第五遍 | `feabbf4e…` | **除签前准备外无阻断** | 只剩归档与重签；p2：W-07 概括、T03 transaction 总称、新增文件规则摘要 |

最终稿的实质修订：

- **C-17 冻结口径**：`tests.test_scope_reverse` 从 git 提交 `e7c3fc4` 读 rev23 注册态（hash `78e5f8fe…`），不再读当前 `drawings/DRW-0001.md`；这五条修复提交是在 rev23 的声明下做的，用 rev24 回放会误判。
- **属主对账**：新增 `ledger_recover` 模块（`src/codist/_ledger_recover.py`，io，属主 T02），T01 独占 `ledger_store`；T07 删除对 `docs/DSH-BRIDGE.md` 的 `writes`（该文档归 0002/T06）。旧债"`_ledger_recover.py` 不在 modules 里"同时关闭。
- **判定顺序**：正文与 T05 D-01 都改成以 DRW-0002 的 `scope_drift`/`ownership` 为唯一权威，明确 `import_only` 先于模块放行；wiring 只记录依赖、不授予写权。
- **收据接线**：真实持锁（C-21）、两路径（C-22，用例并入 `tests/test_revision_rewritten.py`）、注册幂等（C-23）、61 条需求、精确 writes/forced 用例、DSH rev22 测试。
- **签前准备**：`dispatch/DRW-0001/dry-run.md` 归档第五遍原文 + 缺口 1–6 的处置；`confirmation.at = 2026-10-27T00:02:00+08:00`，晚于该文件 mtime（人工核验；门禁不比较时间）。

### 6.3 注册结果

| 项 | 值 |
|---|---|
| 账本事件 | **seq 62**，`drawing.validated`，`DRW-0001` rev24 |
| drawing_hash | `feabbf4e7f0fe3b264a080d0a48aced570f1bb48f0fec521e36e6a910eaca0c3` |
| registry | `DRW-0001` rev24，`at = 2026-10-26T16:02:00.397Z` |
| 重复校验 | `drawing check --require-checks` 再跑一次仍 pass 且**不新增事件**（幂等） |
| 测试 | **757 OK / 0 skip** |
| 门禁 | prd / sources / milestones / plan / 两图 drawing / `--require-checks` / ledger / doctor / portability = **全 0** |

### 6.4 附带的测试更新（不是新施工轮）

rev24 注册后，几条钉住 rev23 事实的测试会红；按"注册即改变事实"逐个更新，并在此留痕：

| 文件 | 原断言 | 处理 |
|---|---|---|
| `tests/test_decision_record.py` | DRW-0001 有 0 条裁决记录 | @1 的 0 记录事实改用 rev23 注册态快照；新增 rev24 的 6 条记录断言 |
| `tests/test_scope_reverse.py` | 读当前 `drawings/DRW-0001.md` | 改读 git `e7c3fc4` 的 rev23 快照 |
| `tests/test_ledger_busy.py` | plan mock 用例在真仓库上开锁 | 隔离 `Ledger.locked()`，真锁传播仍归 `test_ledger_busy_real` |
| `tests/test_ledger_busy_real.py` | 只断言合并输出含码 | 分开断言 stderr 首行 `E_LEDGER_BUSY` |
| `tests/test_milestones_propose_prd.py` | 只断言"条需求" | 增加 `61 条需求` 的包含断言 |
| `tests/test_revision_rewritten.py` | 单一路径 | 并入两条路径与两侧同哈希对照，删掉无模块前缀的 `test_revision_rewritten_paths.py` |

这些文件分属 T01/T03/T05/T06 与 DRW-0002/T03/T09 的属主面；本轮由督导代改，理由是"注册后事实已变，收据必须跟着变"，不替代任何任务收口。

### 6.5 仍未关闭

- 第五遍的 3 条 p2 已登记 **G-46 / G-47 / G-48**（owner=supervisor，到期 rev16）；G-45 记录与 DRW-0002 旧移交描述的差异。
- M1 收口仍卡 **AC-57（T08）** 与 **operator 的凭据轮换**，rev24 不再是阻塞项。
