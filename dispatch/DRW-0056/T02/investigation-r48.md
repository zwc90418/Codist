# 独立调查报告：DRW-0056/T02 签发判据收敛性与预算内落地计划（R48）

> **核心结论**：
> 1. **Q1 分类**：R47 的 10 条 P1 中，**A 类（签发器绑定职责）5 条**（#2/#3/#4/#7/#9）、**B 类（报告/收据/exec 形状与跨文档一致性）3 条**（#5/#6/#8）、**C 类（设计固有冲突）1 条**（#1）、**D 类（纯测试与排版门禁）1 条**（#10）。内存实测确认 **#6a/#6c/#7a/#7b/#7c/#8b/#8c 共 7 个子反例当前甚至能让 `verify_document_receipt` 返回 `ok=True`**，并非仅影响签发时序。
> 2. **Q2 收敛判据**：签发前必核事实可收口为 **10 条有限闭集（`F1`–`F10`）**；闭集外字段全部在 `read_prior_bytes` 后由重放或注册门拦截，保证绝不变成 `ok=True` 且缺 `.raw` 时 `inherited == {}`。
> 3. **Q3 预算落地**：无需重写模块、无需抬硬顶；通过把 3 个错位纯函数按职责归位至 `doc_delta` / `doc_materials` / `doc_snapshot`，可在现有硬顶内一次修完 **#2–#10 全部 9 条**（修后 `doc_receipt_binding` **390/400**、`review_checks` **1800/1817**、`doc_delta` **397/400**、`doc_materials` **399/400**、`doc_snapshot` **392/400**、`doc_facts` **396/400**、`doc_review` **400/400**）。
> 4. **Q4 继承口径**：**契约明确不要求**（#1 属评审任务书口语化提问引发的过度要求，应按 `argue` 结案，不改生产代码）。
> 5. **Q5 收敛判断**：按现行 [`review-task-r47.md`](file:///F:/codist/dispatch/DRW-0056/T02/review-task-r47.md#L31-L32) Q4“任何签发前可知矛盾必须在签发前判”的**无界写法**永远无法在 400 行内收敛；切换为 **Q2 有界闭集判据**并落完 Q3 补丁后，**一轮即可收敛**。

---

## CLASSIFICATION（Q1 表格）

分类定义：**A** = 签发器外部权威/身份/规范地址/不可变凭据绑定；**B** = `report`/`receipt`/`exec` 内部形状与跨文档派生一致性（应由 schema/生产端保证、签发器消费）；**C** = 设计固有冲突；**D** = 纯测试质量与排版门禁。

| # | R47 P1 条目 | 分类 | 现状内存实测后果 | 判定依据（PRD / 图纸原文 + 代码定位） |
|---:|---|:---:|---|---|
| 1 | 跨版 ARCH 对称差 `scope` 使未变项 `REQ-01` 不进继承循环 | **C** | 运行与注册全绿；收据仅记录 `scope` 内项 `REQ-02` | [DRW-0056.md](file:///F:/codist/drawings/DRW-0056.md#L11) 规定「候选身份、scope/pins 与注册端共用：PRD 全量 REQ/AC，ARCH 变化范围和上游 pin…」，[:367](file:///F:/codist/drawings/DRW-0056.md#L367) 规定「不新造 scope 计算权威」，[:484](file:///F:/codist/drawings/DRW-0056.md#L484) 禁「另造生产者专用身份/scope」；[PRD-0001.md](file:///F:/codist/prd/PRD-0001.md#L2546)（REQ-208）规定「按本次注册对象的独立 scope 生成待审行」。注册门 [arch_register.py](file:///F:/codist/src/codist/arch_register.py#L334-L350) 与 [doc_facts.py](file:///F:/codist/src/codist/doc_facts.py#L345-L350) 同取对称差，`REQ-01` 不在 `scope` 内；若硬塞入收据会直接触发 [doc_delta.py](file:///F:/codist/src/codist/doc_delta.py#L78) `split_bad` 与 [review_checks.py](file:///F:/codist/src/codist/review_checks.py#L1578) 额外项拒绝。 |
| 2 | 无版本跨图选版只查投影 `revs`，不查已验事件，声明 `rev1` 被改成 `rev2` | **A** | 合法历史跨图 pin 被静默替换，随后在 `:303` 误报 `/input/pins` | [DRW-0056.md](file:///F:/codist/drawings/DRW-0056.md#L36) rev5「权威 pins…只在该模块判定」；`AGENTS.md` §3.1「状态只从事件流水派生」；[doc_snapshot.py](file:///F:/codist/src/codist/doc_snapshot.py#L150) 账本事件优先。[doc_receipt_binding.py](file:///F:/codist/src/codist/doc_receipt_binding.py#L137-L145) 显式分支补查了 `ledger_hash_from_events`，无版本分支仅查 [doc_snapshot.py](file:///F:/codist/src/codist/doc_snapshot.py#L134) 的投影列表。 |
| 3 | `read_prior_bytes` 对 `bytearray` 复制两次，哈希与返回值可不同 | **A** | 哈希后等长改写共享缓冲区时返回 `("ok", 未验字节)` 进入重放 | [DRW-0056.md](file:///F:/codist/drawings/DRW-0056.md#L439) 要求不可变凭据链；[review_checks.py](file:///F:/codist/src/codist/review_checks.py#L897-L899) 在 `sha256_hex(bytes(raw))`、`len(raw)` 与 `return "ok", bytes(raw)` 三次读取可变缓冲区，未像 [doc_review.py](file:///F:/codist/src/codist/doc_review.py#L375) 单次冻结。 |
| 4 | 历史 delta `prior_source.artifact_rev` 自引用先签发，版本检查排在读 `.raw` 后 | **A** | 缺 `.raw` 时降级为 `missing_snapshot`（`prior_check.ok=True`）；本轮无未变项时整轮可 `ok=True` | [PRD-0001.md](file:///F:/codist/prd/PRD-0001.md#L1649)（REQ-128）与 [:7088](file:///F:/codist/prd/PRD-0001.md#L7088)（AC-234/c3）要求前报属已注册前版（`1 <= artifact_rev < rev`）；[DRW-0056.md](file:///F:/codist/drawings/DRW-0056.md#L15) rev5 要求签发判定收归一处。当前 [doc_receipt_binding.py](file:///F:/codist/src/codist/doc_receipt_binding.py#L365) 只比 `ex == rec`，版本与成员检查滞留在读 `.raw` 后的 [review_checks.py](file:///F:/codist/src/codist/review_checks.py#L1650)。 |
| 5 | 单片 `[0, bytes_len)` 时 `content_shards[0].sha256 != artifact.sha256` 可签发；`start_line=7, end_line=1` 可签发 | **B** | 历史缺 `.raw` 时进 `missing_snapshot`；非执行重建对 `7..1` 返回 `ok=True` | 不依赖任何外部宿主/账本事实，纯属 `receipt`/`exec` 内 `content_shards` 行号区间形状（`1 <= start_line <= end_line`）及与同包 `artifact.sha256` 的派生一致性（[doc_review.py](file:///F:/codist/src/codist/doc_review.py#L240-L254)、[doc_receipt_binding.py](file:///F:/codist/src/codist/doc_receipt_binding.py#L100-L115)、[doc_delta.py](file:///F:/codist/src/codist/doc_delta.py#L367)）。 |
| 6 | 证据分片 `index=9`、`bytes_len=0`、主报告 `covered_count=99` 均可签发 | **B** | **实测 `index=9` 与 `covered_count=99` 在完整执行重放后仍返回 `verify_document_receipt.ok == True`**；`bytes_len=0` 缺 `.raw` 进 `missing_snapshot` | 纯属 `receipt.evidence_shards`、`receipt.summary` 与 `report.input.doc_receipt` 的容器形状及跨文档汇总计数一致性（[doc_review.py](file:///F:/codist/src/codist/doc_review.py#L128)、[:260](file:///F:/codist/src/codist/doc_review.py#L260)、[doc_receipt_binding.py](file:///F:/codist/src/codist/doc_receipt_binding.py#L161-L181)）。 |
| 7 | 答卷路径指 `rev2` 目录、`reviewer.channel.shard_index` `1→true`、`exits[0].ok` `true→1` 均可签发 | **A** | **实测三例在完整执行重放后全部返回 `verify_document_receipt.ok == True`** | [DRW-0056.md](file:///F:/codist/drawings/DRW-0056.md#L36) rev5「宿主绑定、三方身份…规范快照地址只在该模块判定」；[PRD-0001.md](file:///F:/codist/prd/PRD-0001.md#L2535-L2557)（REQ-207/209）。[doc_receipt_binding.py](file:///F:/codist/src/codist/doc_receipt_binding.py#L229)（及 [:372](file:///F:/codist/src/codist/doc_receipt_binding.py#L372) `facts_file`）未绑 `evidence_root(identity)`；[:236](file:///F:/codist/src/codist/doc_receipt_binding.py#L236) 与 [:364](file:///F:/codist/src/codist/doc_receipt_binding.py#L364) 用 Python `!=` 导致 `True == 1` 穿透宿主证明链。 |
| 8 | 主报告 `coverage.req_refs=true`、`conclusion=fail` 而收据 `pass`、`input.rubric` 版本不同均可签发 | **B** | **实测后两例在完整执行重放后返回 `verify_document_receipt.ok == True`**；首例历史缺 `.raw` 进 `missing_snapshot` | [PRD-0001.md](file:///F:/codist/prd/PRD-0001.md#L1660-L1671)（REQ-129/130 `codist/review@2`）；[review_schema.py](file:///F:/codist/src/codist/review_schema.py#L680) 已有唯一权威 `validate_report`，但签发器未消费；[doc_receipt_binding.py](file:///F:/codist/src/codist/doc_receipt_binding.py#L381) 仅在 `historical` 核 `verdict == conclusion`，[review_checks.py](file:///F:/codist/src/codist/review_checks.py#L1572) 仅在通过态复核结论。 |
| 9 | 显式传 `prior_artifact_raw` 但不可解析时，仍走“无原文”事件分支 | **A** | 缺 `.raw` 时进 `missing_snapshot`；读回相同非 UTF-8 字节时在 `:1615` 抛未捕获 `UnicodeDecodeError` | [DRW-0056.md](file:///F:/codist/drawings/DRW-0056.md#L15) rev5「`review_checks` 只适配事实与错误路径」；[review_checks.py](file:///F:/codist/src/codist/review_checks.py#L1375-L1398) 在 `raw is not None` 且 `receipt_machine` 为 `None` 时未阻断，误落 `event_block`，且 [:1615](file:///F:/codist/src/codist/review_checks.py#L1615) 裸 `decode("utf-8")` 早于机器块核验。 |
| 10 | `review_checks.py:1648` 仍有一行多语句，AST 用例只扫 `_replay_upstream_lines` | **D** | 无运行时影响；违反本轮排版纪律且测试覆盖面过窄 | [DRW-0056.md](file:///F:/codist/drawings/DRW-0056.md#L36) 禁语句分号压行；[review_checks.py](file:///F:/codist/src/codist/review_checks.py#L1648) 保留 `; return`，[test_doc_review_run.py](file:///F:/codist/tests/test_doc_review_run.py#L7011) 未含 `doc_receipt_binding`、[:7805](file:///F:/codist/tests/test_doc_review_run.py#L7805) 仅扫单函数。 |

---

## PRESIGN_FACTS（Q2 清单）

### 1. 签发前（含 `.raw` 首读边界）必须成立的 10 条有限事实（`F1`–`F10`）

| 编号 | 签发前必成立事实 | 责任归属 | 拒因落点 |
|---|---|---|---|
| **F1** | **主报告 `codist/review@2` 契约合法**：`report` 通过 `review_schema.validate_report(dict(report))`（顶层键闭集、四面 `coverage` 字符串数组、`findings/exits/reviewer/at/brief/rubric` 类型与 64 KB 上限），且 `report.input.rubric == review_schema.RUBRIC`。 | **报告 schema** 权威定义（`review_schema`）+ **生产端**出厂校验 + **签发器**单点调用消费 | `/input/rubric` 或 `validate_report` 首条 `path`（如 `/coverage/req_refs`） |
| **F2** | **宿主执行锚与首读 JSON 不可变绑定**：`host.exec_sha256` 为 `hex64`、`host.author` 含非空 `provider/model`；`receipt` 与 `execution` 在 `read_checked_json` 首读即冻结为 `bytes`，其摘要、字节长度、`schema` 与 `report.input.doc_receipt` 及 `host.exec_sha256` 严格一致。 | **签发器**（`seal_prior_bytes`）+ **生产端**首读辅助（`read_checked_json`） | `/input/doc_receipt`、`/input/doc_receipt/exec`、`/input/prior/trusted_host` |
| **F3** | **三方身份、顶层三轴、结论对称与显式原文可解析**：`exec.artifact == receipt.artifact == report.input.artifact`（6 键类型精确一致）且匹配 `host.artifact`；`report.type == receipt.type == kind`；`mode/stage` 一致（历史等于 `host.history_mode`）；`receipt.rubric == review_schema.RUBRIC`；`receipt.verdict == report.conclusion` 且 `receipt.independence.declared is report.reviewer.independence_declared`（历史模式须通过且 `declared is True`）；显式传入 `raw` 时须匹配 `sha256/bytes_len` **且机器块可解析**（不回退无原文分支）。 | **签发器**（身份与头一致性）+ **重放适配层**（`_history_materials` 显式 `raw` 失败直报） | `/input/{doc_receipt\|prior}/artifact`、`/conclusion`、`/input/rubric` |
| **F4** | **协议常量、四组容器类型严格相等与 `prior_source` 跨版边界**：`prompt_format`、`shard_method`、`delta_policy` 匹配常量；`exec` 与 `receipt` 的 `(exits, reviewers, prior_source, content_shards)` 经 `canonical_bytes` 相等（阻断 `1 ↔ true`、`1.0 ↔ 1`）；`baseline` 禁止 `prior_source`；`prior_source` 存在（及历史 `delta`）时必为 `{artifact_rev, report_sha256, receipt_sha256}`，满足 `1 <= artifact_rev < rev`（历史属 `prev_revs`）且两摘要为 `hex64`。 | **签发器**（元数据与版本边界；`prior_chain` 祖先实节点对账归**重放**） | `/input/{doc_receipt\|prior}/exec`、`/input/{doc_receipt\|prior}/prior_source/<字段>` |
| **F5** | **本版专属 `evidence_root(identity)` 规范地址**：`receipt`、`execution`、`snapshot`、`facts_file`（`bytes_len >= 2` 且 `sha256 == exec.facts_sha256`）、每项 `answer_files`（`bytes_len >= 2`）、每项 `evidence_shards`（`bytes_len >= 2`）路径全部精确落在当前 `identity` 的 `reviews/evidence/{id}.rev{rev}.{sha[:12]}/` 对应子目录下，禁止跨版本目录借用。 | **生产端**（`_assemble_bundle` 唯一命名）+ **签发器**（统一用 `evidence_root(identity)` 校验） | `/input/doc_receipt/{facts_file\|answers/<i\>\|evidence_shards/<i\>\|snapshot}` |
| **F6** | **正文分片连续覆盖与行区间良构**：`content_shards` 覆盖 `[0, bytes_len)` 无空洞无重叠，`index == 1..N`、`total == N`，`1 <= prev_end_line <= start_line <= end_line`（均为严格整数），`sha256` 为 `hex64`；若单片覆盖 `[0, bytes_len)` 则 `sha256 == artifact.sha256`；有显式 `raw` 时逐片核字节哈希。 | **收据形状辅助**（`doc_delta.check_content_shards`，**签发器**与非执行**重放**共用） | `/input/doc_receipt/content_shards` 及其 `/<idx>/start_line`、`/sha256` |
| **F7** | **逐片真实只读成功退出、独立证明与尝试计数**：`doc_receipt.attempt_count == len(exec.exits)`；每条 `exits[k].ok` 为严格 `bool`；每片 `1..N` 有唯一真实只读成功尝试，与 `reviewers[i-1]` 八字段类型严格相等、与 `answer_files` 摘要相等，且对 `host.author` 通过 `independence_from_proof`；`canonical_bytes(report.reviewer.get("channel")) == canonical_bytes(reviewers[-1])`。 | **签发器**（`_answer_manifest`） | `/input/doc_receipt/{exits/<k\>\|answers/<i\>\|independence\|attempt_count}`、`/reviewer/channel` |
| **F8** | **权威上游 `pins`、整件快照 `upstream_materials` 与展示行**：必需 `pins` 由机器块/确认事件及**投影 ∪ 已验账本注册事件**（显式与无版本跨图共用同一已登记集合）唯一派生；`exec.upstream_materials` 与已验快照精确相等；`report/receipt/expected` 的 `pins`（含顺序）与 `materials` 精确相等；`upstream_lines` 为严格递增正整数列表且匹配权威摘录。 | **签发器**（`_check_materials`、`check_upstream_lines`、`resolve_cross_drawing_pins`） | `/input/pins`、`/input/materials`、`/input/doc_receipt/{exec/upstream_materials\|upstream_lines}` |
| **F9** | **证据分片清单与汇总计数自洽**：`shard_count == len(evidence_shards) >= 1`；每片 `shard_id == f"shard-{i:03d}"`、`index == i`、`total == shard_count`、`bytes_len >= 2`、`covered_count + missing_count == item_count`（均非负整数），摘要列表哈希等于 `shards_sha256`；`receipt.summary` 四项计数非负、`inherited_count <= covered_count`，且分片求和同时等于 `summary` 与 `doc_receipt.{covered_count, missing_count}`。 | **收据形状校验**（`check_evidence_shards`，**生产端**生成，**签发器**与**重放**共用） | `/input/doc_receipt/{evidence_shards/<i\>\|shards_sha256\|summary\|covered_count\|missing_count}` |
| **F10** | **唯一 `.raw` 读取出口单次冻结（签发紧邻后置门）**：`read_prior_bytes` 仅接收 `SealedBytes`，将 `reader` 返回的 `bytes \| bytearray` **单次冻结为同一 `bytes` 实例**后校验长度与 SHA-256；仅 `FileNotFoundError \| KeyError` 返 `missing`，其余异常或字节失配一律返 `error`（阻断 `stale`）。 | **重放读边界**（`review_checks.read_prior_bytes`） | `/input/prior/artifact`、`/input/doc_receipt/snapshot` |

### 2. 不在 `F1`–`F10` 清单上的字段出问题时会怎样（零误放行证明）

凡不在 `F1`–`F10` 的字段，均依赖打开 `.raw`、`facts`、`shards`、`answers` 或重放 `prior_chain`，其故障路径如下，**绝无 `ok=True` 放行口子**：

1. **多片（$N \ge 2$）正文分片单片字节哈希、UTF-8 切口或真实换行号失配**：读 `.raw` 后由 `_replay_document_receipt`（[review_checks.py](file:///F:/codist/src/codist/review_checks.py#L1505-L1511)）与 `replay_shard_plan`（[doc_delta.py](file:///F:/codist/src/codist/doc_delta.py#L360-L367)，补核实际行首尾等于声明 `start_line/end_line`）拦截 → 返回 `E_REVIEW_RECORD_STALE`（`ok=False`）。历史缺 `.raw` 时 `inherited == {}`（零继承）。
2. **历史 `.raw` 机器块不可解析、ID/rev 不符或与注册哈希/确认事件 `plan_digest` 冲突**：读 `.raw` 后由 `_verify_prior_node`（[review_checks.py](file:///F:/codist/src/codist/review_checks.py#L1619-L1630)）拦截 → `status="rejected"`、`ok=False`。
3. **`facts` 内容失配、题面 `prompt_sha256` 失配、`answers` 原始答卷缺损/越界/引文失真、`findings`/`rubric`/`coverage.lines` 重建不一致、或重跑 `_run_rubric` 含阻断项**：由 [review_checks.py](file:///F:/codist/src/codist/review_checks.py#L1514-L1575) 与 [doc_review.py](file:///F:/codist/src/codist/doc_review.py#L382-L400) 逐文件重算拦截 → `ok=False`；即使报告自标 `conclusion="fail"`，在注册门 [review_checks.py](file:///F:/codist/src/codist/review_checks.py#L1118) 亦因非通过态必拒。
4. **`shards/shard-*.json` 内部 `shard_id/index/total/items`、逐项计数与清单条目不符、覆盖缺项或 S4 多跳祖先原文变化**：由 [review_checks.py](file:///F:/codist/src/codist/review_checks.py#L1525-L1580) 与 [:1646-1668](file:///F:/codist/src/codist/review_checks.py#L1646-L1668) 拦截 → `ok=False`。
5. **非授权展示文本（`report.brief` 文案、`independence.note` 文案、`summary.unknown_keys/duplicate_keys/forged_evidence` 诊断列表、`exits` 失败原因文案）**：长度与类型已由 `F1`（`validate_report`）约束；任何存在未知键/重复键/伪造引文的原始答卷已在第 3 条重放时直接判 `ok=False`，展示文本差异不可能把应拒报告变成 `ok=True`。

---

## PATCH_PLAN（Q3，逐处 file:line + 行数增减 + 腾行来源）

### 1. 模块预算总表（全部落在现有硬顶内，零压行、零分号新增、零删注释）

| 模块 | 现状行数 | 腾行（搬出/删重） | 修复新增 | 修后行数 | 硬顶 | 余量 |
|---|---:|---:|---:|---:|---:|---:|
| [doc_receipt_binding.py](file:///F:/codist/src/codist/doc_receipt_binding.py) | 395 | `-33` | `+28` | **390** | 400 | `+10` |
| [review_checks.py](file:///F:/codist/src/codist/review_checks.py) | 1811 | `-22` | `+11` | **1800** | 1817 | `+17` |
| [doc_delta.py](file:///F:/codist/src/codist/doc_delta.py) | 369 | `0` | `+28` | **397** | 400 | `+3` |
| [doc_materials.py](file:///F:/codist/src/codist/doc_materials.py) | 391 | `0` | `+8` | **399** | 400 | `+1` |
| [doc_snapshot.py](file:///F:/codist/src/codist/doc_snapshot.py) | 370 | `0` | `+22` | **392** | 400 | `+8` |
| [doc_facts.py](file:///F:/codist/src/codist/doc_facts.py) | 396 | `0` | `0` | **396** | 400 | `+4` |
| [doc_review.py](file:///F:/codist/src/codist/doc_review.py) | 400 | `0` | `0` | **400** | 400 | `0` |

### 2. 逐处修改与腾行明细

| 文件与行号 | 对应问题 | 具体动作与腾行来源 | 行数变化 |
|---|---|---|---:|
| [doc_receipt_binding.py#L100-L116](file:///F:/codist/src/codist/doc_receipt_binding.py#L100-L116) → [doc_delta.py#L358](file:///F:/codist/src/codist/doc_delta.py#L358) | **腾行 + P1-5** | 将纯内存函数 `check_content_shards` 迁至同管分片的 `doc_delta.py`（无测试直引 `doc_receipt_binding.check_content_shards`，两调用方原已导入 `doc_delta`）；补 `1 <= last_line <= start_line <= end_line` 与单片 `start==0 and end==size` 时 `sha256 == digest`，返回 `(path, msg)` 精确到 `/content_shards/<idx>/{start_line\|sha256}`；[doc_delta.py#L367](file:///F:/codist/src/codist/doc_delta.py#L367) `replay_shard_plan` 同步核对声明起止行等于 `lmaps` 实际首末行。 | `binding -17` / `delta +21` |
| [doc_receipt_binding.py#L117-L124](file:///F:/codist/src/codist/doc_receipt_binding.py#L117-L124) → [doc_materials.py#L373](file:///F:/codist/src/codist/doc_materials.py#L373) | **腾行** | 将本模块内部 0 调用、仅包装 `upstream_material_excerpts` 的 `expected_upstream_excerpts` 迁回 `doc_materials.py`；[review_checks.py#L1370](file:///F:/codist/src/codist/review_checks.py#L1370) 改调 `doc_materials.expected_upstream_excerpts`。 | `binding -8` / `materials +8` |
| [doc_receipt_binding.py#L241-L246](file:///F:/codist/src/codist/doc_receipt_binding.py#L241-L246) → [doc_delta.py#L61](file:///F:/codist/src/codist/doc_delta.py#L61) | **腾行** | 将纯内存 `index_pins`（原 `_index_pins`）迁至紧邻 `explicit_pin_problem` 的 `doc_delta.py` 并在 [doc_receipt_binding.py#L11](file:///F:/codist/src/codist/doc_receipt_binding.py#L11) 同行导入。 | `binding -8` / `delta +7` |
| [doc_receipt_binding.py#L54-L60](file:///F:/codist/src/codist/doc_receipt_binding.py#L54-L60) | **P1-4** | `HostBinding` 增加 `prev_revs: tuple[int, ...] = ()`，由 `_verify_prior_node` 传入已注册前版集合。 | `binding +1` |
| [doc_receipt_binding.py#L136-L147](file:///F:/codist/src/codist/doc_receipt_binding.py#L136-L147) | **P1-2** | `resolve_cross_drawing_pins` 先调 `ledger_hash_from_events(events, "drawing", drawing_id, 0)` 校验同图事件完整性，构造 `known = set(revs) \| event_revs`，显式与无版本两分支共用 `known` 判已登记资格，仅当声明版本不在 `known` 时选 `max(known)`。 | `binding +3` |
| [doc_receipt_binding.py#L161-L181](file:///F:/codist/src/codist/doc_receipt_binding.py#L161-L181) | **P1-6** | `check_evidence_shards` 增收可选 `summary`：逐片核 `shard_id/index/total`、`bytes_len >= 2`、`covered_count + missing_count == item_count`；交叉核对分片求和、`receipt.summary` 与 `doc_receipt.{covered_count, missing_count}`，首处冲突定位至对应子路径。 | `binding +12` |
| [doc_receipt_binding.py#L184-L238](file:///F:/codist/src/codist/doc_receipt_binding.py#L184-L238) | **P1-7** | `_answer_manifest` 接收 `identity`：每条 `exits` 强制 `isinstance(row.get("ok"), bool)`；答卷路径改为单行精确匹配 `f"{evidence_root(identity)}/answers/shard-{idx:03d}.{sha}.json"` 且 `bytes_len >= 2`；`reviewer.get("channel")` 与 `reviewers[-1]` 改用 `canonical_bytes` 比较。 | `binding +0` |
| [doc_receipt_binding.py#L311-L395](file:///F:/codist/src/codist/doc_receipt_binding.py#L311-L395) | **P1-4 / 7 / 8** | 新增 `_check_prior_source`（核 `baseline` 禁带、`1 <= artifact_rev < rev`、`prev_revs` 成员及两 `hex64` 摘要，指向 `/prior_source/<字段>`）；`(exits, reviewers, prior_source, content_shards)` 合用一次 `canonical_bytes` 比较（`-2` 行）；`receipt/exec/facts_file` 路径绑定 `evidence_root(identity)` 且 `facts.bytes_len >= 2`；两入口统一核 `rubric == RUBRIC`、`conclusion == verdict`、`independence_declared is declared`；返回前调 `review_schema.validate_report(dict(report))`。 | `binding +12` |
| [review_checks.py#L573-L593](file:///F:/codist/src/codist/review_checks.py#L573-L593) → [doc_snapshot.py#L187](file:///F:/codist/src/codist/doc_snapshot.py#L187) | **腾行** | 将纯会话读取辅助 `coverage_documents(operation)` 迁入已持有 `coverage_paths()` 的 `doc_snapshot.py`，原位留单行别名 `coverage_documents = doc_snapshot.coverage_documents`；同步精简 [review_checks.py#L20-L23](file:///F:/codist/src/codist/review_checks.py#L20-L23) 导入行（`-1` 行）。 | `checks -21` / `snapshot +22` |
| [review_checks.py#L890-L900](file:///F:/codist/src/codist/review_checks.py#L890-L900) | **P1-3 / 10** | `read_prior_bytes` 展开单行 `try/except`，将 `raw` 单次冻结为 `frozen = raw if type(raw) is bytes else (bytes(raw) if isinstance(raw, bytearray) else None)`，长度、SHA 与返回值共用同一 `frozen`。 | `checks +3` |
| [review_checks.py#L1375](file:///F:/codist/src/codist/review_checks.py#L1375), [#L1615](file:///F:/codist/src/codist/review_checks.py#L1615) | **P1-9** | `_history_materials` 在 `raw is not None and block is None` 时立即返回 `MaterialEvidence(None, {}, ..., "/input/prior/artifact")`；`_verify_prior_node` 将 `verified_raw.decode("utf-8")` 下移至 `prior_block` 非空核验之后（`0` 净行），消除非 UTF-8 裸抛异常。 | `checks +2` |
| [review_checks.py#L1504-L1575](file:///F:/codist/src/codist/review_checks.py#L1504-L1575) | **P1-5 / 6 / 8** | 适配 `check_content_shards` 新返回元组；非执行分支补核 `rubric/verdict` 与 `summary`；分片打开后核对 `s_obj` 的 `shard_id/index/total` 及实算 `covered/item` 数等于清单项。 | `checks +4` |
| [review_checks.py#L1600](file:///F:/codist/src/codist/review_checks.py#L1600), [#L1648-L1650](file:///F:/codist/src/codist/review_checks.py#L1648-L1650) | **P1-4 / 10** | `:1600` 传入 `tuple(prev_revs)`；展开 `:1648` 的 `if prev_node is None:` 为三行标准块（`+2` 行）；删除已前移至签发器的 `:1650` 冗余 `prior_source` 元数据检查（`-1` 行）。 | `checks +1` |
| [test_doc_review_run.py#L7011](file:///F:/codist/tests/test_doc_review_run.py#L7011), [#L7803](file:///F:/codist/tests/test_doc_review_run.py#L7803) | **P1-2..10** | `:7011` 将 `doc_receipt_binding` 纳入零分号/单行单语句/嵌套三元 AST 全模块门禁；`:7803` 扩扫 `review_checks` R44 以来全部改动函数；补齐 #2–#9 单一矛盾红绿用例。 | 测试文件无硬顶 |

### 3. 不修项与降级 P2 债清单

| 对象 | 处置决定 | 理由、责任人与到期条件 |
|---|---|---|
| **R47 P1-1**（跨版 ARCH `REQ-01` 继承记录） | **不改生产代码、不挂债，走 `argue` 裁决关闭** | 契约规定 ARCH `scope` 与注册端共用对称差（详 Q4），`REQ-01` 不在 `scope` 内；只需在测试中补充或指明对称差口径，无需改码。 |
| **`receipt/exec` 非授权展示文案的独立 schema 化**（`brief`/`independence.note`/`summary` 诊断数组等） | **不在签发器逐字重拼，登记 P2 债** | 已证不影响 `ok=True` 安全性（详 Q2 §2.5）；塞进 400 行签发器会破坏单一核算边界。`owner: supervisor`，到期：`M10` 收口门（`closure_gate`）前决定是否抽独立只读 schema。 |
| **R47 原有 P2-1**（[review_checks.py#L1336](file:///F:/codist/src/codist/review_checks.py#L1336)、[#L1371](file:///F:/codist/src/codist/review_checks.py#L1371) 非执行摘录重建材料错误路径归因） | **保持 P2 债移交督导**（或利用 `review_checks` 剩余 17 行顺手 `+3` 行收掉） | `require_execution=False` 不签发 `SealedBytes`、不产注册放行结论，仅影响诊断 `path` 粒度。若不随本轮改，按 REQ-131/143 在提交门移交督导落 P2 债（`owner: supervisor`，到期：`M10` 收口前清零）。 |

> **[操作员决策 · 可选后续结构调整摘要（非 T02 阻塞前置）]**
> 当前 6 个 `doc_*` 模块已有 5 个处于 `390–400/400` 高水位，根因是 `codist/review@2` 拥有独立的 974 行 `review_schema.py`，而新增的 `codist/doc-review-receipt@1` 与 `codist/doc-review-exec@1` 没有独立 schema 模块，导致容器形状校验与外部权威绑定挤在同一个 400 行模块内。T02 本轮无需拆模块即可在预算内收敛；若 T03 或后续里程碑再扩收据字段，建议由操作员授权新增纯 `domain` 层模块 `doc_receipt_schema.py`（`≤400` 行，零 I/O），专司 `receipt/exec/shard` JSON 形状校验，让 `doc_receipt_binding.py` 纯粹保留宿主、身份、材料与规范地址绑定。

---

## INHERITANCE_VERDICT（Q4）

**唯一裁定：契约不要求（R47 P1-1 属评审要求过度；根源是 `prompt-r47.md:23` 与 `review-task-r47.md:14-15` 将 R45 P1-1“前版不取 `rev - 1` 从而不把未变项误列为应审项”口语化简写成了“继承 `REQ-01`、只派 `REQ-02`”）。**

### 1. 原文与代码铁证

1. **PRD 原文绑定的是“本次注册对象的独立 `scope`”**：
   - [PRD-0001.md](file:///F:/codist/prd/PRD-0001.md#L2546)（`REQ-208`）：「**宿主按本次注册对象的独立 scope 生成待审行**……顶层四个覆盖数组只投影 covered 项。未知键、重复键、漏答、伪造位置、**任一应审项**未覆盖均不得放行。delta 只有在项与相关输入未变且有可复核前版独立收据时才继承覆盖并保留来源，否则列缺口」。
   - [PRD-0001.md](file:///F:/codist/prd/PRD-0001.md#L1660)（`REQ-129`）：「coverage 缺 **scope 里任一项**即拒」。
2. **图纸原文明确区分四类文档的共享注册 `scope`，其中 ARCH 定义为“变化范围”而非全量**：
   - [DRW-0056.md](file:///F:/codist/drawings/DRW-0056.md#L11)：「**候选身份、scope/pins 与注册端共用：PRD 全量 REQ/AC，ARCH 变化范围和上游 pin，图纸任务、traces 和 pins，里程碑计划 REQ 并集和 pins。**」
   - [DRW-0056.md](file:///F:/codist/drawings/DRW-0056.md#L367)（D-05）：「**复用现有注册判据，不新造 scope 计算权威。**」
   - [DRW-0056.md](file:///F:/codist/drawings/DRW-0056.md#L484)（`done_when.fail`）：「信任模型自报、缺损证据或**另造生产者专用身份/scope**。」
3. **注册端权威代码与测试早已锁死 ARCH `scope` 为对称差**：
   - [arch_register.py](file:///F:/codist/src/codist/arch_register.py#L330-L350) `_review_scope` 定义 `refs = _component_reqs(block) ^ _component_reqs(previous)`（仅当 `layers/modules` 变更时补 `REQ-94`），与 [doc_facts.py](file:///F:/codist/src/codist/doc_facts.py#L345-L350) 逐字同构；[test_review_record_gate.py](file:///F:/codist/tests/test_review_record_gate.py#L536-L558) `test_t5_empty_artifact_scope_is_refused` 更明确锁定：若两版 ARCH 组件 REQ 无对称差变化，哪怕报告 `coverage.req_refs == ["REQ-01", "REQ-02"]`，注册门也必须按空 `scope` 拒绝注册。
   - 在 PRD / 图纸 / 里程碑三类中，注册 `scope` 是全量集合，故未变项在 `scope` 内、必须走 `inherited`；而在 ARCH 中，未变组件 `REQ-01` 本就不在 `scope` 内。若强行将 `scope` 外的 `REQ-01` 塞进 `inherited` 与 `evidence_shards`，会立即击穿 [doc_delta.py](file:///F:/codist/src/codist/doc_delta.py#L78)（三类分流并集必须等于 `expected_set`）与 [review_checks.py](file:///F:/codist/src/codist/review_checks.py#L1578)（`收据包含 scope 外额外项`）。

### 2. 两种结论下各自的修法对照

- **按本报告结论（契约不要求 —— 推荐执行）**：
  1. **生产代码 0 改动**：保持 [doc_facts.py](file:///F:/codist/src/codist/doc_facts.py#L345) 与 [arch_register.py](file:///F:/codist/src/codist/arch_register.py#L336) 对称差完全一致。
  2. **督导侧处置**：对 R47 P1-1 按 REQ-137/139 以 `DRW-0056.md:11,367,484` 原文裁决关闭，并在 R48 复审任务书中删去“ARCH 对称差外 `REQ-01` 需产出继承记录”的表述；若需在用例中同时展示 ARCH 的 `inherited` 能力，可在 [test_doc_review_run.py](file:///F:/codist/tests/test_doc_review_run.py#L7538) 旁增设一个“其他组件改 `modules` 触发 `REQ-94` 进入 ARCH `scope`，而承载 `REQ-94` 的组件/模块/层/ADR 未变 → `REQ-94` 写入 `inherited`”的正例（纯测试新增，不碰生产代码）。
- **假若操作员改判为“契约要求 ARCH 也对未变组件 REQ 记继承来源”（须先走设计变更，不可在 T02 单边改码）**：
  1. 必须先由操作员修订 `DRW-0056.md:11`（「ARCH 变化范围」改为「ARCH 组件全量 REQ」）并将 `src/codist/arch_register.py` 纳入写集；
  2. 同步修改 [arch_register.py](file:///F:/codist/src/codist/arch_register.py#L334-L350) `_review_scope` 与 [doc_facts.py](file:///F:/codist/src/codist/doc_facts.py#L345) `doc_scope`（去掉对称差 `^`，仅在组件/模块/层全无实质变化且非 `pin_only` 时判空范围），并同步迁移 [test_review_record_gate.py](file:///F:/codist/tests/test_review_record_gate.py#L194) 的 `ARCH_SCOPE` 与生效点切换逻辑（否则本仓 `ARCH-0001` 升 rev71 时因历史 rev70 无 M10B 收据会导致 200+ 条未变 REQ 全部落 `missing_prior_report` 死锁）。这也反向印证原设计采用对称差并非疏漏，而是刻意设计。

---

## CONVERGENCE（Q5）

### 1. 对照 Q2 清单的现状差距

按 Q2 的 `F1`–`F10` 逐条核对：目前仅 **`F2`** 完全达标，其余 **9 条（`F1`、`F3`–`F10`）各有局部缺口**，精确对应 Q1 中的 **8 条功能性 P1（#2–#9）**（另加 1 条排版测试 #10；#1 无缺口）。按 Q3 补丁计划可在单轮内将 `F1`–`F10` 全部补齐至 100%。

### 2. 修完是否还会再来一轮“10 条新 P1”？

**明确判断：取决于复审任务书的判据写法——按现行判据写法必不收敛；切换为 Q2 有界判据后本轮即收敛。**

- **导致四轮不降反升的无界判据定位**：[`dispatch/DRW-0056/T02/review-task-r47.md`](file:///F:/codist/dispatch/DRW-0056/T02/review-task-r47.md#L31-L32) 第 31–32 行 **Q4**：
  > `以“签发前可知的矛盾必须在签发前判、且拒因指向具体对象”为标准，扫一遍签发器与两条重放分支，指出任何还能先签发/先读 .raw 的已知矛盾形态`
- **为什么这条判据在结构上不可收敛**：调用 `seal_prior_bytes` 时，`report`、`receipt`、`execution` 三份完整 JSON 已全部在内存中。“不读 `.raw` 即可推知的任何矛盾”等价于要求 **400 行硬顶**的签发器完整覆盖三份文档几十个字段的全部静态 schema 及所有冗余展示字段的代数蕴涵（例如修完本轮 9 条后，按同一无界标准仍可继续构造：`exits` 中失败项 `attempt` 序号不连续、`exit_code == 0` 却标 `terminal="invalid_answer"` 但缺 `answer_sha256`、`independence.reviewer != reviewers[-1]`、`independence.note` 前缀与 `declared` 不符、`report.brief` 内 `covered=X/Y` 数字与 `summary` 不一致、`summary.unknown_keys` 元素非字符串、多片总字节 `2` 却声明 `end_line=50` 等无限变体）。而在架构上，历史前报缺 `.raw` 时 `inherited` 恒为空集（零继承），根本不需要靠穷举所有次要展示字段来防伪造放行。

### 3. 上呈操作员的“有界化判据”措辞建议

建议督导将后续复审任务书中的开放式 Q4 替换为以下**有界闭集判据**（由操作员确认）：

> **【文档评审凭据签发与重放有界验收判据】**
> 1. **签发前必拦闭集（缺 `.raw` 亦须零签发、零读 `.raw`）仅限 `F1`–`F9`**：① 主报告通过 `review_schema.validate_report` 且 `rubric` 常量一致；② 宿主 `exec_sha256`、作者通道及首读 `receipt/exec` 字节摘要/长度/schema 匹配；③ 三方 `artifact` 六字段、`type/mode/stage`、`conclusion == verdict`、`independence_declared is declared` 一致，显式传入的 `raw` 可解析；④ 协议常量一致，`(exits, reviewers, prior_source, content_shards)` 经 `canonical_bytes` 类型严格相等，`prior_source` 满足 `1 <= artifact_rev < rev`、已注册成员资格及双 `hex64` 摘要；⑤ `receipt/exec/facts/answers/shards/snapshot` 路径均精确落在本版 `evidence_root(identity)` 且 JSON `bytes_len >= 2`；⑥ `content_shards` 连续覆盖 `[0, bytes_len)`、行号正整数单调递增、单片整件 `sha256 == artifact.sha256`；⑦ 每片唯一真实只读成功退出、`exits[*].ok` 为布尔、`attempt_count == len(exits)`、`reviewer.channel` 与末片证明 `canonical_bytes` 相等且对作者独立；⑧ 权威 `pins`（投影 ∪ 已验注册事件）、`upstream_materials`、`materials`、`upstream_lines` 一致；⑨ `evidence_shards` 清单字段（`shard_id/index/total/path/sha256/bytes_len>=2/计数和`）、`summary` 与 `doc_receipt.{covered_count,missing_count}` 自洽。
> 2. **闭集外字段的收敛红线**：凡不在上述九条闭集内的字段（含需读 `.raw`/`facts`/`shards`/`answers`/`prior_chain` 重算的内容及 `brief`/`note`/失败诊断文案等非授权字段），在 `read_prior_bytes` 单次冻结校验（`F10`）之后由重放或注册门裁决；**只要篡改后 `verify_document_receipt` 与注册门不返回 `ok=True`/`pass`，且历史缺 `.raw` 时 `inherited` 恒为空集，即判定合规，不再以“可在读 `.raw` 前推知矛盾”定 P0/P1**。
> 3. **继承范围红线**：Delta 继承仅对与注册端共用的权威 `scope` 内项目生效；ARCH 对称差 `scope` 之外的未变项不写收据继承记录。
