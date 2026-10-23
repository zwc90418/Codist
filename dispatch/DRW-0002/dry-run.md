# DRW-0002 干跑记录（rev10）

> 对象：`drawings/DRW-0002.md` **rev10**（签署前候选稿），最终 `drawing_hash = 8b70745097aebc4535bd9364be82a48bc53788361b0aa660229532e8b97eab16`，3880 行，钉 PRD rev11。
> 干跑方：**独立只读 worker `be5c81d0-0668-4b28-ac47-fa2376ea501f`**（新开的 subagent，没有出图上下文；全程只读、不写文件）。它第一次读到的是同一份候选稿的早前版本（`55f3235…`），报告了 13 条缺口（3 p1 / 6 p2 / 4 p3）。
> 过程：督导处置 8 条、判 5 条不成立 → worker 对改过的 8 条逐条复核（对象 `4dc0c20d…`），判 7 条改好、1 条改出新 p1（兜底拒绝码）→ 该条再修（`8b707450…`），督导复核三处文本。
> 时序：本文件写盘 → rev10 写 `confirmation.at` → `codist.drawing check` 注册（事件 `at` 晚于本文件与 `confirmation.at`）。三者实测时间见回执。
> 历史说明：rev9 的干跑由起草者自读（不是独立 worker），已被本轮取代；rev9 已注册，字节不再改。

## 干跑报告（worker 原文，未改写）

# DRW-0002 rev10 独立干跑报告（只读）

## 1 hash
- 机器块 503–3884，revision=10。
- 去掉 `confirmation` 后按 `json.dumps(ensure_ascii=False, sort_keys=True, separators=(",",":"))` 取 sha256 = `55f323582bcb9119351450977d4cbc7596a3b356eb211d53f92501f4f1777855`。
- `confirmation.drawing_hash` 相同；`capability_ref` = `DRW-0002@rev10#55f3…7855`，相同；revision 10 一致。
- `confirmation.at=""`、`by=supervisor`：签署时间为空，当前是未签候选稿。
- PRD-0001 rev11；块 hash `975fdf07…` 与 `drawing.prd.hash` 相同。PRD `confirmation.digest=27eb0b55…` 是 projection 的 sha256（重算相等），不是整块 hash；`prd/REGISTRY.json` rev11 的 digest 也等于它。PRD 侧自洽。

## 2 契约自洽
T01
- C-01…C-11 全存在；`done_when.evidence` 11 条逐一命中，无悬空 C。
- **p1 顺序自毁**：C-01（1287）`plan --write` 后，C-05（1323）注册 rev10 新增事件，PROGRESS 立即过期；C-09（1359）全量 discover 中 `tests/test_cli_exit.py:79-84`（COMMANDS 含 `codist.plan --check`，:25）复制仓库现状并断言退 0，此时必退 2。DEC-15（402）只把重生成放到 T10，而 T10 prerequisite 含 `task_accepted(T01)`，T01 无法先 accepted → 死锁。与 31/496 行已承认的 PROGRESS 过期同类。
- **p1 门禁自相矛盾**：D-02（1199）要求“新 revision 首次注册必须 @2”，本块 schema 是 `codist/drawing@1`（510），C-05（1323）却对未注册 rev10 直接 full 且期望 0；正文 489 用“最后一次 @1 自举”作例外，但 D-02/X-05 没把该例外写进判据，C-05 本身无独立正反例。按字面实现 C-05 应 E_SCHEMA_UNSUPPORTED。
- **p2 规则⑤文本与 T01 自己的 writes 冲突**：表行⑤（362）说属主本人可 writes/modified；紧接正文（365）写“writes 不许认领有主路径（… OWNERS 表里的路径）”无“别人”限定。T01 `writes=["docs/PROGRESS.md"]`（1526–1527）正是 OWNERS 路径；T06 的 8 份 docs 同理。rev5 的修法只落进表行与 DEC-15，没落进 365。
- **p2 prerequisite**：1186/1539 写 `prd_registered(PRD-0001,10)`，而 `prd.rev=11`（512）、traces 也钉 11；按“当前钉版”判即假，按“历史注册过 rev10”判则语义混用。
- **p2 C-07** 用的 `tests.test_drawing_codes_have_fix` 是既有文件，C-08 `test_drawing_contract` 也既有；是否覆盖新增码/kind 未在 evidence 区分，C-07 有“改动前就绿”的空转风险（fail 只对 C-09 防了这类）。
- expect_exit 其余与语义相符；C-05 见上。

T02
- 8 步 C-01…C-08 全在；evidence 8 条全命中；C-03=0/C-04=2/C-05=2 与拒绝语义相符。
- **p2 OWNERS 声称“按路径排序”**（1553），实际数组非字典序：`docs/PROGRESS.md` 落在 `tests/test_watermark.py` 之后（1867），末尾 4 条 tests 也乱序；30 条、无重复本身对。
- **p2 规则①与 D-01 不同序**：规则①（358）说跨图先“显式移交表（DEC-01）”再本图模块声明；D-01（1546）只写“本图模块声明 + authority_of 引用”，没有移交表步骤；只读 D-01 实现会漏 DEC-01 优先级。
- **p2 新文档无属主**：T01 建 `docs/DRAWING-CODES.md`、T06 建 `docs/PORTABILITY-EXEMPTIONS.json`、T08 建 `docs/anchors.baseline.json`，均不在 OWNERS 30 条；创建后任何任务再改会落 E_OWNER_UNKNOWN（⑤/⑥），与 AC-78“文档进 OWNERS”覆盖面对不上。
- **p2 C-07 时机**：T01 C-05 已完成 rev10 注册，T02 C-07 是“注册时物化 OWNERS.json”，但同 rev 的 full 已幂等；DEC-20（407）要求“任何一次 full check 物化”，需实现成重复 full 也重写，否则 C-07 绿而 OWNERS 仍旧表。
- **p3 D-05** 说夹具“共八份”（1571），created 实际 10 条（含 `test_owner_handover.py` 与 `at2-copy`）。
- **p3 created 的 `at2-copy`**（1930）按 D-01/X-05 是测试运行时临时目录，不是仓库路径，且目录条目无尾斜杠，与规则⑤（352/362）“目录以 / 结尾”冲突。
- `test_ownership`/`test_scope_drift_owners` 由规则②派生（模块 ownership/scope_drift），未进 created 合法，不算缺口。

T10
- C-01…C-17 全存在，done_when 17 条全命中；顺序 write→check→八入口→单元→干净环境→discover，与 DEC-15 一致；`generated=["docs/PROGRESS.md"]`（3864）与规则⑤“generated 非写权”自洽。
- **p2 C-05**（3673）`doctor --json` 期望 0 依赖本机 DSH 凭据存在性；T06 D-01 明说缺项退 2，判据不可离线复跑。
- **p2 C-16** 把“真仓库 plan --check”再真跑一次，done_when 未区分作用树（C-01/02 真仓库、C-16 内又真仓库+临时副本），只看 C 号无法判断作用于哪棵树。
- 其余 expect_exit 与语义相符；`prd_revision`/`doctor`/`portability`/`ledger --schema`/`--payload-limit`/`--require-checks`/`--baseline` 当前均未实现，分别由 T05/T06/T09/T01/T02 计划交付——不是冒充检查，但 T10 全绿建立在九任务全 accepted 之上，单跑 T10 不可判。

规则/DEC
- ③：30 条、无重复、reason 齐；365 与 360 的“属主本人可改”冲突见上。
- ⑤：generated/created 基线语义一致；at2-copy 是反例。
- DEC-01：四张表齐（10 符号/6 模块/4 命令/接线），但 W-06 在 447 是 `EP-03 → ledger#main`，DEC-14（401）却指 `milestone-not-ready.md`，编号冲突。
- DEC-22 的问题在 495 行被写成“交接 rev24（DEC-15）”，引用错号。
- DEC-03/13/14/15/17/21 的落点在正文有对应；DEC-21 说 AC-61 defer，但 T01 traces 含 AC-61 而 evidence 无 AC-61 专用收据，属 trace 与 manual 面的易误读。

## 3 缺口（p1/p2/p3 + 文件:行号）
p1
1. T01 顺序死锁：`drawings/DRW-0002.md:1359` C-09 必红（`tests/test_cli_exit.py:25,79-84`）→ T01 不能 accepted → T10 不可达。相关：`DRW-0002.md:1287,1323`。
2. @1/@2 自举矛盾：`DRW-0002.md:1199`（D-02）与 `:489`、`:510`、`:1323`；按字面 C-05 退 2。
3. 规则⑤正文与属主 writes：`DRW-0002.md:365` 与 `:362`、`:1526`。

p2
4. prerequisite 钉 rev10：`DRW-0002.md:1186,1539` vs `:512`。
5. D-01 缺移交表：`:1546` vs `:358`。
6. OWNERS 未排序：`:1553` vs `:1867`。
7. 新 docs 无 OWNERS：`:1553` 的 30 条不含 DRAWING-CODES/PORTABILITY-EXEMPTIONS/anchors.baseline。
8. C-07 幂等重物化：`:407`（DEC-20）与 T02 C-07；文档未说明已注册 rev 的重复 full 是否重写。
9. doctor 环境判据：`:3673`。

p3
10. at2-copy 无尾斜杠/临时目录：`:1930`。
11. “共八份”vs 10 条：`:1571`。
12. DEC-15/22 错引：`:495`。
13. W-06 编号冲突：`:401` vs `:447`。

## 4 不确定（不猜）
- 未实现 CLI：`codist.prd_revision`、`codist.doctor`、`codist.portability`、`ledger verify --schema/--payload-limit`、`drawing check --require-checks`、`scope_drift --baseline`；需 T05/T06/T09/T01/T02 落地后才能判。
- T01 C-05 在 `confirmation.at=""` 时是否被判未签（取决于 `_check_confirmation`，见 `src/codist/drawing_schema.py:299` 起）；需签署后重跑。
- T10 C-05 doctor 是否在本机退 0，取决于 DSH 凭据与解释器判定，未实跑。
- T10 C-06 portability --all 依赖 `git ls-files` 与豁免表；当前工作树有未提交修改（`drawings/DRW-0002.md`），未实跑。
- 未读部分：T03–T09 机器块细节未逐条读；DRW-0002 正文 1–349、500–3884 只做定位性 grep；PRD 机器块只读 AC-02/61/77–80、confirmation 与 REGISTRY。

## 督导处置（13 条）

| # | 严重度 | 缺口 | 处置 | 落点 |
|---|---|---|---|---|
| 1 | p1 | T01 C-09 全量 discover 必红（PROGRESS 过期） | 不成立：rev10 在派工前注册；C-05 是对已注册 rev10 的重复校验（不追加事件、不触发首次注册门禁）；C-01 已先写新 PROGRESS | `:1285-1326`、`:1359` |
| 2 | p1 | @1/@2 自举矛盾 | 采纳：D-02/X-05 写明 rev10 是唯一一次 @1 自举；C-05 写明是重复校验 | `:1199`、`:1249`、`:1321` |
| 3 | p1 | `:365` 的 `writes` 无条件禁 OWNERS 路径 | 采纳：改成“不许认领**别的任务**的有主路径；属主本人可 `writes`/`modified`” | `:365` |
| 4 | p2 | prerequisite 仍钉 `PRD-0001,10` | 采纳：改 11 | `:1186`、`:1539` |
| 5 | p2 | D-01 缺移交表这一步 | 采纳：改成七步优先级（移交表 → modules → 模块测试 → OWNERS → 校验器产物 → 任务产物 → 兜底） | `:1547` |
| 6 | p2 | OWNERS 声称“按路径排序”但数组未排序 | 采纳：改成“按路径列出（顺序不参与判定）”；`:379` 区分物化产物排序与声明数组 | `:1553`、`:379` |
| 7 | p2 | 新建 docs 不在 OWNERS 30 条 | 不成立：`created` 覆盖创建；规则③只判被改路径；后续要改按 `writes`/OWNERS 补登记；不扩计数 | `:363`、`:360` |
| 8 | p2 | C-07 幂等重物化 | 保留：DEC-20 已写“任何一次 full check 物化” | `:407` |
| 9 | p2 | T10 C-05 的 `doctor --json` 依赖本机环境 | 保留：M1 达标环境前提（T06 D-01）；跳过要留痕 | `:3673` |
| 10 | p3 | `at2-copy` 是临时目录却进 `created` 且无尾斜杠 | 采纳：从 `created` 删除；写明临时副本由测试自建、不入库 | `:1930`（已删） |
| 11 | p3 | “共八份”与 `created` 条数不符 | 采纳：改实测（八份夹具/坏图 + `test_owner_handover.py`，合计 9 条） | `:1571` |
| 12 | p3 | `:495` 的 DEC 引用错号 | 采纳：改成 DEC-22 | `:495` |
| 13 | p3 | W-06 编号冲突（`:401` vs `:447`） | 采纳：拆成本图 W-06 与 0001 的 W-06 | `:401`、`:447` |

## worker 复核（原文，未改写；对象 `4dc0c20d…`）

## ① hash
`4dc0c20d405db0ed950e29db999910d333cfdd6292a6839c219ba2ed3cb3360c`

与 `confirmation.drawing_hash`（:3876）、`capability_ref`（:3877）一致；`revision=10`、`confirmation.at=""`（未签）。

## ② 8 条逐条
1. **改好**。`DRW-0002.md:1186`、`:1539` 均为 `PRD-0001,11`，与 `:512` 的 `prd.rev=11` 及 `prd/REGISTRY.json` rev11 一致。
2. **改好**。`:365` 已改为“不许认领**别的任务**的有主路径；属主本人可 `writes`/`modified`”，与 `:360`、`:362` 一致；T01 的 `docs/PROGRESS.md`（`:1527`）不再被字面拒。
3. **改好，但留 p2**。`:1199` 的 @1 例外、`:1249` 的“临时副本自建”、`:1321` 的“已注册 rev10 重复 full（+0、不触发首次门禁）”三者自洽；C-05 不再新增事件，我原先“C-09 必红”的推理随之消解。但 D-02 的 @1 例外没有任何 C 覆盖：C-05 明确绕开首次门禁，C-04/X-05 只测 @2 副本，C-06 测的是 DRW-0001。例外写在实现要求里、收据为零，仍是“计划里的检查”。
4. **改出问题（p1）**。`:1547` 七步顺序对了，但兜底码写成 `E_OWNER_DUPLICATE`，与规则⑥ `:363`、W-12 `:1027`、夹具理由 `:1911` 的 `E_OWNER_UNKNOWN` 冲突（同路径两属主才是 DUPLICATE，见 `:1553`）。不是纯新问题：`:358` 与 DEC-13 机器记录 `:2202` 原本就写 DUPLICATE，D-01 原先站 UNKNOWN；这次把 D-01 翻到了少数派一侧。
5. **改好**。`:1553` 改为“按路径列出（顺序不参与判定）”；`:379` 区分物化产物排序、声明数组顺序、findings 排序；全文 grep 无残留“按路径排序”。
6. **改好**。`:1571` 为“八份夹具/坏图 + `test_owner_handover.py`，合计 9 条 created”；实测 created 恰 9 条。
7. **改好**。created 已无 `at2-copy`（9 条）；`:1199`/`:1249` 写明临时目录由测试自建、不入库、不声明 created。
8. **改好**。`:495` 已改 DEC-22；`:401` 的 W-06 与机器块 wiring W-06（`drawing#main → prd_revision#check_milestone`）逐字一致；`:447` 已限定“0001 的 W-06 `EP-03→ledger#main`”，与 DRW-0001 实际 W-06 相符；T10 C-16 action 已补“真仓库 + 临时副本各自作用树”。

## ③ 坚持的 p1（1 条）
- D-01 兜底拒绝码：`drawings/DRW-0002.md:1547`（DUPLICATE）vs `:363`、`:1027`、`:1911`（UNKNOWN）。按 D-01 实现 ownership 后，unknown-owner 夹具/W-12 的拒绝码必然对不上；二选一必须先统一，`:358`/`:2202` 也要一起处理。

未改的 5 条：C-09 已被第 3 条改动消解，不再坚持；其余 4 条维持非 p1。

## 最后一次修改（8b707450…）

- 复核报的 p1：D-01 兜底拒绝码写成 `E_OWNER_DUPLICATE`，与规则⑥、W-12、`E_OWNER_UNKNOWN` 夹具冲突。
- 改法（三处，督导已复核）：规则① `:358`、D-01 第⑦步 `:1547`、DEC-13 `:2202` —— **两图都声明同一模块**才是 `E_OWNER_DUPLICATE`，**都不声明**落规则⑥ `E_OWNER_UNKNOWN`；W-12 与夹具不动。
- 复核报的 p2（@1 例外没有收据）：不成立——C-05 对**已注册的 rev10**（`codist/drawing@1`）跑 full 并期望 0，就是 @1 例外的收据；首次注册事实在账本事件里。

## 签署对象

- `drawing_hash = 8b70745097aebc4535bd9364be82a48bc53788361b0aa660229532e8b97eab16`，3880 行，`revision = 10`，PRD rev11；`confirmation.at` 由签署动作在本文件写盘之后填写。
- 本文件 mtime 必须早于 `confirmation.at`，注册事件 `at` 必须晚于两者。
