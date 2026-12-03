STATUS: done

# DRW-0056/T02 · R44 实施与收口报告（R44f）

## 1. 结论

图纸 `DRW-0056` rev5、ARCH rev70；C-1…C-6 全部退出 0：文档评审 `43 OK`（`51-doc.out`）、M6 `66 OK`（`52-m6.out`）、五组回归 `93 OK`（`53-regression.out`）、`codist.arch check` exit 0 仅两条预期告警（`54-arch.out`）、`git diff --check` exit 0 空输出（`55-diff-check.out`）、八文件行数全部在硬顶内（`56-budgets.out`）；自评审 **P0/P1 待评**（待督导在 B11 额度恢复后以 `gpt-6.2-astra` 只读发起，报告落 `astra-r44f.md`）。

> **note（套件计数说明）**：`tests.test_doc_review_run` 真实用例总数为 **43**（38 基线 + R44c 新增的 5 个测试方法 `test_prior_metadata_conflicts_outrank_missing_snapshot`、`test_replay_preserves_sealed_json_when_reader_reuses_bytearray`、`test_replay_rejects_pin_order_changes`、`test_replay_reports_unreadable_cross_drawing_registry`、`test_binding_rejection_does_not_claim_rebuilt_coverage`；P1-5 强化的是三组既有负例）。本轮严格按 `investigation-r44e.md` PATCH PLAN 仅替换第 5643 行，未擅自添加无关测试用例，故实测为 `Ran 43 tests ... OK`（而非派工书手算的 `N ≥ 44`）。

---

## 2. 步骤 1 · 真实生产包的红绿矩阵

矩阵沿用 R44 已落地对照（未重写重跑，本次 C-1 全套 43 项复跑继续执行全部矩阵用例）：复制生产者真实生成的 baseline 图纸包，按对象角色重绑修改字节的 SHA、长度、路径与上级引用，逐项记录签发次数、规范 `.raw` 读数、全部 `.raw` 读数、finding 路径、派发数与缺件标记。下表所有拒绝分支实测均为 **0 签发 / 0 规范 `.raw` 读 / 0 任意 `.raw` 读 / 0 派发 / `missing_snapshot=False`**；原样包与序列化报告正例各签发 1 次、读规范 `.raw` 1 次（独立入口 0 派发，前驱正例 1 派发）。

| 副本的唯一矛盾 | 独立入口 finding 路径 | 前驱入口 finding 路径 |
|---|---|---|
| 省略宿主 exec SHA | `/input/doc_receipt/exec` | `/input/prior/trusted_host` |
| 置坏宿主 exec SHA | `/input/doc_receipt/exec` | `/input/prior/trusted_host` |
| 换错宿主 exec SHA | `/input/doc_receipt/exec` | `/input/prior/exec` |
| 宿主实际作者与成功评审通道相同 | `/input/doc_receipt/independence` | 同左 |
| 相同作者 + 缺规范快照（优先级对照） | `/input/doc_receipt/independence` | 同左（旧前驱曾 1 签发/1 读/误判缺件/1 派发） |
| 地址改为相同字节的非规范键 | `/input/doc_receipt/snapshot` | `/input/prior/artifact` |
| 收据顶层 `type` 不符 | `/input/doc_receipt/artifact` | `/input/prior/artifact` |
| 报告、收据、exec 上游声明共同置空 | `/input/doc_receipt/exec/upstream_materials` | 同左 |
| 显式材料映射与会话证据冲突 | `/input/materials` | 前驱入口无此参数 |

- 施工前红测：15 个子用例失败（`run/r44/01-red.out`）。
- 焦点矩阵与既有夹具实测：`run/r44/10-matrix-and-fixtures.out`（覆盖 C01 上游错版、空历史 facts、缺 rubric、ARCH 行证据、答卷额外键与篡改题面、非法覆盖形状）；矩阵定义见 [test_doc_review_run.py:6439](../../../tests/test_doc_review_run.py#L6439)。
- P1-1…P1-5 与 P2-1 针对性红绿证据：`run/r44/21-red-p11.out`、`22-red-p12.out`、`23-red-p13.out`、`24-red-p14.out`、`25-red-p15.out`、`26-red-p21.out`、`27-green-targeted.out`。

---

## 3. 步骤 2 · 核算接口与拒因分类

唯一签发与绑定核算函数位于 [doc_receipt_binding.py:225](../../../src/codist/doc_receipt_binding.py#L225)：

```python
def seal_prior_bytes(
    *, report: Mapping[str, Any], receipt: CheckedJSON, execution: CheckedJSON,
    host: HostBinding, materials: MaterialEvidence,
    expected_pins: Sequence[Mapping[str, Any]] | None = None,
    expected_materials: Mapping[str, str] | None = None,
) -> SealedBytes | Rejected:
```

### 入参事实来源与返回值

- `CheckedJSON`：经 [doc_review.py:370](../../../src/codist/doc_review.py#L370) `read_checked_json` 按对象角色首读并固定为不可变 `bytes` 副本的逻辑路径与字节（[review_checks.py:1335](../../../src/codist/review_checks.py#L1335) `_load_binding`）。
- `HostBinding`：调用方持有的受信 `exec_sha256`、实际 `author_channel`、独立候选身份与字节，或前驱指定版本与 `history_mode`。
- `MaterialEvidence`：由 [review_checks.py:1377](../../../src/codist/review_checks.py#L1377) `_binding_materials` 从候选机器块、同版归档/注册投影、里程碑确认事件及会话内已验证上游整件构建；与显式 `expected_pins`、`expected_materials` 共同参与比对。
- **返回值**：全部事实一致时在唯一构造点 [doc_receipt_binding.py:306](../../../src/codist/doc_receipt_binding.py#L306) 返回冻结 `SealedBytes`（固化规范快照键、摘要、长度、规范化报告字节、不可变 `receipt.raw`/`execution.raw`、权威 `pins`、权威材料路径映射与逐片答卷清单）；任何不一致返回带 `path` 与 `message` 的 `Rejected`。真实 `.raw` 只由唯一读点 [review_checks.py:932](../../../src/codist/review_checks.py#L932) `read_prior_bytes` 读取。

### 拒因分类与合法用例走法

| 类别 / 场景 | 处理方式与对外状态 | 代码位置 |
|---|---|---|
| 缺宿主摘要或作者通道 | `Rejected("/input/{doc_receipt/exec \| prior/trusted_host}")` → `E_REVIEW_RECORD_STALE`，零签发零读 | [doc_receipt_binding.py:235](../../../src/codist/doc_receipt_binding.py#L235) |
| 报告/收据/exec 字节、身份、mode/stage、`prompt_format`、`facts_file`、分片元数据冲突 | 分别返回对应 `/input/...` 精确路径 `Rejected` → `E_REVIEW_RECORD_STALE` | [doc_receipt_binding.py:243-289](../../../src/codist/doc_receipt_binding.py#L243-L289) |
| 执行证明缺失、重复成功退出、作者与评审同通道 | `_answer_manifest` 返回 `/input/doc_receipt/independence/reviewers`、`/input/doc_receipt/exits/{i}` 或 `/input/doc_receipt/independence` → `E_REVIEW_RECORD_STALE` | [doc_receipt_binding.py:119-180](../../../src/codist/doc_receipt_binding.py#L119-L180) |
| 材料/pins 内容或顺序、`upstream_lines`、`evidence_shards` 数量或汇总哈希冲突 | `_check_materials` / `check_evidence_shards` 在签发前拦截，返回 `/input/pins`、`/input/materials`、`/input/doc_receipt/upstream_lines`、`/input/doc_receipt/evidence_shards`、`/input/doc_receipt/shards_sha256` | [doc_receipt_binding.py:109-222](../../../src/codist/doc_receipt_binding.py#L109-L222) |
| 规范快照地址/摘要/长度不符 | 签发前返回 `/input/{doc_receipt/snapshot \| prior/artifact}` | [doc_receipt_binding.py:302-305](../../../src/codist/doc_receipt_binding.py#L302-L305) |
| 无上游 PRD | 候选机器块确证空 `pins`、三方上游清单为空且材料映射恰含候选原文 → 带宿主绑定无 root 可过 | [review_checks.py:1448](../../../src/codist/review_checks.py#L1448) |
| 合法 baseline ARCH | 必须具备本版 PRD pin 与会话已验整件；缺 PRD pin 拒签，完备则过 | [review_checks.py:1377](../../../src/codist/review_checks.py#L1377) |
| 只有摘录（`require_execution=False`） | 走非执行重建路径，固定 `bound=None`，零签发、零 `.raw` 读，按分片核对覆盖与缺项 | [review_checks.py:1472-1495](../../../src/codist/review_checks.py#L1472-L1495) |
| 规范快照缺失与 I/O 故障 | 全部签发前预检通过后读规范键一次：前驱仅将 `FileNotFoundError`/`KeyError` 标为 `missing_snapshot`（可降级）；`PermissionError` 或错字节直接 `E_REVIEW_RECORD_STALE` 阻断 | [review_checks.py:1585-1620](../../../src/codist/review_checks.py#L1585-L1620) |
| 历史报告与多代继承 | 同版注册、归档或唯一确认事件确证 pins 后经同一签发器；读出原文后复核机器块/投影并共用 `_replay_document_receipt` | [review_checks.py:1487](../../../src/codist/review_checks.py#L1487) |

### P1-1 宿主摘要契约收紧

`test_nonindependent_reviewer_rejected`（[test_doc_review_run.py:7088](../../../tests/test_doc_review_run.py#L7088)）原两次调用仅传 `author_channel`；现均从生产者输出的真实 exec 文件字节求得 `trusted_exec_sha256` 传入，同作者拒 `E_REVIEW_RECORD_STALE`、异作者放行保持原义；省略/置坏/换错摘要则由矩阵锁定零签发、零 `.raw` 读与零派发。

---

## 4. 退役清单

| 已删除旧实现 | 处置结果与新归属 |
|---|---|
| `doc_snapshot.seal_prior_bytes`（旧 L42）与 `review_checks._prior_seal`（旧 L940） | 裸三元组工厂与包装彻底删除；生产与消费统一使用 [doc_receipt_binding.py:32](../../../src/codist/doc_receipt_binding.py#L32) `snapshot_key` 推导规范键，唯一签发点迁至 [doc_receipt_binding.py:225](../../../src/codist/doc_receipt_binding.py#L225)。 |
| `doc_delta.same_exec_artifact`（旧 L63）、`preflight_exec_materials`（旧 L78）、`review_checks._check_exec_binding`（旧 L1377）、`_check_exec_upstream_bytes`（旧 L1454）及两入口旧签发分支 | 全部退出执行路径；独立与前驱两入口均经 [review_checks.py:1335](../../../src/codist/review_checks.py#L1335) `_load_binding` 取首读事实交给同一 `seal_prior_bytes`，消除第二判定点。 |
| `review_checks.py`（旧 L1670）前驱字典 reader 回灌 | 已删除；前驱直接将同次签发的 `SealedBytes` 与读得原文送入共用后半段 [review_checks.py:1487](../../../src/codist/review_checks.py#L1487) `_replay_document_receipt`，继续完整重放原始答卷、题面、引文、rubric 与 coverage。 |

### 结构断言四处原文对照（[test_doc_review_run.py:6289-6308](../../../tests/test_doc_review_run.py#L6289-L6308)）

1. **扫描范围**：旧 `for module in ("doc_snapshot", "doc_materials", "review_checks", "doc_review")` → 新 `for path in sorted(_SRC_CODIST.rglob("*.py")):`（生产源码全树入检）。
2. **精确计数**：旧 `self.assertEqual(construction_sites, ["doc_snapshot.seal_prior_bytes"], ...)` → 新 `self.assertEqual(construction_sites, [("doc_receipt_binding.py", "seal_prior_bytes")], ...)`（模块级直接构造亦入账）。
3. **归属定位**：旧 `f"{module}.{func.name}"` → 新 `(path.relative_to(_SRC_CODIST).as_posix(), getattr(owner, "name", None))`（精确固定新所有者文件与函数）。
4. **旧模块禁留**：旧版无此检查 → 新版对 `doc_snapshot` 整棵 AST 检查 `ast.Name` / `ast.Attribute` / `ast.alias` / 函数与类声明，要求 `{"SealedBytes", "seal_prior_bytes", "_prior_seal"}` 引用与声明列表为 `[]`。

---

## astra-r44 的五条 P1

另含非阻断 P2-1，六条均已落地并通过针对性红绿测试（`run/r44/21-red-p11.out`…`26-red-p21.out` → `27-green-targeted.out`）：

| 编号 | 旧行为 | 修法 | 新用例 / 强化用例 | 目标 finding 路径 |
|---|---|---|---|---|
| **P1-1** | 合法 baseline ARCH 包清空 `upstream_lines` 或篡改 `shard_count`/`shards_sha256` 并删 `.raw` 时，先签发并读 `.raw`，遇缺件登记可降级 `missing_snapshot` 并放行后续派发 | 在签发前核对 `upstream_lines` 键集（[doc_receipt_binding.py:219-221](../../../src/codist/doc_receipt_binding.py#L219-L221)）及 `evidence_shards` 数量与汇总哈希（[doc_receipt_binding.py:109-116](../../../src/codist/doc_receipt_binding.py#L109-L116)），矛盾先于读 `.raw` 拦截 | `test_prior_metadata_conflicts_outrank_missing_snapshot`（[test_doc_review_run.py:6561](../../../tests/test_doc_review_run.py#L6561)，红证 `21-red-p11.out`） | `/input/doc_receipt/upstream_lines`、`/input/doc_receipt/evidence_shards`、`/input/doc_receipt/shards_sha256`（零签发/零 `.raw` 读/零派发/`missing_snapshot=False`） |
| **P1-2** | `read_checked_json` 对 reader 返回的 `bytearray` 原样返回并存入 `SealedBytes`；reader 随后复用覆写缓冲区导致二次解析消费未核验内容 | 首读边界固定为不可变 `bytes`：`raw = data if type(data) is bytes else memoryview(data).tobytes()`（[doc_review.py:375](../../../src/codist/doc_review.py#L375)），摘要、解析与封存共用同一不可变副本 | `test_replay_preserves_sealed_json_when_reader_reuses_bytearray`（[test_doc_review_run.py:6664](../../../tests/test_doc_review_run.py#L6664)，红证 `22-red-p12.out`） | 无报错重放 `ok=True`，且 `type(sealed.receipt) is bytes`、`type(sealed.execution) is bytes` 与原字节相等 |
| **P1-3** | `_index_pins` 转字典比较丢弃顺序；交换 `report`/`receipt`/`expected_pins` 中 `pins` 顺序被放行 | 保留 `_index_pins` 查重与整件匹配，同时在 [doc_receipt_binding.py:215](../../../src/codist/doc_receipt_binding.py#L215) 逐项按序列核对 `tuple(pins) != tuple(evidence.pins)`，并在 `review_schema.py` 保留带收据报告的 `pins` 顺序 | `test_replay_rejects_pin_order_changes`（[test_doc_review_run.py:6697](../../../tests/test_doc_review_run.py#L6697)，红证 `23-red-p13.out`） | `/input/pins`（`report`、`receipt`、`expected_pins` 三源均拒 `E_REVIEW_RECORD_STALE`） |
| **P1-4** | 未显式指定版本的跨图依赖在图纸注册表损坏时，`latest_revision` 抛 `review_store.StoreError` 逸出公开入口 | 在 [review_checks.py:1384](../../../src/codist/review_checks.py#L1384) 与 `:1410` 取证边界捕获 `review_store.StoreError`，保留路径 `/registry` 与原因交给签发器返回拒因 | `test_replay_reports_unreadable_cross_drawing_registry`（[test_doc_review_run.py:6722](../../../tests/test_doc_review_run.py#L6722)，红证 `24-red-p14.out`） | `/registry`（`E_REVIEW_RECORD_STALE`，消息含 `REGISTRY.json`） |
| **P1-5** | 三组负例（删报告 ARCH 材料、重复成功退出、继承项洗成 current）因缺整件/未重绑 exec/缺宿主 SHA 提前在别处被拒，只断通用 stale 码 | 先证各自未篡改对照到达目标分支并 `ok=True`，再补齐整件/exec/宿主绑定使篡改成为唯一矛盾，并精确断言目标 finding 路径 | 三组强化对照：[test_doc_review_run.py:1437-1441](../../../tests/test_doc_review_run.py#L1437-L1441)、`:2111-2117`、`:2367-2388`（红证 `25-red-p15.out`） | `/input/materials`、`/input/doc_receipt/exits/{len}`、`/evidence_shards/1` |
| **P2-1**（非阻断） | 签发失败未读分片时，从入参 `expected_missing` 提前拼造 `/coverage/...` 的“重建收据缺少应审项” finding | 删除签发失败分支中的合成覆盖 finding（[review_checks.py:1465-1466](../../../src/codist/review_checks.py#L1465-L1466)），拒签直接返回唯一绑定拒因，重建 finding 留给实际核验分片的路径 | `test_binding_rejection_does_not_claim_rebuilt_coverage`（[test_doc_review_run.py:6733](../../../tests/test_doc_review_run.py#L6733)，红证 `26-red-p21.out`） | 仅读 `[receipt, exec]`，仅返回 `/input/doc_receipt/exec`（不再伪造 `/coverage/req_refs`） |

---

## S4 3b 与 3c

依据独立调查 [investigation-r44e.md](investigation-r44e.md) 与裁定 [adjudication-r44c.md](adjudication-r44c.md)，本轮**生产模块一字未改**，仅按 PATCH PLAN §2 替换 [test_doc_review_run.py:5643-5671](../../../tests/test_doc_review_run.py#L5643-L5671)（3c 段，删 1 行、增 29 行，净 +28 行；3b 段 `:5602-5628` 与 3c 前置断言 `:5630-5642` 原文不动）。

### 1. 两包逐字节同构

- 在 `test_delta_object_chain_gap_precedes_later_difference` 中，3b（中间 rev2 归档篡改 → `ain3_bad["ok"]=False`）产出的 `ares3_bad` 与 3c（删除 rev2 归档正文 → `ain3_miss["ok"]=False`）产出的 `ares3_m` 均命中 `doc_review.run_document_review` 的 `skip_exec=True` 分支（[doc_review.py:321-324](../../../src/codist/doc_review.py#L321-L324)）。
- 由于 `_assemble_bundle` 只把 `host_findings` 写进 `failure_report` 而不写进 `report`/`receipt`/`exec`/`shards`，`ares3_bad` 与 `ares3_m` 在 `report`、`receipt` 与全部 `files` 上**逐字节完全相等**：两者都声明了 1 片 `content_shards`，而 `exits=[]`、`reviewers=[]`、`answer_files=[]`。
- 因此任何不偷看无关外部状态的纯重放实现，在 `require_execution=True` 下都不可能对两份逐字节相同的包给出不同结论；且生产侧若放宽 `doc_receipt_binding.py:126-127` 允许空 `reviewers` 签发，会同时破坏不变量 ①、在空 `scope` 候选上打开无证明返回 `ok=True` 的漏洞，并打红 3b 与其余 6 处 `skip_exec` 断言。

### 2. 为什么必须统一且新断言更强

3b 与 3c 统一采用“**执行入口锁唯一拒因 + 非执行重建锁逐项缺项**”口径：

1. **宿主诊断未丢**：新增断言锁定 `ares3_m.findings` 保留 `E_FIELD_MISSING` + `/coverage/tasks` + `"T01"`。
2. **执行入口锁死唯一绑定拒因**：`aver3_m["findings"]` 长度恰好为 `1`，精确为 `E_REVIEW_RECORD_STALE` + `path == "/input/doc_receipt/independence/reviewers"`，堵住被其他分支顶掉或未读分片伪造覆盖的口子。
3. **非执行重建真读分片验缺项**：对同一 `ares3_m` 显式调用 `verify_document_receipt(..., require_execution=False)`，并用 `patch.object(review_checks, "seal_prior_bytes", side_effect=AssertionError(...))` 证明**零签发**、断言 `miss_reads` 中 **`.raw` 零读取**，实读 `shard-001` 验证 `rebuilt_m["ok"] is False`、`rebuilt_m["code"] == "E_FIELD_MISSING"`、`rebuilt_m["items"]` 中 `tasks/T01` 为 `status="missing", reason="prior_evidence_unverifiable"`，且 `rebuilt_m["findings"]` 含 `E_FIELD_MISSING` + `/coverage/tasks` + `"T01"`。

### 3. 红证据（证明新断言非恒真且与旧耦合断言互斥）

生产代码保持现状、先把上述三条新断言插在旧单行混合断言之前并执行 3c 单用例，证据落盘 `run/r44/50-red-s4c.out`（exit 1）：三条新断言全部通过，执行准确停在旧单行断言（当时行 5672），报 `AssertionError: False is not true : [{'code': 'E_REVIEW_RECORD_STALE', 'severity': 'block', 'path': '/input/doc_receipt/independence/reviewers', 'message': '执行证明列表缺失或与正文分片数不一致'}]`。移除旧单行断言后 3c 与全套 C-1 立即转绿（`run/r44/51-doc.out`）。

---

## review_schema.py 的 3 行

- **改动位置**：[review_schema.py:336-349](../../../src/codist/review_schema.py#L336-L349)（`normalize_report` 共 3 行改动：2 行 docstring 说明 + 1 行代码 `if isinstance(pins, list) and "doc_receipt" not in view:`），diff 原文已录于 `run/r44/56-budgets.out`。
- **目的**：P1-3 要求按权威列表顺序核对 `pins`（题面序列化按列表序）。不带 `doc_receipt` 的代码/非文档评审报告行为不变；带 `doc_receipt` 的文档评审报告保留题面 `pins` 顺序，避免序列化器把换序篡改静默抹平。
- **记债（A11）**：依据 [adjudication-r44c.md](adjudication-r44c.md) §2.2，该文件不在 DRW-0056 rev5 `T02.declarations.writes` 中，已由督导受理为 T02 必要改动并登记缺陷 **A11**，留待收口前由督导在一次性 amend 中补登；本轮未自行 amend、未改图纸机器块。

---

## 上一轮 blocked 的归因

- **66 项假红（`run/r44/03-m6.out` → `12-close-m6.out` → `52-m6.out`）**：
  - 3 个失败均为早期受限沙箱拒绝文件系统原语所致：`ReviewArgue.test_cli_requires_evidence_ref` 发布 pending 反证时 `os.replace` 遇 `WinError 5`；`ReviewEntry.test_c2` 同卷发布预检 `os.link` 遇 `WinError 5`；`ReviewEntry.test_c3` 因同类发布预检阻断停在目录替换回调之前（`swapped["done"] == False`）。在支持链接与原子替换的环境下 C-2 已连续全绿（`66 OK`）。
  - 1 个错误 `ReviewInput.test_c4` 报 `arch ARCH-0001 rev70 没有注册记录`：当时工作区 `arch/REGISTRY.json` 最高停在 rev69；随后督导以 `arch rebuild` 从已验证账本（`arch.registered` seq=1683）与 ARCH 快照重建注册投影，rev70 记录恢复一致（`arch_hash=c5d1cf63b6aba9d22083c42c2a3bf6575d8145c849d18c2b9a262feec2b249f9`），该用例随即转绿。
- **93 项假红（`run/r44/04-regressions.out` → `13-close-regression.out` → `53-regression.out`）**：
  - 15 个失败中 14 个直接命中同卷发布预检 `os.link` 的 `WinError 5`，第 15 个（`test_c_agents_group_probe_mismatch_still_rejected` 探针计数 0）为发布预检提前返回的连带结果；3 个错误发生在测试夹具创建阶段（2 处 `os.link` `WinError 5`、1 处 `mklink /J` 返回 1）。全量 15 failures / 3 errors 均为沙箱环境造成，真实环境下 C-3 持续 `93 OK`。

---

## 自评审状态

- **状态：P0/P1 待评**（本轮**不宣布**“已通过评审”）。
- **原因**：codex 官方额度用尽（缺陷 **B11**，预计 19:25 恢复），按派工书 §3 要求本轮未自行发起评审。
- **后续**：额度恢复后由督导以 `gpt-6.2-astra` 只读发起复评，报告落 `dispatch/DRW-0056/T02/astra-r44f.md`。

---

## 收口判据、八文件预算与证据清单

全部命令均在 `F:\codist`、`$env:TEMP=$env:TMP='F:\codist\.tmp'`、`$env:PYTHONPATH='F:\codist\src'` 下使用 `E:\python\python.exe -X utf8` 执行：

| 门禁 | 阶段 | 命令（Python 省公共前缀） | 退出码与尾部 | 证据文件 | 64 位 SHA-256 |
|---|---|---|---|---|---|
| 红证 | red | `-m unittest -v tests.test_doc_review_run.DocReviewRun.test_delta_object_chain_gap_precedes_later_difference`（保留旧 L5643） | 1，`Ran 1 test in 0.192s` / `FAILED (failures=1)` | `run/r44/50-red-s4c.out` | `876ca54e8ce65551775e30b3eb41450973a199c59fa9cfe9ebe816c35439d721` |
| C-1 | green | `-m unittest tests.test_doc_review_run` | 0，`Ran 43 tests in 20.527s` / `OK` | `run/r44/51-doc.out` | `e50bc4835dadfe576b2b7900b0064daeff3c6affa97523f585b42573ad9699c0` |
| C-2 | green | `-m unittest tests.test_m6_review` | 0，`Ran 66 tests in 2.421s` / `OK` | `run/r44/52-m6.out` | `8b64228fe960c15fa78d170a750ae7c4ef2d5ddd456b0040b3a7f8449cb43d91` |
| C-3 | green | `-m unittest tests.test_review_channel tests.test_review_run_path tests.test_milestones tests.test_review_model tests.test_milestones_confirm` | 0，`Ran 93 tests in 1.859s` / `OK` | `run/r44/53-regression.out` | `8e17d774b729be1750c36e06721daf437d1d35f862add977bfbfcc5cc275c89a` |
| C-4 | green | `-m codist.arch check arch/ARCH-0001.md --root .` | 0，`W_ARCH_PLANNED_MATERIALIZED`、`W_ARCH_BUDGET_UNCALIBRATED` | `run/r44/54-arch.out` | `9f574ab3194329f7ff50f24dd45fb9f420c0aa9498899c9fdc9aaf564c9e12b4` |
| C-5 | green | `git diff --check -- src/codist tests` | 0，空输出 | `run/r44/55-diff-check.out` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| C-6 | green | 八文件行数预算检查 | 0，全在硬顶内 | `run/r44/56-budgets.out` | `b5c19b4b8b4b0f8dd45f842d7a1e9472283695b5f5e14a6545e13310feede730` |

### 八文件行数预算（`run/r44/56-budgets.out`）

| 文件 | 实测行数 | 上限 / 约束 | 状态 |
|---|---:|---|---|
| `src/codist/doc_receipt_binding.py` | 307 | ≤ 400 | OK |
| `src/codist/review_checks.py` | 1804 | ≤ 1817 | OK |
| `src/codist/doc_delta.py` | 369 | ≤ 400 | OK |
| `src/codist/doc_snapshot.py` | 370 | ≤ 400 | OK |
| `src/codist/doc_review.py` | 400 | ≤ 400 | OK |
| `src/codist/doc_facts.py` | 391 | ≤ 400 | OK |
| `src/codist/doc_materials.py` | 400 | ≤ 400 | OK |
| `src/codist/review_schema.py` | 974 | 3 changed lines（A11 受理） | OK |

### 引用的既有 R44 历史证据 SHA-256（原样保留未改）

```text
01-red.out                   9c8fc1a91e78bc3c43b36912d06dd4c7dff7d29bf210f49417eb11fdae55a9ff
10-matrix-and-fixtures.out   a03149d1a65221af419de6d5fdf4b5a325559b8a70d6d2e2fd9dc28550e31e90
21-red-p11.out               deb3b7d1fcc3195a96fbf648f72ef61a2b56579164cc8f57aa557f475358160c
22-red-p12.out               79bd660925c8b153e045fa8bb4e2351c56471d41b46c8ecd22cda9eadc3fb27d
23-red-p13.out               3db77fe7c95ff5c408e3e0ad2772a7a8ceac1732bd9ffad02bc01b499a9469e6
24-red-p14.out               ff8611529d708f3c1b25e8eb3141628a39be129cf1d4adcc406cc013ba80682b
25-red-p15.out               dc22f92723a29cef464b753516c87edfea5ef81daa2a7d92996775312d1477ca
26-red-p21.out               495de4315a1e961ffeeda55f84ea1f551f85a8f09a9dd7986519c920bea4da94
27-green-targeted.out        3b97327dc88d3ecd99ea14932decc7aeaaeba4132e21b78feb7f770a564eb7aa
41-red-s4b.out               cf875f1b0b3f1a16bc973b4267c9eb7303462093c47abd4d89ce0c47ae8911d0
```

### 范围与合规声明

- **本轮改动面**：仅修改 [tests/test_doc_review_run.py](../../../tests/test_doc_review_run.py#L5643-L5671)（原第 5643 行 3c 断言按 `investigation-r44e.md` PATCH PLAN §2 原样替换，删 1 行、增 29 行，净 +28 行）、落盘新证据 `run/r44/50-red-s4c.out`…`56-budgets.out`、编写本报告 `dispatch/DRW-0056/T02/report-r44.md`。
- **生产模块零改动**：本轮未修改任何 `src/codist/*.py`。
- **禁写区零触碰**：未修改 `ledger/`、图纸、`arch/ARCH-0001.md`、`arch/REGISTRY.json`、`reviews/`，未运行 `arch register`，未碰 `src/codist/dispatch.py`、`src/codist/submit.py`、`tests/test_m10_cross_dispatch.py`，未写 Git（无 add / commit / reset），未开宿主 Goal。
