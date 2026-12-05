# DRW-0056/T02 修复 R33：按模块图重切（doc_facts）+ 把不变量变成红灯

先读这四份：

1. `dispatch/M10/investigation-0056-structural-result.md`（本轮蓝图，**逐条照做**）
2. `dispatch/DRW-0056/T02/astra-r32.md`（5 P1 + 5 P2 + 1 P3，带 file:line）
3. `dispatch/DRW-0056/T02/report-r32.md`（R32 自述，§6 的结构偏差就是本轮要修的）
4. `drawings/DRW-0056.md` rev3 机器块（写集与上限，`drawing_hash=1472479f…`）

调查的判定是 `rewrite-module-map`：**不是再补几个调用点，而是把「取数权」和「判定权」分开**，并且先写会让 R32 现有代码变红的测试。

## 写集与上限

| 文件 | 上限 | 现状 |
|---|---|---|
| `src/codist/doc_facts.py`（**新建**） | ≤400（目标 340–390） | 0 |
| `src/codist/doc_snapshot.py` | ≤400（目标 360–395） | 400 |
| `src/codist/doc_delta.py` | ≤400（目标 350–395） | 392 |
| `src/codist/doc_review.py` | ≤400（目标 365–395） | 364 |
| `src/codist/review_checks.py` | ≤1460（硬顶 1817） | 1549 |
| `src/codist/review_store.py` | **≤1202**（锚 1293） | 1219 |
| `src/codist/review_model.py` | ≤616（净增 ≤0） | 607 |
| `src/codist/milestones.py` | ≤948（目标 860–900，净减） | 948 |
| `tests/test_doc_review_run.py` | — | 6029 |
| `dispatch/DRW-0056/T02/**` | — | — |

不改图纸/账本/ARCH/`reviews/`；不 commit；不自发评审；不碰 `DRW-0058`、`DRW-0059` 的未提交改动。**禁止压行**：新模块不得有语句分号、不得把多语句挤一行；验收会数分号。

## 顺序（必须按这个顺序，不许跳步）

### 第 1 步：先落红灯（在现有测试文件里新增）

- `test_document_fact_boundaries`：AST 规则（见下）在 R32 代码上必须命中 `review_checks.py:490/557/1533` 一类位置。
- `test_operation_reads_with_provisional_history`：从真实入口统计材料读次 + 账本核验读次。
- `test_axes_and_registry_share_operation_view`、`test_verified_machine_facts_on_all_entries`、`test_merged_prior_outcomes_are_cached`、`test_snapshot_outcomes_and_binding_order`、`test_document_module_budgets_and_diagnostics`：行为红灯，先失败并保存输出到 `dispatch/DRW-0056/T02/evidence-r33-red.txt`。
- 另加两条 R34 风险红灯（现在就要红）：① 先无 SHA 加载归档、再传「正确 SHA + 错误 path」→ 不得把缓存升成 `raw_trusted=True`；② `verify_document_receipt` 独立重放入口不得在读 `.raw` 前才比对 exec 材料清单。

### 第 2 步：按模块图重切

- `doc_snapshot`：唯一物理读点 + 注册表/事件视图的单次解析 + 三态（`Ok / Missing / IoFault`）+ 每版节点结果（成功/缺件/错误）无条件记忆。删除任何返回 `bytes | None` 的便捷出口。
- `doc_facts`（新）：PRD 遗漏与影响面、ARCH 候选、里程碑 `to_state`、scope/pins、历史截点的跨图 pin、计划投影。**零 I/O**：只收已验块、已验事件视图、覆盖判定、计划首读结果。
- `doc_delta`：区间索引、同版声明**纯归并**、逐跳比较、三态分流。**零 I/O**：无 `Path`、无会话、无 `Ledger`；历史注册事实、正文与 pin map 全部由外层传入。
- `review_checks`：门禁 + 公开入口 + 前驱核验顺序 + 生成/重放编排；文档评审路径只调会话。
- `doc_review`：分片计划、题面、执行、判答、收据；不读仓库材料。
- 依赖方向：`review_checks → {doc_facts, doc_delta, doc_snapshot, doc_review}`；`doc_delta/doc_facts` 不导入 `milestones`/`review_record_gate`/`review_checks`；`doc_snapshot` 不得只剩「只给 `doc_delta` 用」的导出。

调查给的四个签名接缝照做（内部签名可换，公开入口保持兼容）：`session.verified_snapshot(...)`；`prd_delta_impact(verified_inputs, …)` / `candidate_axes_from_facts(...)`；`historical_cross_pins(events, registered_versions, …)` / `hop_objects_status(left_node, right_node, …)`；`verify_node(merged_claim, operation, replay)` + `prove_hops(nodes, evidence)`。

### 第 3 步：十一条修复

| 项 | 动作 |
|---|---|
| P1-1 | 事实函数只消费已验视图；ARCH 必须核注册内容哈希；计划用首读状态选分支；`_latest_drawings` 无会话调用也要核 |
| P1-2 | **删除 `upstream_excerpts` 的验证提前返回**；有 `root` 就逐件核整件字节；前驱在读 `.raw` 前先核宿主 SHA、三方身份、`upstream_materials` 形状、pin 与报告映射 |
| P1-4 | 归并放在输入归一化层：先验 `prior_chain` 全表键与节点身份，再合并单侧字段、拒双侧矛盾，每版只验一次并记忆（含缺件/错误） |
| P1-9 | 三态穷尽消费；`FileNotFoundError` 与 reader 缺键→`Missing`；目录/权限→阻断；禁止先 `is_file()` 再读 |
| P1-10 | 一次操作一份注册表、一份已验事件视图、一份计划；宿主 reader 也走该操作；独立来源同名路径先核来源绑定 |
| P2-5 | 冻结计划严格解码：片号/预算/行号/字节边界/`pair_shard` 值都核整数类型与范围，`True`/`1.0` 传输前拒 |
| P2-7 | 首读与命中共用「取基础快照→核全部 binding→建受信索引」；绑定失败不升级、不污染缓存 |
| P2-12 | 错版 exec 夹具改成「合法 baseline 报告 + 合法 receipt/mode，只换另一版真实 exec 与其真实宿主摘要」，断言 finding 路径、`.raw` 零读、零派发 |
| P2-13 | 合并 `review_store` 重复注册表读取与核验，收回 **≤1202**；新模块按正常排版展开；不靠分号 |
| P2-14 | 切断三条指向 `milestones` 的评审依赖（含局部 import），证明端去掉读账本；用 AST 对含局部 import 的生产图查强连通分量 |
| P3-6 | 坏 JSON 诊断用旧 `read_text` 的换行视图生成，锁定完整 `StoreError.detail`（`line 2 column 1`） |

### 第 4 步：机械规则（写进测试，能一次打红 R32 的五类漏洞）

1. **事实层（P1-1）**：`doc_facts`/`doc_delta` 整模块禁止 `open/read_*/exists/is_file/glob`、禁止 `Ledger`、禁止接收 `root`/裸 reader；可达函数从 `document_receipt_inputs`、`arch_candidates` 两个入口追。
2. **材料层（P1-2）**：重放只能有一个核验出口；禁止 `if up_snaps` 控制是否比对；`.raw` 读取只接受「元数据核验通过后构造的凭据」。
3. **归并层（P1-4）**：原始 `prior_chain` 只许入站归并器枚举；节点缓存只有一个写者。
4. **I/O 层（P1-9）**：删除 `bytes | None` 出口；禁止对读结果取 `[1]`、禁止丢弃错误态、禁止 `except OSError` 返回缺件。
5. **操作层（P1-10）**：只有操作工厂能建会话；注册表按规范路径缓存；每版节点结果无条件记忆。

规则不要全仓搜 `exists()` 就判错：测试夹具与账本自身防护合法；只对可达函数与两个整模块判。

## 已知边界（不要当缺陷去修）

- **账本读次**：账本 seq 1664/1665 两条 `arch.module.provisional` 会让 `verified_events()` 每次读 ARCH 快照两次（`ratchet_inputs` 不在写集）。测试必须**如实统计并归因**：评审材料读次严格 1；账本完整性读次单列（当前 2），并断言这些读全部来自 `verified_events` 而非 T02 代码。不要为了变绿去改 `ratchet_inputs` 或从计数器里删掉 ARCH。
- **ARCH 登记**：`doc_facts/doc_snapshot/doc_delta` 尚未进 ARCH（rev69），且 ARCH 升版被 `DRW-0058/T03` 的在途代码挡住；`arch check` 预期红，不计入本轮。不要改 `arch/**`。
- **legacy 双轨**：R32 已删，不许加回。

## 验收

```
$env:PYTHONPATH='src'; E:\python\python.exe -X utf8 -m unittest tests.test_doc_review_run -v
$env:PYTHONPATH='src'; E:\python\python.exe -X utf8 -m unittest tests.test_review_channel tests.test_review_run_path tests.test_milestones tests.test_review_model tests.test_milestones_confirm tests.test_m6_review
git diff --check
```

报告 `report-r33.md`：红灯清单（第 1 步的失败输出）、结构前后行数、11 项逐条证据（file:line + 对应测试）、账本读次归因、剩余风险。被合同卡住就写 `blocked-r33.md` 并点名文件与上限，不许压行凑数。
