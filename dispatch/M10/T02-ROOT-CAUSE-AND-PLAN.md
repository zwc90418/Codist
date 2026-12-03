# DRW-0056/T02 根因调查与根治方案（对应 `T02-SAGA.md`）

> 性质：只读独立调查与根治设计建议。对应输入档案 `dispatch/M10/T02-SAGA.md` 及第 31 轮独立评审 `dispatch/DRW-0056/T02/astra-r31.md`。
> 边界：本文档只落盘调查事实、契约裁定与根治蓝图，不修改任何源码、测试、图纸、PRD、ARCH 或账本。

---

## 0. 结论先行

1. **S4 判据本身已经收敛，既不应退回 S0（取消继承 / 一律重审），也不应继续在 `review_checks.py` 原地打补丁。**
   - 复核 `dispatch/DRW-0056/T02/astra-r31.md`：S4 保守判据的对象归属与跨跳字节比较规则本身 **0 新增反例**（等价转义 `\u0041`、代理对、数组重数、宽引文、跨对象逗号 `alpha"},`、任务 pin `2.0`、无 `schema` 旧投影、上游 REQ→AC/术语展开、预算无关继承在 R31 全部保持关闭）。
   - R31 剩余的 **4 条 P1 + 4 条 P2 + 1 条 P3** 全部出在四处工程结构问题：**宿主受信 `exec` 漏绑上游整件字节、旧机器事实函数绕过快照裸读盘、异常捕获吞没身份冲突与 I/O 故障、单文件行数硬顶倒逼极限压行与伪历史包双轨兼容**。
2. **S0（取消继承 / 一律重审）在现行契约下不合法且会触发自锁，不可采纳。**
   - 将未改项并入 `delta_current` 重审，直接违反需求讨论源 `reqdiscuss/codist/2026-12-01-m10b-doc-review.md#03`（「delta 评审不得把未改项说成本轮重审」，R7 正因此被判 `fail`）；将未改项并入 `delta_missing`，违反 `REQ-208`（「任一应审项未覆盖均不得放行」），会导致所有 delta 评审永久 `fail`。
   - 同时直接打红已冻结的 `AC-234/c3`（`prd/PRD-0001.md:7087-7089`）与 `DRW-0056` `T02/C-03`、`X-03`（`drawings/DRW-0056.md:278-284, 388`）中的等价换钉正例。修改 `REQ-208` / `AC-234` 触碰四禁区①/③，且 `PRD-0001` rev53 的正式注册本身依赖 `DRW-0056` 文档评审执行面落地（`dispatch/M10/status.md:2644`），改 PRD 会重新触发自锁。
3. **关键仓库事实核验：全仓 `reviews/` 下现存 470 份 JSON 文件中，含 `doc_receipt` 或 `doc-review-exec@1` 的真实生产记录为 `0` 份。**
   - 提交 `93d35d70` 只是换机前的**未受理停机快照**（提交说明明写：`WIP（未受理）：三条施工线停机快照……均无 report.md、未过 astra 自评审`），并非 `AGENTS.md` R12 保护的已发布 V1 生产契约；且 `T03` 尚未接线（生效点前的历史 `codist/review@2` 报告按 `DRW-0056.md:25` 不回填、不带 `doc_receipt`）。过去多轮为兼容 `93d35d70` 半成品格式维护的双轨分支属于伪历史包袱，白白挤占了约 120 行预算并引出夹具真伪争议。
4. **推荐根治路线（方案 A：补齐 `exec` 上游字节受信绑定 + 抽离 `doc_snapshot.py` / `doc_delta.py` 两个内聚小模块 + `DRW-0056` rev2 `repair` 结算）**：
   - 沿用 `DRW-0059/T04`、`DRW-0058/T04` 已验证一次收敛的模块拆分先例，并严格执行操作员棘轮纪律（`dispatch/M10/operator-authorizations.md:30-41`：「明显应该新起文件的必须拦下……新增的独立检查族/独立输出器一律新起文件」），把塞在 `review_checks.py:1240-1933` 的约 700 行高密度压行代码拆出 `doc_snapshot.py`（`≤400` 行）与 `doc_delta.py`（`≤400` 行），让 `doc_review.py` 回落至 `≤400` 行、`review_checks.py` 回落至 `≤1817` 行原锚，一轮彻底收口 R31 全部 9 项及本次深挖新发现的 2 处潜伏同源缺陷。

---

## 1. 实证核查与四层真正根因

### 1.1 仓库现状实测基线

| 核查项 | 实测结果 | 决策含义 |
|---|---|---|
| `reviews/**/*.json` 扫描 | 共 **470** 份 JSON，其中包含 `doc_receipt` 或 `doc-review-exec` 的文件为 **0** 份 | 仓内不存在任何已发布或已注册消费的 `doc-review-receipt@1` / `doc-review-exec@1` 历史包 |
| `git show 93d35d70 --stat` | 提交标题为 `WIP（未受理）：三条施工线停机快照` | R28/R31 讨论的“93d35d70 旧格式收据”只是 T02 施工中途未受理的停机快照，无生产兼容义务 |
| 当前目标源码行数 | `review_checks.py` **1933**（原锚 1817）、`doc_review.py` **495**（新文件硬顶 400）、`review_store.py` **1202**（原锚 1293） | 即使不拆文件，当前 `1933/495` 也已越过 `DRW-0056.md:36, 406` 的 `1817/400` 硬顶，收口前必经一次 `ARCH` + 图纸结算 |
| S4 语义收敛性 | R25 切换 S4 后，R26→R28→R31 无任何推翻 S4 对象归属语义本身的反例 | 无需再改继承算法代际，只需封闭「信任锚点 + 单读快照会话 + 错误分层」 |

### 1.2 为什么 23 轮不收敛：四层根因剖析

#### 根因一（契约信任层）：宿主受信 `doc-review-exec@1` 漏绑上游整件字节 SHA（对应 R31 P1-2）
- **源码定位**：`src/codist/doc_review.py:177-190`、`src/codist/doc_review.py:383-395`、`src/codist/review_checks.py:1322-1324, 1717-1729`。
- **失效机理**：
  1. `exec`（由宿主外部传入的 `trusted_exec_sha256` 锁定原字节）当前只记录了被评候选本体 `artifact`（含 `sha256`、`bytes_len`）、`facts_sha256`、`content_shards`、`delta_policy`、`prior_source`、`exits`（含 `prompt_sha256`、`answer_sha256`）与 `reviewers`。
  2. `build_doc_prompt` 构造的题面仅写入 `PINS`（存的是规范化逻辑内容哈希 `prd_hash`/`arch_hash`/`drawing_hash`，**不是**文件原始 UTF-8 字节 `sha256`）、`MATERIALS`（仅路径字符串数组，不含哈希）以及 `UPSTREAM[...]`（最多 10 行、每行截断前 160 字符的摘录）。
  3. 完整上游材料的字节哈希映射 `materials: {path: raw_sha256}` 仅保存在主报告 `report["input"]["materials"]` 中，而主报告本身**不受 `trusted_exec_sha256` 保护**。
  4. S4 在 `_hop_objects_status`（`:1717-1729`）核对跨版本上游对象（例如图纸任务关联的 PRD `REQ`/`AC`/术语）是否逐字节未变时，比较的是磁盘已注册上游快照的原始 UTF-8 区间。若在磁盘上将历史 PRD 中某条未进入 10 行摘录的关联 AC 改为等价 JSON 转义（如 `A` ↔ `\u0041`），其 `prd_hash(machine)` 完全不变、题面 `prompt_sha256` 与 `answer_sha256` 完全不变、宿主 `trusted_exec_sha256` 也完全不变；只要同步改掉未受保护的 `prior_report["input"]["materials"]`，重放与跨跳比对就会把本应重审的变化误判为“逐字节未变”并授予 `inherited`。

#### 根因二（快照管线层）：单快照重构只做了一半，旧机器事实与三轴函数仍在旁路裸读盘（对应 R31 P1-1）
- **源码定位**：`src/codist/review_checks.py:465-699, 1854-1929`、`src/codist/review_model.py:260-342`、`tests/test_doc_review_run.py:5530-5540`。
- **失效机理**：
  1. `document_receipt_inputs`（`:1882`）在构造 `_SnapStore`（`:1889`）**之前**先调用了 `review_model.candidate_axes(root_path, artifact_type, rel_path, block=block)`：
     - 当对已注册版本执行重评（如已注册 `PRD-0001` rev1 baseline）时，`candidate_axes` → `_resolve_target` → `_reject_rewritten`（`review_model.py:265`）调用 `review_store.registered_content_hash`，触发第 1 次 `Path.read_bytes()`；
     - `_plan_milestone_ids`（`review_model.py:335`）调用 `plan_inputs.read_milestone_json(root)`，触发第 1 次计划文件 `Path.read_text()`。
  2. 随后在机器事实计算阶段（`:1915-1928`），多条分支直接调用了 M6 时期的旧无状态辅助函数，完全绕过 `_SnapStore` 与 `review_store.verify_registered_bytes`：
     - PRD baseline（`:1916`）：`prd_omission_candidates(root_path)`（`:601-609`）调用 `_plan(root)`（第 2 次 `read_text` 读计划）、`_prd_machine(root, *pin)`（用 `_read_json` / `read_text` 第 2 次读 PRD，且**不校 `prd_hash`**！若第 2 次读取被换走 `REQ-01`，入口仍返回 `ok=True` 并算出错误 `omissions`）、`_prd_reqdiscuss_omissions`（直接 `read_text` 读 `reqdiscuss/*/coverage.json`）。
     - PRD delta（`:1919`）、ARCH（`:1924`）、Milestones delta（`:1860`）：全部调用 `_latest_drawings(root_path)`（`:505-554`），其内部在 `:549` 直接用 `_read_json`（`read_text`）读取 `drawings/{id}.rev{rev}.json`，**既不走 `_SnapStore`，也不核对账本 `drawing.validated` 事件记录的 `drawing_hash` 与 `json_hash`**，导致被篡改的图纸投影可直接污染 PRD 影响面、ARCH 遗漏候选与里程碑 `to_state`；`prd_delta_impact` 还在 `:658`、`:679` 用 `_plan` / `_arch_block` 再次 `read_text`。
  3. R30 的单读测试 `test_pin_snapshot_read_once` 只 `mock.patch` 了 `Path.read_bytes`（漏掉 `Path.read_text` / `Path.open`），且只跑了 `drawing` 一类制品，未能捕获 `prd` / `arch` / `milestones` 的二次读取与未验投影旁路。

#### 根因三（状态与错误层）：缺件、I/O 故障与身份篡改混为一谈，双入口缓存短路（对应 R31 P1-3、P1-4、P2-3，违背 `AGENTS.md` R5/R6）
- **源码定位**：`src/codist/review_checks.py:1433-1486, 1731-1733, 1767-1778, 1790, 1897-1906`。
- **失效机理**：
  1. **读 `.raw` 早于 `exec` 身份对账 + 宽泛异常吞没（R31 P1-3）**：`_verify_prior_node` 在 `:1767` 已经读出并验过 `rec_p`（receipt）和宿主受信 `exec_p`（exec），但**没有立即核对 `exec_p["artifact"] == rec_p["artifact"] == p_art`**（该检查被留到读完 `.raw` 之后才进的 `_verify_shard_executions:1265`）。紧接着 `:1774-1775` 执行：
     ```python
     try: sraw = reader(snap_p)
     except (OSError, KeyError): return None, []
     ```
     一旦 `.raw` 被删，函数直接返回 `(None, [])`，把已经可判定的「rev1 前报绑定了 rev2 的 `exec`」身份篡改掩盖成 `ok=True, missing_snapshot=True`，导致执行器照常向外部通道派发 `T02`；同时 `PermissionError` 等真实 I/O 故障也被当成普通缺文件静默降级。
  2. **同版前驱双入口被 `node_cache` 短路（R31 P1-4）**：调用方同时传入 `prior_report`（rev1）与 `prior_chain[1]` 时，`document_receipt_inputs` 在 `:1897-1898` 先把 `prior_report` 写入 `node_cache[1]`，随后 `:1902`（以及 `_load_mid_node:1732`、`_ensure_anc:1790`）因 `1 in node_cache` 直接跳过 `prior_chain[1]`，导致同一版本两份矛盾的 `trusted_exec_sha256` / `report` / `raw` 未被检出 `stale`。
  3. **`_SnapStore` 非法版本强转与顺序依赖（R31 P2-3）**：`load_snapshot`（`:1442`）用 `int(ref["rev"])` 将 `True`、`1.9`、`"1"` 全部静默折成 `1` 并共用缓存键；图纸 `role="doc"`（`:1477`）首次无 `raw_sha256` 调用时缓存 `tinfo=None, raw_trusted=False`，后续携合法受信 `raw_sha256` 再调时命中 `:1445` 缓存直接返回旧 `tinfo=None`，使结果依赖调用顺序。
  4. **本次代码深挖新发现的 2 处同源潜伏缺陷（R31 尚未点名，若不一起修 R32 必爆）**：
     - **潜伏缺陷 A**：`_SnapStore.read_once`（`:1433-1437`）捕获一切 `OSError` 存入 `self.files[rel] = (None, str(exc))` 并返回 `None`，全文件**没有任何地方读取 `self.files[rel][1]`**——工作树文件若触发 `PermissionError`，会被全链路当成“文件不存在”处理。
     - **潜伏缺陷 B**：`load_snapshot` 在 `eff_role == "doc"` 的最后两支（`:1481-1485`）：
       - `:1482`（`milestones`）：`except (review_store.StoreError, UnicodeError, ValueError): return _save(None, [])`——当 `docs/plan.milestones.json` 被篡改触发 `StoreError("E_REVIEW_RECORD_STALE")` 时，异常被吞成 `(None, [])`（缺件而非 `stale`）；
       - `:1485`（`prd`）：`rsnap, _ = load_snapshot(root_p, ("prd", aid, rev), {"role": "registered"}, store=st)`——直接用 `_` 丢弃了内层返回的 `stale` findings，把篡改过的已注册 PRD 快照静默降级成 `(None, [])`！

#### 根因四（架构与预算层）：把两个新子系统硬塞进 1817 行的 `review_checks.py`，极限压行 + 伪历史双轨引发连锁回归（对应 R31 P2-1、P2-2、P2-4、P3）
- **源码定位**：`src/codist/review_checks.py:1240-1933`、`src/codist/doc_review.py:411-454`、`src/codist/review_store.py:375-416, 758-798`。
- **失效机理**：
  1. `review_checks.py` 原基线已达 **1817 行**（超 400 行硬顶 4.5 倍）。在“既有文件不长或只微长”的约束下，本应独立的「单读受信快照仓」与「S4 结构区间归属及跨跳证明器」（正常展开约 650–750 行清晰代码）被用分号、海象运算符与多层三元表达式强行压缩进单行 300–450 字符的密集体，加上兼容 `93d35d70` 半成品格式的 `strict_ex`/`has_exec_pf`/`has_psrc`/`is_s4`/`use_sort`/`legacy_ms` 双轨分支，每次局部改动极易产生邻近疏漏：
     - `doc_review.py:414` `_plan_matches` 写了 `("pair_shard" not in plan or plan["pair_shard"] == exp_ps)`，放过了删掉 `pair_shard` 的残缺计划（R31 P2-1）；
     - `doc_review.py:425` 输入失败兜底错误码写了 `"E_RUBRIC_FACTS_UNREADABLE"`，不在 `review_schema.CODES` 闭集（`src/codist/review_schema.py:31-35`）内，触发未捕获 `ValueError`（R31 P3）；
     - `review_store.py:398, 760` 合并字节接口时将旧 `Path.read_text()`（含通用换行转换 `\r → \n`）换成了裸 `raw.decode("utf-8")`，导致仅用裸 `\r` 换行的历史 ARCH 在 `arch_schema.parse`（正则要求 `\n`）处报 `E_FIELD_MISSING`，且损坏 PRD JSON 的异常 `detail` 文案漂移（R31 P2-2）。
  2. 对照同里程碑的 `DRW-0059/T04`（拆出 `supervisor_bundle_state.py`，R3 即 `pass`）与 `DRW-0058/T04`（拆出 `gate_pairing_core.py` + `closure_red_receipt.py`，`P0/P1=0` 收口），`0056/T02` 迟迟不收敛的根本工程原因正是**违背了 R16 与操作员 2026-11-30T08:18 棘轮纪律（明显应新起文件的独立检查族未拆文件）**。

---

## 2. 对 `T02-SAGA.md` §9 六个开放问题的逐项答复

### 问题 1：在「历史收据没有绑定上游整件字节」的前提下，AC-234/c2–c3 的继承是否可证？是否只能取消继承（S0）？
- **答复**：**完全可证，绝不需要退回 S0；正确做法是把上游材料清单纳入宿主受信 `doc-review-exec@1`。**
- **依据**：
  1. 全仓 `reviews/` 中现有的 `doc-review-exec@1` 生产实例为 **0**，不存在无法迁移的真实历史包。
  2. 在 `doc_review._assemble_bundle` 生成 `exec` 时，直接写入规范化排序的 `"upstream_materials"`（每项含 `kind`、`id`、`rev`、`path`、`sha256`、`bytes_len`、`content_hash`），由 `trusted_exec_sha256` 原字节哈希保护。
  3. 重放与前驱核验时，强制要求 `exec.upstream_materials` 与已注册 pin 快照的 `raw_sha256` / `content_hash` 完全一致（不一致判 `E_REVIEW_RECORD_STALE`）。若保留不含该字段的旧测试夹具，只要某待审项的 S4 证明依赖无受信 `raw_sha256` 锚定的历史上游原文，该项按 fail-closed 落入 `delta_missing["prior_evidence_unverifiable"]`，绝不误继承。

### 问题 2：S0（一律重审）是否违反 `REQ-208`？代价是否可接受？
- **答复**：**违反契约与四禁区，不可采纳。**
- **依据**：
  1. `REQ-208` 的讨论源锚点 `reqdiscuss/codist/2026-12-01-m10b-doc-review.md#03` 明确规定：「**delta 评审不得把未改项说成本轮重审**：只有在该项与相关输入未变、且存在可复核的前版独立收据时才能继承覆盖并保留来源，否则列为缺口，不得冒充 baseline」（R7 已因把未改项算作 `current` 被判 `fail`）。
  2. 若从不继承且不冒充 `current`，未改项只能进 `delta_missing`，而 `REQ-208` 要求「任一应审项未覆盖均不得放行」，结果是任何含未改项的 delta 评审永远只能 `fail`。
  3. `AC-234/c3` 与冻结的 `DRW-0056` `T02/C-03` 明确要求正向能力：「新旧上游 pin 不同但消费切片经验证等价时不得仅因换版拒绝」。S0 直接否定该验收条款。
  4. 修改 `REQ-208` / `AC-234` 属于操作员四禁区①/③，且 PRD 新版本注册正等待 `DRW-0056` 执行面完备，走 S0 反而制造死锁与无谓的 32 倍答题开销。

### 问题 3：现有测试是否在过度规定不可实现的组合？哪些断言应改判？
- **答复**：**S4 判据及 `approval-s4.md` 改判表中的所有业务正反例均合理可证，一条都不改判；唯一应清理或静态化的是针对停机快照 `93d35d70` 的伪历史兼容测试。**
- **两种可选处置（供操作员/督导二选一）**：
  - **口径 ①（推荐，最干净）**：在修复合同与评审提示中明文确认「`doc-review-receipt@1` / `doc-review-exec@1` 系 T02 首创契约，生效前仓内生产实例为 0；生效点前的旧 `codist/review@2` 报告按 `REQ-209` / `T03` 生效点规则处理，不在 `@1` 内保留未受理停机快照 `93d35d70` 的缺字段降级分支」。据此移除 `@1` 内部旧策略分支，将对应测试改为“缺少必填受信字段一律拒 `E_REVIEW_RECORD_STALE`”，直接省出约 120 行预算并根除降级攻击面。
  - **口径 ②（保守保留多策略分流）**：若保留 `exec.delta_policy` 缺省回退旧窗口策略的能力，则用 `git show 93d35d70` 的代码一次性离线生成两份完整旧包（`current` 与 `inherited`），作为只读 JSON 夹具固定在 `tests/fixtures/` 中重放验证（不再在测试运行时手改 S4 产物并重算 SHA），即可直接关闭 R31 P2-4。

### 问题 4：校验逻辑分散在五处，是否应立单一信任边界？最小结构与行数是多少？
- **答复**：**是，必须立唯一操作级会话 `SnapshotSession`（一次读、一次验、一份索引、全派生）。**
- **最小结构**：见下文 §4.1，拆分为 `doc_snapshot.py`（约 280–340 行，唯一 I/O 与注册快照核验会话）+ `doc_delta.py`（约 300–360 行，纯内存 S4 区间归属、前驱双源对账与跨跳证明），`doc_review.py` 缩至约 360–390 行，`review_checks.py` 缩至约 1420–1550 行，全部位于 400 行硬顶与原棘轮基线以内。

### 问题 5：若继续 S4，下一轮能否一次收口？是否应拆「判据」与「入口管线」两个任务？
- **答复**：**不拆图纸任务（保留单一 `T02`），但拆源码模块；可以一次实现收口。**
- **依据**：`T02` 已激活派发，`expected` 与 `done_when.evidence` 已被 `REQ-34` 冻结，`T03` 的 `depends_on` 与 `task_accepted(T02)` 直接挂在 `T02` 上；正式拆成 `T02a/T02b` 只会增加串行交接与冻结协调成本（与 `investigation-0056-snapshot-pipeline-result.md` §5 结论一致）。而将源码拆出新模块后，代码不再极限压行，剩余问题全是确定性的边界闭合，一轮即可做完并整体验收。

### 问题 6：`review_store.py` 改为「接收已读字节」接口是否安全等价？
- **答复**：**去重方向完全正确（净减 91 行且消除了两套重复校验），只需补齐 R31 P2-2 指出的两处细节即可 100% 向后兼容**：
  1. **裸 `\r` 换行兼容**：`sha256` 严格对原始 `raw: bytes` 计算；仅在 ARCH 机器块解析分支传给 `arch_schema.parse(...)` 前，对解码字符串做 `text.replace("\r\n", "\n").replace("\r", "\n")`（与旧 `Path.read_text(encoding="utf-8")` 的 universal newlines 完全等价，且不污染字节哈希）。
  2. **错误消息与剩余读点收口**：恢复仅注册表登记的损坏 PRD JSON 在 `StoreError.detail` 上的原格式，并将 `review_store.py:738`（`registered_upstream_pins` 里程碑分支）与 `:988`（`plan_binding`）剩余两处 `read_text` 统一改走单读字节辅助。

---

## 3. 三种方案横向权衡

| 评估维度 | **方案 A（推荐）：S4 + `exec` 绑上游字节 + 拆 `doc_snapshot`/`doc_delta` + rev2 结算** | 方案 B：维持现有五文件写集，在 1933 行的 `review_checks.py` 原地补丁 | 方案 C（S0）：取消 delta 继承 |
|---|---|---|---|
| **能否根治 R31 全部问题** | **能**；物理切断裸读盘旁路，展开压行代码，消除改一处漏一处 | 理论上能写，但距 1937 行上限仅余 **4 行**，必继续压缩单行代码，极易滋生 R32 新 P1 | **不能**；直接违反 `REQ-208` / `AC-234/c3` |
| **图纸硬顶与 ARCH 合规性** | **完全达标**：新模块均 `≤400`，`doc_review.py ≤ 400`，`review_checks.py ≤ 1817`，`review_store.py ≤ 1293` | **不达标**：`doc_review` 495>400、`review_checks` 1933>1817，验收时仍过不了 `done_when.fail` 原硬顶 | 破坏冻结的 `C-03` / `X-03` 验收条款 |
| **治理与排期成本** | 督导在既有无人值守授权内做一次 `ARCH` 预登记 + `DRW-0056` `repair` 升版；1 轮施工 + 复审收口 | 看似省掉前置升版，实则收口前仍须补 `amend`/棘轮结算，且预期还要多跑 2–4 轮外审 | 触碰四禁区①/③，引发 PRD 注册自锁 |

---

## 4. 根治方案 A 详细设计蓝图

### 4.1 模块职责边界与依赖方向（严格遵循 `domain ← io ← service ← cli`，零环）

| 模块 | 层级 | 行数目标 / 上限 | 唯一权威职责 |
|---|---|---|---|
| `src/codist/review_store.py` | `service` | ~1208 / `≤1293`（净减 ~85） | 已注册制品身份、账本/注册表对账、`read_registered_bytes` / `verify_registered_bytes` 唯一注册字节核验（补裸 `\r` ARCH 解析兼容与 PRD 错误契约） |
| `src/codist/doc_snapshot.py`（新建） | `service` | ~310 / `≤400` | 操作级唯一材料入口 `SnapshotSession`：统一管理单次字节读取、三态错误分类（`missing` / `io_error` / `stale`）、严格整数 `rev` 校验、同字节升级补建 `tinfo`，以及派生全部已验证机器事实（`_latest_drawings` 强校账本 `json_hash`、计划、PRD 遗漏/影响面、ARCH 候选、里程碑 `to_state`、上游摘录） |
| `src/codist/doc_delta.py`（新建） | `service` | ~330 / `≤400` | 纯内存 S4 归属与跨跳证明：`_slice_spans`、`_text_info`、`_norm_evidence`、`_hop_objects_status`、同版本多入口绑定归并对账（`prior_report` vs `prior_chain`）、先验三方身份再读 `.raw` 的前驱节点验证与三态分流（`inherited` / `delta_current` / `delta_missing`） |
| `src/codist/doc_review.py` | `service` | ~375 / `≤400` | 只读分片规划与题面生成、传输调用、本地判答、完整冻结计划强校验（含必填 `pair_shard`）、`doc-review-exec@1`（含 `upstream_materials`）与分片收据组装、早失败合法闭集错误码 |
| `src/codist/review_checks.py` | `service` | ~1480 / `≤1817` | 既有注册/派工/收口门（`gates` / `bind_inputs`），以及 `document_receipt_inputs` / `verify_document_receipt` 对 `doc_snapshot` + `doc_delta` 的薄编排入口 |
| `src/codist/review_model.py` | `domain`/`service` | ≤616（净增 ≤0） | `candidate_axes` 支持接收调用方已通过 `SnapshotSession` 预验的候选内容哈希与计划里程碑列表（可选参数，旧调用方完全兼容），彻底消除 `axes` 阶段的隐式二次读盘 |

### 4.2 五条核心不变量（逐条焊死 R31 与潜伏反例）

1. **单会话单次读盘不变量（关闭 R31 P1-1 + 潜伏缺陷 A/B）**：
   - `document_receipt_inputs` 与 `verify_document_receipt` 入口第一行即构造 `session = SnapshotSession(root_path)`，把候选 `(rel_path, raw)` 预注册进 `session`。
   - `session.read_bytes_once(rel_path)` 严格区分三种结果：
     - `Ok(bytes)`：缓存原始字节，后续任意组件再取同一路径直接返回同一 `bytes` 对象；
     - `Missing`：**仅限**路径不存在或 `FileNotFoundError`；
     - `IoFault(exc)`：`PermissionError`、`IsADirectoryError` 等非缺件 `OSError`，立即转化为阻断 finding，绝不伪装成 `None` / 缺件。
   - 严禁在 `document_receipt_inputs` / `verify_document_receipt` 管线内调用旧 `_plan(root)`、`_prd_machine(root, ...)`、`_arch_block(root, ...)`、裸 `_latest_drawings(root)` 或 `Path.read_text`。
   - `session.verified_latest_drawings()` 从账本 `drawing.validated` 折叠最新 `revision`、`drawing_hash` 与 `json_hash`，通过 `session` 单读 `drawings/{id}.rev{rev}.json` 并调用 `review_store.verify_registered_bytes` 强制核对 `json_hash` 与 `drawing_hash`；不符立即记阻断 finding。
   - `load_snapshot` 对 `prd` / `milestones` 的 `role="doc"` 分支严禁丢弃内层 `StoreError` 或 `stale` findings：只要文件存在但哈希/身份与账本冲突，一律返回 `E_REVIEW_RECORD_STALE`。

2. **宿主受信 `exec` 完整材料锚定不变量（关闭 R31 P1-2）**：
   - `doc-review-exec@1` 新增必填字段 `"upstream_materials"`：按 `(kind, id, rev, path)` 排序的数组，每项精确记录 `{kind, id, rev, path, sha256, bytes_len, content_hash}`（直接从当次 `SnapshotSession` 已验上游快照导出）。
   - `verify_document_receipt` 与前驱节点验证在核过 `sha256(exec_raw) == trusted_exec_sha256` 后，强制比对：
     - `exec.upstream_materials` 与权威 `pins` 集合一一对应；
     - 主报告 `report.input.materials` 精确等于 `{artifact.path: artifact.sha256, **{m["path"]: m["sha256"] for m in exec.upstream_materials}}`；
     - 将每项的受信 `raw_sha256` 与 `bytes_len` 注入 `SnapshotSession` 绑定校验——磁盘历史上游文件若被等价转义替换，`raw_sha256` 立即与受信 `exec.upstream_materials` 冲突并报 `E_REVIEW_RECORD_STALE`。
   - 若采用口径 ② 兼容不含 `upstream_materials` 的 `93d35d70` 静态夹具，则标记该节点的上游快照 `raw_trusted=False`（`tinfo=None`）：任何依赖该历史上游原文区间的项自动落入 `delta_missing["prior_evidence_unverifiable"]`，不可能误继承。

3. **先验元数据一致性、再读 `.raw` 字节不变量（关闭 R31 P1-3）**：
   - `_verify_prior_node` 的固定顺序为：
     1. 校验宿主传入的 `trusted_exec_sha256` 与 `author_channel` 形状；
     2. 读取并校验 `receipt` 与 `exec`（含 `sha256(exec_raw) == trusted_exec_sha256`）；
     3. **在触碰 `.raw` 之前**，立即交叉核对三方身份与摘要：`exec["artifact"] == receipt["artifact"] == _art_ref(p_art)`，且 `receipt["snapshot"]["sha256"] == p_art["sha256"]`、`receipt["snapshot"]["bytes_len"] == p_art["bytes_len"]`；若调用方显式传入了 `raw`，同时先核 `sha256(raw) == p_art["sha256"]` 与 `len(raw) == p_art["bytes_len"]`。以上任一不符立即返回 `E_REVIEW_RECORD_STALE`（零派发），绝不因后续 `.raw` 缺失而被抹掉；
     4. 最后通过 `reader(snap_p)` 读取 `.raw`：仅捕获 `(FileNotFoundError, KeyError)` 记为 `missing_snapshot=True`（且前提是前三步 `findings` 为空）；捕获其他 `OSError`（如 `PermissionError`）直接报阻断 finding 零派发。

4. **同身份多源声明前置归并不变量（关闭 R31 P1-4、P2-3）**：
   - 在验证任何前驱节点前，先对 `prior_report`（若有）与 `prior_chain`（若有）按严格整数版本键 `_is_int(rev) and 1 <= rev < cur_rev` 建表（非整数键如 `True`、`1.9`、`"1"` 直接判 `E_REVIEW_RECORD_STALE`）。
   - 若 `prior_report` 的 `p_rev` 同时出现在 `prior_chain` 中，先逐项比对两处声明的报告 canonical SHA、`trusted_exec_sha256`、`author_channel`、显式 `raw`（若双方均提供）及 `facts`（若双方均提供）；任一矛盾直接返回 `E_REVIEW_RECORD_STALE` 零派发，一致才共用唯一验证结果。
   - `SnapshotSession.load_snapshot` 构造缓存键前强制校验 `_is_int(rev) and rev >= 1`；当缓存中已有经注册哈希核验但 `raw_trusted=False`（`tinfo=None`）的图纸归档快照，而后一次调用提供了匹配的受信 `raw_sha256` 时，直接基于已缓存字节计算 `tinfo` 并升级为 `raw_trusted=True`，既零重读又消除调用顺序依赖。

5. **冻结分片计划与入口失败闭集不变量（关闭 R31 P2-1、P3）**：
   - `_plan_matches` 严格要求：当 `shard_plan is not None` 时，必须同时具备 `body_shards`（`list`）与 `pair_shard`（`Mapping`），且分别精确等于本轮重算的 `exp_sh` 与 `exp_ps`；缺任一字段即报 `/input/shard_plan` 的 `E_REVIEW_RECORD_STALE` 并跳过传输（仅当 `shard_plan is None` 未提供时才按本轮预算生成）。
   - `run_document_review` 入口收到 `ok=False` 且 `findings` 为空、或传入未知 `code` 时，检查 `code in review_schema.CODES`，不在闭集内则统一回退为 `"E_FIELD_MISSING"`（保留原错误说明），杜绝 `review_schema.finding` 抛 `ValueError`。

---

## 5. 待办、R31 未关项与阶段边界对照表

> 依据 `AGENTS.md`「阶段与设计」规则，对照 `docs/M2-INPUT-GAPS.md`、`docs/M2-EXECUTABILITY-DESIGN.md`、`docs/M2-DESIGN-REVIEW.md`、`docs/HANDOFF_TWO_MACHINES.md`、`drawings/DRW-0056.md` 及 `dispatch/DRW-0056/T02/astra-r31.md` 逐项列明处置：

| 待办 / 缺陷来源 | 本方案处置 | 覆盖机制、不做理由或顺延归属 |
|---|---|---|
| **R31 P1-1** 机器事实绕过快照（PRD 二次读盘漏算 `REQ-01`、`_latest_drawings` 接受坏 `json_hash` 投影） | **本轮覆盖** | `SnapshotSession` 贯穿 `candidate_axes` 与全部四类机器事实；`_latest_drawings` 经 `verify_registered_bytes` 强校账本 `json_hash`；测试同时拦截 `Path.read_bytes`、`Path.read_text`、`Path.open` 覆盖四类制品。 |
| **R31 P1-2** 历史上游整件原文未绑定宿主受信 `exec` | **本轮覆盖** | `doc-review-exec@1` 新增 `upstream_materials` 绑定整件 `sha256/bytes_len/content_hash`；重放与跨跳强校该绑定，无绑定旧夹具遇上游原文依赖落 `prior_evidence_unverifiable`。 |
| **R31 P1-3** 缺 `.raw` 掩盖 `exec` 错版身份冲突 & `PermissionError` 被降级为缺件 | **本轮覆盖** | 先核对 `exec`/`receipt`/`prior_report` 三方身份与摘要一致，再读 `.raw`；仅 `(FileNotFoundError, KeyError)` 视为缺快照，其余 `OSError` 直接报阻断 finding 零派发。 |
| **R31 P1-4** `prior_report` 与 `prior_chain[rev]` 冲突绑定被 `node_cache` 跳过 | **本轮覆盖** | 前置归并同版本全部来源声明，任一摘要/通道/原文冲突直接判 `E_REVIEW_RECORD_STALE` 零派发。 |
| **R31 P2-1** 不完整冻结计划（删 `pair_shard`）仍派题 | **本轮覆盖** | `_plan_matches` 强制要求 `pair_shard` 存在且与重算映射完全一致；仅 `shard_plan is None` 时重建。 |
| **R31 P2-2** `review_store` 裸 `\r` ARCH 解析回归与损坏 PRD 错误 `detail` 漂移 | **本轮覆盖** | 保留原字节算 `sha256`，仅在 ARCH 机器块解析视图归一 `\r\n`/`\r` → `\n`；恢复 PRD JSON 损坏错误详情文案，收口剩余两处 `PLAN_LABEL.read_text`。 |
| **R31 P2-3** `_SnapStore` 依赖调用顺序及接受 `rev=True/1.9/"1"` | **本轮覆盖** | 入口严格校验 `_is_int(rev) and rev >= 1`；缓存命中未建索引快照但新调用携带匹配 `raw_sha256` 时，基于同字节原地补建 `tinfo`。 |
| **R31 P2-4** 旧策略兼容收据由当前实现现场改写 | **本轮覆盖** | 按督导拍板执行：① 确认 `@1` 无已发布历史包直接移除 `93d35d70` 降级分支（推荐），或 ② 用 `93d35d70` 一次性生成两份静态 JSON 夹具冻入 `tests/fixtures/`。 |
| **R31 P3** `{"ok": false}` 无 finding 时默认码 `E_RUBRIC_FACTS_UNREADABLE` 抛 `ValueError` | **本轮覆盖** | 回退码校验 `review_schema.CODES` 闭集，默认改用 `E_FIELD_MISSING` 并补公开入口单测。 |
| **新挖隐患 A/B** `_SnapStore.read_once` 吞 `OSError`；`role="doc"` 吞 `milestones`/`prd` 的 `StoreError` 与 `stale` | **本轮覆盖** | 统一纳入 `SnapshotSession` 三态返回，`stale` 与 `io_error` 永不降级为 `(None, [])`。 |
| `DRW-0056.md` 行数硬顶（新文件 `≤400`、`review_checks ≤ 1817`）与 `review_store.py` 写集登记 | **本轮覆盖** | 拆出 `doc_snapshot.py` + `doc_delta.py`（均 `≤400`），使 `doc_review ≤ 400`、`review_checks ≤ 1817`，经 `ARCH` 预登记与 `DRW-0056` rev2 `repair` 正式入账。 |
| `M2-INPUT-GAPS` R-1～R-4 的 CLI 正式入口接线、失败独立落盘、探针退役与生效点切换（`REQ-207/209`、`AC-233/235`） | **顺延至 `DRW-0056/T03`** | 属本图下一任务 `T03` 既定职责（`drawings/DRW-0056.md:17-25`），`T02` 保持不改 `src/codist/review.py`。 |
| 跨派发前报选取（`REQ-202` / `AC-228`）与门禁一致性（`AC-221`） | **明确不做（归 `DRW-0058`）** | 已由在施图 `DRW-0058`（`cross_dispatch_prior.py` 等）独立承接，施工时严格隔离两图写集。 |
| 评估器集成（`docs/M2-INPUT-GAPS.md:109` R-5、`M2-EXECUTABILITY-DESIGN.md` §8 第 6 项） | **明确不做（留原待办）** | 与 `DRW-0056.md:32` 及 `reqdiscuss/codist/2026-12-01-m10b-doc-review.md#05` 一致，不影响文档评审执行与注册门，不纳入 M10B。 |
| 代码评审三栏语义、既有 rubric 判据与生效点前 46 条历史占位 / 历史报告 | **明确不做** | 受 `REQ-209` 与 `DRW-0056` `must_not` 约束：历史记录只读保留不回填，不改 code 三栏及顶层 `exits[]` 语义。 |

---

## 6. 可执行的下一步清单（督导标准动作序列）

1. **操作员拍板两项确认**（一句话即可）：
   - 确认采用 **方案 A**（保留 S4，补 `exec.upstream_materials` 绑定 + 拆出 `doc_snapshot.py` / `doc_delta.py` + `DRW-0056` rev2 `repair`）；
   - 确认伪历史包口径：选 **① 移除未受理 `93d35d70` 停机快照双轨分支（推荐）**，或选 **② 保留分支但固化 `93d35d70` 静态 JSON 夹具**。
2. **前置工作树隔离检查**：
   - 当前工作树混有 `DRW-0058/T03` 未提交改动（`cross_dispatch_prior.py`、`dispatch.py`、`submit.py`、`tests/test_m10_cross_dispatch.py`），办理 `ARCH` 升版与 `DRW-0056` rev2 时只触碰各自声明文件，不覆盖在途任务改动。
3. **登记 `ARCH` 新模块（督导凭既有无人值守授权代签）**：
   - 在 `ARCH-0001` 新版中将 `doc_snapshot`、`doc_delta`（component `review`，layer `service`）登记为 `planned`（同步追加至 `target_state` 的 `M10` 模块列表），重钉 `plan.milestones.json` 的 `arch` pin（若需要），确保施工期 `{python} -m codist.arch check arch/ARCH-0001.md --root .` 退出码为 `0` 且无需再突破 `review_checks.py`（1817）与 `doc_review.py`（400）的硬顶。
4. **`DRW-0056` 执行 `--reason repair` 升 rev2，并严格走完 `AGENTS.md` 升版三步清单**：
   - 在 `T02` 的交付物与 `declarations.writes` / `created` / `modified` 中补登 `src/codist/doc_snapshot.py`、`src/codist/doc_delta.py`、`src/codist/review_store.py`（保持冻结的 `expected` 与 `done_when.evidence` `C-01..C-04` 原字不动）；
   - **三步清单（缺一不可）**：
     1. 将通过 `drawing amend` 注册的 rev2 候选稿搬入正本 `drawings/DRW-0056.md`（消除 `drawing_drift`）；
     2. 以**当前真实墙钟 `--at`** 依次补写 `task.activated`（`DRW-0056` / `T02` / `rev=2`）与 `drawing.activated`（`DRW-0056` / `rev=2`）；
     3. 核对事件时间戳绝不晚于当前墙钟，且确认 `run/supervisor/wake_packet.json` 无遗留旧包。
5. **单轮派工施工与独立复审（R32 收口判据）**：
   - Worker 按 §4.1–§4.2 完成切分与修复，新增/更新端到端测试：
     - `test_pin_snapshot_read_once` 升级为同时拦截 `Path.read_bytes`、`Path.read_text`、`Path.open`，覆盖 `prd`（baseline+delta）、`arch`、`drawing`、`milestones` 四类单读及坏 `json_hash` 图纸投影拦截；
     - `test_exec_binds_upstream_material_raw_sha256`（验证同 `prd_hash` 换转义字节且改 `report.input.materials` 但不改 `trusted_exec_sha256` 时必拒 `E_REVIEW_RECORD_STALE` 且零派发）；
     - `test_missing_raw_does_not_mask_exec_conflict_or_io_error`（错版 `exec` + 缺 `.raw` 必返 `stale` 零派发；`PermissionError` 必返阻断 finding 零派发）；
     - `test_conflicting_same_rev_prior_bindings_rejected`（`prior_report` 与 `prior_chain[rev]` 绑定冲突必返 `stale` 零派发）；
     - `test_incomplete_shard_plan_and_fallback_error_code`（删 `pair_shard` 必报 `/input/shard_plan` 零派发；裸 CR ARCH 与损坏 PRD JSON 兼容通过；空 finding `ok=False` 输入不抛 `ValueError`）。
   - 复跑验收硬门禁：
     - `C-01..C-04` 及全量 `tests.test_doc_review_run` 全绿；
     - 6 组关联回归（159+ 项）全绿；
     - `{python} -m codist.arch check arch/ARCH-0001.md --root .` 退出码 `0`；
     - 文件行数复量：`doc_snapshot.py ≤ 400`、`doc_delta.py ≤ 400`、`doc_review.py ≤ 400`、`review_checks.py ≤ 1817`、`review_store.py ≤ 1293`、`review_model.py ≤ 616`、`milestones.py ≤ 948`；
     - 独立只读 `gpt-6.2-astra`（`high`）评审 `P0=0, P1=0` 后正式受理 `T02`，转入 `T03`。
