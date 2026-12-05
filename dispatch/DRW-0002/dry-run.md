# DRW-0002 干跑记录（rev14）

> 对象：`drawings/DRW-0002.md` **rev14**（签署前候选稿），最终 `drawing_hash = 953991a67afbe233a59d71fc13601a82f07255663434110d73bc982c7fba8c12`，3974 行，钉 PRD rev11。
> 干跑方：独立只读 worker `be5c81d0-0668-4b28-ac47-fa2376ea501f`（无出图上下文；全程只读）。首轮读 rev10 候选、报 13 条；督导处置后逐轮复核到 rev14，本记录保留**报告原文 + 13 条处置 + 八轮复核原文 + 评审 delta 确认原文**。
> 时序：本文件写盘 → rev14 写 `confirmation.at` → `codist.drawing check` 注册（事件 `at` 晚于两者）。
> 历史：rev9 的干跑由起草者自读（非独立 worker），已被 rev10 起的独立干跑取代；rev10–rev13 的干跑记录在 git 历史里。

## 一、干跑报告（worker 原文，未改写）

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

## 二、督导处置（13 条）

| # | 严重度 | 缺口 | 处置 | 落点 |
|---|---|---|---|---|
| 1 | p1 | T01 C-09 全量 discover 必红 | 不成立：rev10 派工前注册；C-05 是重复校验；C-01 已先写 PROGRESS | rev10 `:1285-1326` |
| 2 | p1 | @1/@2 自举矛盾 | 采纳；三版迭代：固定对象 → 事件窗 → **账本事实门禁**（终稿） | `:1220`、`:402`、`:2158` |
| 3 | p1 | `:365` 的 `writes` 无条件禁 OWNERS 路径 | 采纳：本人可写**仅限 OWNERS 表路径**；`src/**` 与模块测试本人也不许 | `:365`、`:371` |
| 4 | p2 | prerequisite 仍钉 `PRD-0001,10` | 采纳：改 11 | `:1186`、`:1539` |
| 5 | p2 | D-01 缺移交表这一步 | 采纳：①…⑦ 命中即止 | `:1562` |
| 6 | p2 | OWNERS 声称“按路径排序”但数组未排序 | 采纳：措辞改为“按路径列出，顺序不参与判定” | `:1553`、`:379` |
| 7 | p2 | 新建 docs 不在 OWNERS | 采纳：三份文档按创建任务进 OWNERS（30→33） | `:1553` |
| 8 | p2 | C-07 幂等重物化 | 保留 DEC-20（任何 full check 物化） | `:407` |
| 9 | p2 | T10 C-05 的 `doctor --json` 依赖本机环境 | 采纳：doctor 全改离线 `tests.test_doctor`（期望 0） | `:507`、`:2857`、`:3752` |
| 10 | p3 | `at2-copy` 是临时目录却进 `created` | 采纳：删除；临时副本由测试自建 | rev10 `:1930`（已删） |
| 11 | p3 | “共八份”与 `created` 条数不符 | 采纳：实测（八份夹具/坏图 + `test_owner_handover.py`，9 条） | `:1571` |
| 12 | p3 | `:495` DEC 引用错号 | 采纳：DEC-22 | `:495` |
| 13 | p3 | W-06 编号冲突 | 采纳：拆成本图 W-06 与 0001 的 W-06；W-11/W-12 写反已改 | `:401`、`:447`、`:461` |

## 三、复核轮次（worker 原文，未改写）

### 轮 1（`4dc0c20d…`）：8 条处置后复核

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

### 轮 2（`d7263690…`）：rev11 首版复核

## ① hash
`d7263690aff17712e5bc8ad27a0169e9aad61f23b980f5214ec7091dfda235c7`，与 `confirmation.drawing_hash` 及 `capability_ref`（`DRW-0002@rev11#d726…`）一致；`revision=11`、`at=""`。

## ② 12 条
1. **没改好（p1）**。D-03（:1219）与机器 DEC-03（:2157）写了固定对象，但正文 DEC-03（:401）、DEC-14（:412）仍是 `DRW-0002@rev<本块 revision>#<drawing_hash>`；机器 DEC-14（:2245）仍是“只认 DRW-0002@本块 revision 的 capability_ref”。对当前块展开就是 `DRW-0002@rev11#d726…`，与当前 capability_ref 相同——评审那条“豁免仍匹配当前/后续 rev”没修掉。且全文无 `8b707450` 字面，D-03/DEC-03 只写“其 drawing_hash/其 capability_ref”，固定对象未钉成常量。
2. **改好，一处措辞错**。:371/:373/:376 与 T02 D-04（:1579）已把本人 writes 限定在 OWNERS 表；但 :371 把 `src/**` 归到“规则②③”，实际是规则①的 `path_prefix`。
3. **改好**。:461/:462 的 0001 W-11/W-12 与 0001 实际 W-11=EP-05→`scope_drift#check`、W-12=EP-06→`dsh_bridge#main` 一致；0002 机器 W-11/W-12（:1024/:1038）未被混用；W-22 “与 W-12 同源”（:1181）在 0002 语境下仍成立。
4. **没改好（结构）**。:1561 七步里 ① 与 ⑦ 都写“先按 DEC-01 移交表”，⑦ 读不通；规则①（:369）与 DEC-13（:2237）已统一 UNKNOWN/DUPLICATE，但 D-01 明显是两次编辑拼在一起。
5. **改好**。OWNERS 33 条（:1567），三份新文档都在 owners 数组：DRAWING-CODES→T01、PORTABILITY-EXEMPTIONS→T06、anchors.baseline→T08。
6. **没改好（正文残留）**。10 张 C 表条数与机器块一致；但正文仍手写旧 C/X：:28（T02 C-07，应为 C-08）、:30（T01 C-06，应为 C-04）、:108、:160、:197、:215、:233。
7. **改好（表）/残留 fail**。:226-231 含 C-02 `sources baseline --write`，X 到 X-05，与机器 T08 6C/5X 一致；但 :233 的 fail 仍把 warning 归给 C-05（应为 C-06）。
8. **部分**。T04 X-02→C-01、T02 X-03→C-03/X-08→C-04、T01 X-07→C-08 均对；但 :160/:197 还写“C-04/C-06 用全量 discover 代替”，机器块已无；T05 的 C-07（:2667）没有对应 X（7C/6X），与“一一对应”不符。
9. **没改好（判据未定）**。:506 只说缺凭据“写 trace 文件”，没给路径/格式；T06 D-01 仍规定缺项退 2，而 C-03/C-05 期望 0。“跳过”既不是命令语义也没有收据覆盖，缺 `DSH_HOME` 时到底 0 还是 2 无法判。
10. **部分**。D-02（:1213）已写临时 root 与重签副本；X-05（:1263）仍说“已登记的 rev10 字节未被改动”，当前块是 rev11，比较对象错。
11. **没改好（版本残留）**。DEC-19 机器记录（:2285）仍“PRD rev11”，正文（:417）已是 rev12；X-05（:1263）仍 rev10；头部 :9 仍“rev10 只重签”。
12. **没改好（计数三套）**。D-02 是 33（:1567），但 DEC-04 正文（:402）与机器（:2165）仍“表 30 条”，:11 也 30，:114 仍是 27；DEC 22/T03 记录 22/符号 10/测试 51 对。

## ③ 坚持的 p1（2 条）
- **DEC-14 动态豁免未删**：:2245（机器）、:412（正文）、:401（正文 DEC-03）仍以“本块 revision”生成豁免串；当前块展开即 `DRW-0002@rev11#d726…`，与 `confirmation.capability_ref` 完全相同，自举豁免仍能匹配当前/后续 rev。
- **豁免对象与候选版本错位**：当前 `revision=11`（:521）、registry 最新只到 rev10（8b707450）。唯一 @1 自举却钉在 rev10（:1213/:1219/:2157），而 :501 说本图按 @1 注册。rev11 若走新门禁则无豁免（D-02 要求 @2）；若在 T01 前用旧校验器注册，则 rev11 是第二次 @1 自举，“唯一一次”为假。两条路都自相矛盾。

### 轮 3（`445335a6…`）：事件窗方案被否

## ① hash
`445335a67bc8fcf391f1542446501c9c8ee32e8f1218eace8b0bc7cf1899d01b`，与 `drawing_hash`/`capability_ref`（rev11）一致；`at=""`。

## 1. p1 未真消除
- **:495 仍是旧口径**：“缺检查器的唯一豁免是固定对象 rev10（DEC-03），别的图/别的 rev 一律拒”。这是规范性正文，直接与事件序门禁（无豁免）矛盾；实现者读到这里会做固定对象分支。
- :11 仍保留 `DRW-0002@rev<本块 revision>#<drawing_hash>`（rev9 历史段）和“OWNERS 30”；:401 结尾残留“串等式”。`pending_checks`、`8b707450` 已无，“唯一一次”已无（只剩 :481“最后一次”）。
- D-03（:1219）、DEC-03 正文/机器（:401/:2157）、DEC-14 正文/机器（:412/:2245）、:501 已统一为事件序，方向对；但 **`task.accepted(T01)` 不唯一**：`ledger_core.py:56` 只有类型，`:180-181` 不校验其 payload，`plan_model.py:88` 只读 `payload.task_id`。DRW-0001 与 DRW-0002 都有 T01，门禁无法判定是哪张图的 T01，按现文不可执行。

## 2. 上轮 9 条 B
- :371 改好（`src/**` 归规则①）。
- D-01（:1561）第⑦步已去重，但“①-ⓐ”是不存在的编号，仍是拼接痕迹。
- :28/:30 改好；:160/:197/:215/:233 改好；**:108 没改好**（仍写“C-04 夹具其实是 @1；C-06 把 @1 当未知版本跳过”，C-06 是 DRW-0001 full）。
- T05 7C/7X 改好（X-07→C-07）。
- :506 的 path/字段/退 2 已写清，T06 C-03（:2854）与 T10 C-05（:3726）都改为 2，自洽；但 `dispatch/M1/env-skips.jsonl` 未进任何 `created`/OWNERS，且 T10 C-05 说“与 C-03 一致”——T10 C-03 是 drawing check，期望 0。
- **X-05（:1263）没改好**：仍“已注册的 rev10 文件 sha256 前后不变”；C-05（:1335）也仍“已注册的 rev10”。当前文件是 rev11，@2 副本和比较对象都应是 rev11。
- DEC-19（:2285）改好，rev12。
- 计数 33：:114/:402/:2165 改好；**:11 仍“OWNERS 30”**。头部 :9 已改好（rev11）。

## 3. 新洞
- **p1：doctor 期望码写死 2**。:506 明确“有凭据时退 0”，但 T06 C-03（:2854）与 T10 C-05（:3726）都硬编码 `expect_exit: 2`。本机若有 DSH 凭据，doctor 退 0，两步必红；缺凭据时退 2 又只覆盖一种环境。应拆成两个确定性用例：无记录夹具→2 + skip 文件，有凭据→0。
- **p2：事件窗是全局的**。门禁只问“首次注册是否在 T01 accepted 之后”，未限定 drawing_id。T01 accepted 之前任何新图（如 DRW-0003 候选）注册都会按 @1、免六项检查。T01 之后对已注册 rev 的重复 full 仍可 0（不是首次，C-05 的 0 成立），但 C-05 文案要改成 rev11。
- **p2：`env-skips.jsonl` 是运行产物但无人声明**；`dispatch/M1/` 下新文件在规则⑤下应有 created/归属，否则复跑时归属不明。
- p3：T05 的 C-07 与 `--require-checks` 无关，T10 C-11 才是六项重申；C-10 只测事件窗两侧，没测“T01 accepted 前新图”这一边界。

替代写法（一条可判）：T01 accepted 时由督导写一条 `bootstrap.closed` 事件，payload 记 `pre_gate: [{drawing_id,revision,drawing_hash}]`（T01 accepted 前已注册的全集快照）；门禁规则改为“首次注册的 `(drawing_id,revision)` 不在该快照里 → 必须 @2 + 六项”，否则按旧规则。它不依赖跨图不唯一的 `task.accepted(T01)`，也不开全局时间窗。

### 轮 4（`90ffbad1…`）：注册表门禁

## ① hash
`90ffbad1325055816d57589f3b335cebac42d4ec59527ad40430cdfd09b01b93`，与 stored/capref 一致；`revision=11`、`at=""`。

**1) grep**
`rev<本块` 0；`事件序` 0；`唯一豁免` 0；`pending_checks` 0；`env-skips` 0；`串等式` 0；`固定对象` 只剩 :9“不再有…”与 :401“此前…被证伪”的历史句。仍有措辞残留：**:11**“自举豁免钉成字符串等式”；**:412**“T01 C-10 断言事件窗两侧”；**:9**“doctor 缺凭据的 skip 记录定死”（与 :506“不存在 env-skips/skip 分支”冲突）。

**2) 六处口径**
:9/:401/:495/:501/:1219/:2157/:2245 均为注册表门禁，一致；例外是 :412 的“事件窗”和 :11 的“字符串等式”两处旧词。

**3)** :11 已是 OWNERS 33；:401 已无“串等式”；:108 已改成“C-04 副本是 @1；C-06 是 DRW-0001 full”，改对。

**4)** D-01（:1561）第⑦步已是人话，无 `①-ⓐ`。

**5)** X-05（:1263）已是 rev11；C-05（:1335）已是“已注册的 rev11”；sha256 比较对象为 rev11。

**6)** T06 C-03（:2857）与 T10 C-05（:3729）都改为 `tests.test_doctor`、expect 0；:506 已删 env-skips/skip 分支，自洽。

**7)** C-10 的步骤 action 已改“注册表门禁”，X-09 为两条断言：registry 已有→重复放行；未登记新首次注册缺检查器→`E_CHECK_MISSING`。写对。

**唯一当前事实不成立**：`drawings/REGISTRY.json` 里 DRW-0002 最新只到 rev10（8b707450），**没有 rev11**；而 :401/:495/:501/:1219/:2157 都写“rev1…rev11 都已登记/注册表事实”。当前是未注册稿，这句话在签署前为假；只有在“签署后先注册 rev11、再交付 T01 门禁”的顺序下才成立，正文没写这个顺序。若 T01 的新门禁先落地，rev11 就是未登记的首次注册，@1 块会被拒。

另：T10 C-03 的 action 仍写“默认要求六项检查”，但在注册表门禁下它是对已注册 rev11 的重复校验，六项由 C-11 `--require-checks` 重申——措辞误导，不影响 expect 0。

### 轮 5（`716e6fca…`）：rev12 首版

## ① hash
`716e6fca37123d5724eff0fb712a644c784a198d2b04e13d7b636b147f00ff80`，与 stored/capref 一致；`rev12`、`at=""`。

**1) p1 没改好（版本事实错位）**
候选是 **rev12**，但 :402、:496、:502、:1220、:2158 都写“rev1…rev11 都已登记/都有事件”，:502 的顺序也写“rev11 先注册、T01 后交付门禁”。账本里 DRW-0002 的 `drawing.validated` 只到 rev10，`REGISTRY` 最新也是 rev10（8b707450），rev11/rev12 都没有事件。当前 rev12 按新门禁就是未登记首次注册，@1 块会被拒；“先注册”的对象应是 rev12，不是 rev11。

**2) 断言数**
`test_check_registry` 的断言数量有四种不一致：D-05（:1232）是“四条 + ⑤”共五项；X-09（:1288）仍只写四条；DEC-14 表（:413）仍写“两条”；DEC-14 机器（:2246）写“四条”。`--require-checks` 语义写对（:2246“不看注册表、任何 full 带旗标都要求六项”），T10 C-11（:3806）是正例。

**3) T08**
X-02（run C-02）已覆盖“先验旧基线、删锚点/降级重建被拒、旧字节保留”；X-06 又写同一断言但 `run=C-01`，重复且挂错步骤（C-01 是单测，C-02 才是 `baseline --write`）。

**4) doctor**
`codist.doctor --json` 全文 0；T06 C-03 与 T10 C-05 都改为 `tests.test_doctor`、expect 0；:507 已删 env-skips/skip 分支；T10 X-01 已指 C-12。W-14 现为 `dsh_bridge#main → create_session`（:468），不再是 doctor；EP-03 无 doctor e2e。

**5) T03/T05/T07**
T03 记录数 22（机器 decisions=22）；D-01（:1562）有“无移交 + 两图都声明 → E_OWNER_DUPLICATE”分支，但步骤编号出现两个“⑥”（⑥任务产物、⑥无移交），⑦兜底；负例在 T02 D-04。T05 有 C-08 `milestones check` + X-08；T07 X-04 只写负例（正例在 C-01），符合要求。

**6) 计数与正文残留**
机器块 75 C / 56 X / 33 owners / 22 decisions / 10 符号，与自检脚本一致；10 张 C 表条数也对。正文仍有版本/短语残留：:9 仍“rev11 处置…”（应 rev12）；:11 仍“自举豁免钉成字符串等式”；:402/:496/:502 仍 rev1…rev11；:413 仍“C-10 断言两条”。

**结论：有 p1（第 1 条），不能签。**

### 轮 6（`db28693b…`）：rev12 终稿

**可以签。**

7 处均核过：hash `db28693b…` 与 stored/capref 一致；:402/:496/:502/:1220/:2158 已改 rev12 与“rev12 先注册”；:9 已“rev12 处置 rev11”；:11 无“字符串等式”；:1232/:1288/:413/:2246 均“五条”；T08 仅 X-01…X-05；D-01 为 ①…⑧ 无重复；`codist.doctor --json` 0，`env-skips` 仅在 :507 以“不存在”否定句出现。

一处非阻断事实：账本/REGISTRY 目前只到 rev10，rev11 从未注册；“rev1…rev12 都有事件”对 rev11 不成立，:1232 的测试正例“已注册 rev11”宜改用 rev10 或 rev12 夹具——不影响门禁对 rev12 的判定。

### 轮 7（`f25eb2bf…`）：rev13 版本字面未改净（后由督导改 5 处）

**不好（第 7 条未改净）。**

- :496 仍“rev1…rev12 都是门禁交付前注册的既有版本”，缺 rev13。
- :502 写“顺序是 **rev12** 先注册”，后半句却说“因此 **rev13** 是门禁交付前的既有注册”，自相矛盾。
- :402 写“顺序是 rev13 先注册”，紧接着“若颠倒，**rev12** 会被判成未登记的新首次注册”，指错对象。
- :2158 两处仍“rev12 先注册 / rev12 会被判成…”，不是 rev13。
- :1288（及 :1232 的第五断言）仍写“已注册 rev11”；rev11 从未注册。

第 1–6 条已核好：`E_REGISTRY_MISMATCH` 进了 D-04 与 C-07；D-01 ①…⑦ 无重复；T08 C-01 方向、C-02 只落盘、X-01/02/06 分工均对；C-10 与 X-09 都是五条；W-14 的 negative 是真负例（`doctor --credentials …` 期望 2）。

### 轮 8（`953991a6…`）：rev14 终稿（D-03 恢复 + 版本字面）

**可以签。**

1. T08 `D-03` 已恢复「AC 命令可达」；anchors 基线移到 `D-04`，测试与夹具移到 `D-05`；T08 `created` 含 `tests/fixtures/anchors/{baseline,current-missing-anchor,current-ok}.json` 三份。
2. T05 `X-07` 已不写 rev11，改为“本稿”。
3. grep：`rev1…rev13` / `rev13 先注册` / `rev13 会被判成` 均为 0；现存 `rev1…rev14` / `rev14 先注册`。
4. H14 与 stored/capref 一致，`revision=14`、`at=""`。

备注（不阻断）：账本/REGISTRY 目前只到 rev10，rev11–rev13 从未注册；`rev1…rev14（含本稿）都有事件` 对 11–13 字面仍不成立，rev14 签署注册后门禁判定不受影响。

## 四、评审 delta 确认（DSH 原文，未改写；对象 `953991a6…`）

**确认，可派。** H14 `953991a67afbe233a59d71fc13601a82f07255663434110d73bc982c7fba8c12` 一致，3974 行，`revision=14`、`at=""`。

1. **p1 已修**：T08 D-03 恢复“AC 命令可达”（每条 AC verify 解析到真实模块/测试，缺失报 `E_AC_UNREACHABLE`）；anchors 的夹具/测试描述已落到 D-04/D-05，`tests/fixtures/anchors/{baseline,current-missing-anchor,current-ok}.json` 三份已进 T08 `created`。
2. **p3 已修**：T05 X-07 已改为“本稿的 M1 入口”，不再写死 rev11。

无新 p1。顺手一条 p2（不阻派）：D-03 括号里写“`sources check --prd` 的 AC 可达判定”，但 AC 可达归 `prd_checks`/`prd check`（模块表 `:69`、EP-08、C-04 `test_prd_checks`），建议改成 `prd check` 或删掉该括注。

## 五、终稿与督导复核

- 轮 8 与 delta 确认都指出：rev13 的 T08 D-03 被 anchors 夹具描述覆盖（p1），rev14 已恢复「AC 命令可达」、anchors 内容移到 D-04/D-05、三份 `tests/fixtures/anchors/*` 进 `created`；T05 X-07 不再写死版本。
- 版本字面统一为 rev14（`rev1…rev14`、`rev14 先注册`）；grep `rev1…rev13` / `rev13 先注册` 均为 0。
- 自检脚本（`<仓库根>-dryrun\check_consistency.py`，不进库）：75 C / 56 X / 33 OWNERS / 22 DEC / 10 符号；编号、计数、命令名三样无残留。

## 六、签署对象

- `drawing_hash = 953991a67afbe233a59d71fc13601a82f07255663434110d73bc982c7fba8c12`，3974 行，`revision = 14`，PRD rev11；`confirmation.capability_ref = DRW-0002@rev14#953991a6…`。
- 本文件 mtime 必须早于 `confirmation.at`；注册事件 `at` 必须晚于两者。实测时间写在回执里。

## 七、rev15 干跑（对象：rev15 候选稿）

> 干跑方：独立只读评审（codex，无出图上下文，`<仓库根>-dryrun\rev15-dryrun-codex.log`）。
> 对象：`drawings/DRW-0002.md` **rev15** 候选稿（`revision: 15`），最终 `drawing_hash = 3e0cc28cdeb65ac312fd7c3eb487e94c150538a5a664f225d61a7847b744e336`，PRD 仍 rev11。
> 时序：本记录写盘 → 签署（`confirmation.at`）→ 注册。

### 7.1 干跑报的缺口（11 条，编号接前文）

14. p1 版本字面量：正文/机器块仍写「rev1…rev14（含本稿）」，与 rev15 自相矛盾。
15. p1 计数错：正文与两处 C 断言仍写「本图 22 条记录 / 22 条 DEC」。
16. p1 口径未入机器块：三条关系与干跑格式只写在正文，改正文不改变 drawing_hash。
17. p1 触达口径与 REQ-43 冲突：`path_prefix` 归并把「逐模块」放宽成「逐前缀」。
18. p1 首签保障不全：门禁只判存在与对象，不判「dry-run 先于 confirmation.at」。
19. p1 DEC-26 自相矛盾且错引 DEC-21。
20. p1 DEC-28 用「排除整个 `dispatch/**`」替代属主派生，与 AC-78 冲突。
21. p1 DEC-24 判不了「完全没有记录」：缺口与 decision 一起遗漏时无对象可判。
22. p2 缺口/处置解析的分隔符、编号作用域、首格口径，正文与实现不一致。
23. p2 DEC-25 的「规范化」没有闭集（忽略哪些字段、报什么码、重复怎么判）。
24. p2 `ratchet_exceptions` 只有记录、没有执行语义。

### 7.2 逐条处置

| # | 严重度 | 缺口 | 处置 | 落点 |
|---|---|---|---|---|
| 14 | p1 | 版本字面量 | 已改：正文与 T01 的 shape 改「历史版本，不含 rev15」；`DEC-03` 的段**保持原文**（决策不可改写，rev14 时它是对的） | 本稿 418/1267 附近、DEC-03 |
| 15 | p1 | 计数 22 | 已改：`本图 28 条记录`、`DEC 28`；`tests/test_decision_record.py` 的 22 是**合成夹具**的计数，未动 | 本稿 2060/2080/2106 |
| 16 | p1 | 口径未入机器块 | 已改：把三条关系与干跑格式压成 ≤300 字写回 T07 的 D-01/D-02 `shape`，正文 §T07-R15 只作展开 | T07 D-01/D-02 |
| 17 | p1 | 触达放宽 | 合同改为「**逐模块**是 REQ-43 的要求」，现状按 `path_prefix` 归并的事实登记 **G-39**（owner=supervisor、到期 rev16），不在合同里声称已满足 | G-39、T07 D-01 |
| 18 | p1 | 首签时序 | 机器只判「文件存在 + 对象是本稿」；时序由记录自述与签署顺序保证，登记 **G-40**（rev16 定义可信时间源与比较规则） | G-40、T07 D-02 |
| 19 | p1 | DEC-26 | 已重写：一律要求新 revision（含首版）钉最新已确认 PRD；45 份合成夹具的适配归 rev16，不新开白名单；删掉对 DEC-21 的误引 | DEC-26 |
| 20 | p1 | DEC-28 | 已改：不再排除整目录，改为**派生属主**（`dispatch/<图>/<任务>/**` 归该任务；`review-*`/`dry-run.md`/`dispatch.md` 归 supervisor），AC-78 不被破坏；实现归 rev16 | DEC-28 |
| 21 | p1 | DEC-24 | 已改：缺口输入源 = 任务 `declarations.checklist` 里答「否」的项 + 评审文件 `## p1`/`## p2`；「一起遗漏时无对象可判」登记 **G-41**，归 rev16 定义稳定 id | DEC-24、G-41 |
| 22 | p2 | 分隔符/作用域 | 合同改成与实现一致：`.`、`、`、`)` 都算，编号全篇唯一，首格数字即编号 | T07 D-02 |
| 23 | p2 | DEC-25 规范化 | 已改：比较字段写成闭集（REQ 的 statement/acceptance/origin/source_refs、AC 的 criterion/verify，不忽略任何字段）；三种缺输入各给一个码（`E_SCAN_*`，rev16 入码表） | DEC-25 |
| 24 | p2 | ratchet 语义 | 已改：`ceilings.ratchet_semantics` 写明「登记行数是快照、增长即拒、到期未拆即拒」，消费方归 rev16 登记 **G-42** | ceilings.ratchet_semantics、G-42 |

### 7.3 处置后的复核

- 干跑指出的 8 条 p1 全部落成文本修改或登记债务（G-39…G-42，owner=supervisor、到期 2026-11-15 / rev16）；3 条 p2 全部改准。
- `--stage list` 只剩「干跑记录不是这一稿」（预期，本记录写入后消失）。
- 未改 PRD、未新增任务、未改任何实现代码。


## rev16 干跑：ledger_core 移交（2026-11-01）

范围只有一件事：把 `ledger_core` 的写权从本图 T09 移交给 `DRW-0003/T01`，并把本图钉到 PRD rev13。干跑由督导按 `drawing check --stage list` 的机器结果自查（不新增 worker 派工），下面四条是真实报出来的缺口。

### 缺口

25. 每条任务的 `traces.prd` 仍钉 rev11，与新 revision 的 rev13 不一致（`E_PRD_HASH_MISMATCH` ×10）。
26. T11 的 `authority_of` 用 `ownership#HANDOVER`，但没有任何 wiring 指向它（`E_ORPHAN_AUTHORITY`）。
27. T02 让出 `ownership` 后，两条以 `ownership#owner_of` 为 `to` 的 wiring 变成悬挂（`E_WIRING_DANGLING`）。
28. 集成任务 T10 没有直接依赖 T11（`E_INTEGRATION_NOT_LAST`）。

### 处置

| # | 处置 |
|---|---|
| 25 | 已改：rev16 里 11 条任务的 `traces.prd` 统一重钉 rev13；这是机械重钉，不改 req_refs/ac_refs（REQ-37） |
| 26 | 已改：T11 的 `authority_of` 改用 `ownership#owner_of`，复用既有 wiring，不新增孤立符号 |
| 27 | 已改：T11 复用 `ownership#owner_of` 后，两条 wiring 的 `to` 仍解析到已声明模块符号，不再悬挂 |
| 28 | 已改：T10 的 `depends_on` 追加 T11，集成任务在最后 |

复核：`rev16` 的块哈希 `b8b0a4b65fa6fb7a86442276a083442da9e80c9e64397321d70d2d628d0b81d5`；`drawing check --stage list` 已经 pass，下面跑 full。


## rev17 干跑：移交变数据 + 夹具自足化（rev17）

范围两件事：把写权移交从源码常量改成注册产物里的 `handover[]`，并把 `milestone-not-ready.md` 夹具改成自足 root。干跑按 `drawing check --stage list` 的真实报错逐条走，下面五条是这一稿报出来的缺口。

### 缺口

29. `handover` 是新增的顶层键，`drawing_schema` 的白名单不认它（`E_FIELD_UNKNOWN`）；而白名单本身归 T01 的 `drawing_schema` 模块。
30. 承接图 `DRW-0003` 还没注册，条目本身不能提前生效，否则 T11 自己就改不了 `ownership`（自锁换个位置而已）。
31. 同一模块要写两条（先自持、后交出）：一条说“这模块现在归 0002”，一条说“注册后归 0003”，先写的会被误当成最终态。
32. T11 的 `touches` 含 persistence，却没写 `idempotency` 声明（`E_ARCH_DECL_MISSING`）。
33. T12 只换夹具、不动实现，`kind: fix` 会被要求至少一条 `authority_of`（`E_AUTHORITY_EMPTY`），硬凑一条就会和 T07 抢模块。

### 处置

| # | 处置 |
|---|---|
| 29 | 已改：`drawing_schema` 顶层白名单加 `handover`（数组），语义校验放 `ownership.handover_issues`，schema 里不重复一份规则；写权随 T01 的模块声明临时移到 T11，rev17 的 DEC-01 记明理由 |
| 30 | 已改：生效条件写成“承接图在已注册集合里（或就是本次注册的候选图）”；未注册时条目只是记录，属主派生不变 |
| 31 | 已改：同一模块多条按后写覆盖先写，`ownership` 文档串与 rev17 正文都写明这条顺序 |
| 32 | 已改：T11 补 `idempotency{key,unique,transaction}`：只读派生，重复算出同一属主，不写任何文件 |
| 33 | 已改：T12 改成 `kind: baseline`（换夹具不改实现），`must_not` 写明“不得改实现”，不再硬凑 authority |

复核：`rev17` 的 `handover` 共 13 条（6 条自持 + 7 条交出），`drawing check --stage list` 通过后跑 full。


## rev18 干跑：T12 缩到最小稳定机制（rev18）

范围只有一件事：把 T12 从“自足 root”改成“夹具 milestone 改指 M6”。这一版是评审逼出来的：
rev17 的 T12 救不了 M1 的 C-05，还会随 PRD 升版漂。

### 缺口

34. T12 说“自足 root”，但 M1 的 C-05 命令指的还是旧夹具路径，换路径等于让已受理的断言失效。
35. 自足 root 要自带 PRD、plan 与账本：PRD 每版都会涨，复制一份就是制造第二个会漂的真相。

### 处置

| # | 处置 |
|---|---|
| 34 | 已改：不动路径，只把夹具的 `milestone` 从 M2 改指 M6（前置 M5，M1–M4 期间永远未收口）；C-05 一个字不改 |
| 35 | 已改：自足 root 顺延为 G-10，理由与替代方案写进 `dispatch/DRW-0002/T12/receipt.md` |

复核：`rev18` 的块哈希 `299a9bd7…`；`drawing check --stage list` 通过后跑 full。


## DRW-0002 rev19（handover-only）

rev19 只加 handover[]（prd → DRW-0004/T04）并释放 docs/DRAWING-CODES.md 的属主给 DRW-0008；无新增编号缺口。


## DRW-0002 rev20（handover-only）

rev20 只删 docs/DRAWING-CODES.md 的 owners 条目，把该路径转交 DRW-0008/T03；无新增编号缺口。


## DRW-0002 rev21（handover-only）

只加 handover[]；无新增编号缺口。


## DRW-0002 rev22 缺口（升 codist/drawing@5，第 10 轮）

范围：把本图从 `codist/drawing@2` rev21 升到 `@5` rev22，体检 126 → 0。落盘快照是
`dispatch/M2/audit/DRW-0002.r10-before.json`（126 条）；本轮开工时实测 104 条——其中 22 条
`E_STEP_CMD_UNRESOLVED` 已被判定实现修复（`path_prefix` 为单文件时解析成点号模块名）消化，
下面记的是仍需改图纸的八类（A–H）。

36. **A 版本与追溯**：`schema` 仍是 `codist/drawing@2`、`revision` 21；顶层 `prd` 与 12 条任务的 `traces.prd` 仍钉 PRD rev16、`prerequisite` 仍写 `prd_registered(PRD-0001,11)`。新 revision 必须钉最新已注册 PRD（否则 `E_PRD_HASH_MISMATCH` 逐条报）。
37. **B 认领了不属于本图的职责**：T11 认领 REQ-73 / AC-92（收口任务、冻结、重开、移交生效这些**生命周期强制**），但这两条已在 M2 的 `DRW-0004` rev3 由 T01/T03/T05 认领；本图 T11 的真实职责是 handover 数据模型与属主派生规则①的**数据来源**（REQ-61 / AC-78）。
38. **C handover 指错需求**：`{"module":"prd_checks","to_drawing":"DRW-0005","to_task":"T03"}` 的 `capability_ref` 结尾是 `#REQ-62`，应为 `#REQ-70`。
39. **D 交付物不回指需求**：81 条 `E_DELIVERABLE_NO_REQ`——12 个任务的 47 个交付物全都没有 `req_refs`（47 条），加上 34 条 `traces.req_refs` 没有交付物回指（34 条），合计 81 条。
40. **E 认领的 AC 没人执行**：5 条 `E_AC_NOT_EXECUTED`——AC-32 / AC-65 / AC-08 / AC-38 / AC-92 的 `verify.cmd` 不在认领任务的任何 step 里。
41. **F 入口调用链穿外部属主**：7 条 `E_ENTRY_CROSS_AUTHORITY`——EP-01 的链依次穿 T11 / T04 / T03 / T05 / T07，EP-07 的链穿 T11；`@2` 的 `resolution_by` 只能写单个字符串，表达不了有序多跳。
42. **G e2e 与 wiring 走不通**：3 条 `E_E2E_MISMATCH`（EP-02 / EP-03 / EP-07 的 `e2e.cmd` 与 `invoke` 不是同一签名）+ 3 条 `E_WIRING_UNWALKED`（W-09 / W-14 / W-11 的入口由本图任务创建，创建者及其下游却没人执行它的 invoke）。
43. **H 步骤命令解析不到**：5 条 `E_STEP_CMD_UNRESOLVED`——`codist.plan --write` / `--check`（T01 两步、T10 两步）与 `codist.milestones check`（T05 一步）；`plan` / `milestones` 的模块已随 DRW-0001 移交给 DRW-0004，在本图声明模块会触发 `E_MODULE_UNREACHABLE` 与属主账。

## DRW-0002 rev22 处置

| # | 缺口 | 处置 |
|---|---|---|
| 36 | A 版本与追溯 | `schema` 改 `codist/drawing@5`、`revision` 改 22；顶层 `prd` 与 12 条任务的 `traces.prd` 重钉 `PRD-0001` rev17（hash `fbf19548…`，与 `prd/PRD-0001.md`、`prd/REGISTRY.json`、账本事件、产物四方实测一致）；2 条 `prerequisite` 同步成 `prd_registered(PRD-0001,17)`（原值是 11，也是已注册版本，改成 17 是为了与钉版一致） |
| 37 | B 缩范围 | 只删 `scope.req_refs` 的 `REQ-73` 与 `scope.ac_refs` 的 `AC-92`；T11 的 `traces` 改成 `["REQ-61"]` / `["AC-78"]`，三个交付物各补 `req_refs:["REQ-61"]`。AC-78 的 `verify.cmd`（`{python} -m unittest tests.test_ownership`）已由 T11 C-02 原样执行，不新增步骤。授权与落点见 `reviews/DRW-0002.rev22.md` |
| 38 | C handover | 只把该条 `capability_ref` 结尾的 `#REQ-62` 改成 `#REQ-70`，其余文字未动 |
| 39 | D 交付物回指 | 47 个交付物按实际承载各补 `req_refs`（T01: D-01→21–27、D-02→22/45、D-03→22/23、D-04→25/26、D-05→27/45/61；T04→42/49/61；T05→20/37/46；T07→43/44；T08→28/41/52/53/60；T09→01/02；T10→02/05/37/61；T12→43/44；T02/T03/T06/T11 各取本任务 traces 的 REQ-61/61/05/61）。12 个任务的每条 `traces.req_refs` 都有交付物回指，未用 `infrastructure` 豁免 |
| 40 | E AC 执行 | T01 追加 C-12（AC-32 的 `verify.cmd` 原样）、T04 追加 C-05（AC-65）、T06 追加 C-07（AC-08）、T08 追加 C-07（AC-38），四步都进各自 `done_when.evidence`，四条命令都已实测 exit 0；AC-92 已随第 37 条移出 scope，不再需要执行 |
| 41 | F 有序解析链 | EP-01 加 `resolution_by:["T11","T04","T03","T05","T07"]`、EP-07 加 `["T11"]`；两串都由 `entry_authority.analyze` + `ordered_owners` 实测（首次触达、去重、去掉 `created_by` T01 / T02），本图复算一致 |
| 42 | G e2e 与 walk | EP-02 的 `e2e.cmd` 收敛成 `{python} -m codist.prd_revision scan`（与 `invoke` 同签名），T05 C-02 与 T10 C-04 同步去掉 `--root .`（默认 root 就是仓库根，行为不变）；EP-03 的 `invoke` 与 `e2e.cmd` 都收敛成 `{python} -m codist.doctor --json`；EP-07 的 `invoke` 与 `e2e.cmd` 都改成 T10 C-09 那条具体命令。wiring 的 `from` / `to` 与全部负例未动 |
| 43 | H 步骤命令 | 新增三个不带 wiring 的入口：EP-09（`created_by` T01，`{python} -m codist.plan --write`）、EP-10（T01，`{python} -m codist.plan --check`）、EP-11（T05，`{python} -m codist.milestones check`），`kind:cli`、`auth:none`、`limits.timeout_s:300`、`invoke` 与 `e2e.cmd` 同字符串。步骤命令的语义与 `expect_exit` 未改，也不在本图新增 `plan` / `milestones` 模块 |

补记（第 42、43 条的连带改动，同一台门禁逼出来的）：入口的 `e2e` 一旦收敛成具体命令，
`E_INTEGRATION_NOT_LAST` 要求集成任务 T10 的步骤**原样**跑每一条入口的 e2e，所以 T10 追加
C-18（`{python} -m codist.doctor --json`，EP-03 的 e2e）与 C-19（`{python} -m codist.milestones check`，
EP-11 的 e2e），C-04 与 T05 C-02 一样收敛成 `scan`。T10 的 `traces`、`depends_on` 与
`done_when.fail` 未动，原有 C-01…C-17 的 `run.id` 与语义也未动。

复核：`rev22` 的体检是 `schema=codist/drawing@5`、`revision=22`；`drawing audit` 0 条、
`drawing check --stage list` 为空；钉 PRD-0001 rev17；未删别的 AC/REQ、未改负例与任务依赖。


## DRW-0002 rev23 缺口（codex round10 P1-1：引用更早/同里程碑的已注册入口）

44. EP-10 的 `invoke` 与 `DRW-0001` rev25 EP-04 逐字同签名（`{python} -m codist.plan --check`），却记成 `created_by:"T01"` 且没有 wiring：这不是本图创建的入口，新码 `E_ENTRY_RELABELED` 报一条。
45. EP-09 的 `invoke`（`{python} -m codist.plan --write`）是既有 `codist.plan` CLI 的另一种调用形态，`plan` 模块已在 M2 移交给 `DRW-0004`；本图没有 plan 的承载符号，`created_by` 同样把既有命令记成本图创建。
46. EP-09/EP-10 的消费关系没有 handover 边（本图 handover 里没有指向 `DRW-0001` 的条目），`@4` 的 `E_ENTRY_REF_NO_DEPENDENCY` 会拒；按 operator 2026-11-04T19:18 的 A 授权，`@5` 允许引用更早/同里程碑入口并记录 `ref.reason`。
47. 引用形式没有本图的承载符号（EP-09/EP-10 都没有 wiring），`@4` 的 `resolution_by` 要求“非空且覆盖 wiring.to 属主”无从满足：纯消费入口需要一条只靠 `ref.reason` 成立的形式。
48. T01 C-01 与 T10 C-01 的 `{python} -m codist.plan --write` 在 EP-09 改成引用 EP-04（`--check`）之后不再能解析到任何入口；这两步的写盘语义没有任何 AC 依赖它（AC-42/AC-65 都是 `--check`）。
49. EP-11（`{python} -m codist.milestones check`）与已注册的 `DRW-0001` rev25 EP-09（`milestones confirm docs/MILESTONES.draft.md`）**不是同一命令**，`audit` 搜遍 84 个已登记 revision 也找不到逐字同签名的孪生入口；但它被 AC-30/AC-62 原样要求（`verify.cmd` 就是这条），且 T10 C-19 是 EP-11 的 e2e。

## DRW-0002 rev23 处置

| # | 缺口 | 处置 |
|---|---|---|
| 44 | EP-10 同签名换属主 | 已改：EP-10 改成 `ref{drawing_id:"DRW-0001",revision:25,entrypoint:"EP-04",reason:"…"}`，删掉 `created_by`/`invoke`，创建者从原图读（T04）；`e2e.cmd` 收敛成 `{python} -m codist.plan --check`（与引用链最终 invoke 同签名），步骤 T01 C-02/T04 C-05/T10 C-02 原样解析 |
| 45 | EP-09 同 CLI 换属主 | 已改：EP-09 同样改成 `ref{DRW-0001,25,EP-04}` 并写 `ref.reason`；原 `--write` 步骤（T01 C-01、T10 C-01）换成 `{python} -m unittest tests.test_plan`——`tests.test_plan` 的 `CommandTest` 覆盖 `--write` 生成、`--check` 过期与缺失三条，写盘能力仍有可执行收据 |
| 46 | 跨里程碑引用没有 handover 边 | 已改：`ref.reason` 写清“只消费既有 plan 入口、本图没有承载符号”，`@5` 口径允许同/更早里程碑的无依赖边引用；`DRW-0001` 与 `DRW-0002` 的机器块都没有新增 handover（不动 0001 红线） |
| 47 | 纯消费入口没有 resolution_by | 已改：`@5` 的引用形式在“本图没有该入口的 wiring”时不再要求 `resolution_by`，改为要求非空 `ref.reason`；有 wiring 的引用入口仍按原口径判（`DRW-0005` rev5 三条不受影响） |
| 48 | 写盘步骤解析不到 | 已改：T01 C-01 与 T10 C-01 的 `run.cmd` 换成 `{python} -m unittest tests.test_plan`，`run.id`、`expect_exit`、`done_when.evidence`、任务依赖与 wiring 的 from/to 全部未动 |
| 49 | EP-11 没有可引用的孪生入口 | 保留 EP-11（`created_by:"T05"`、`invoke`/`e2e` 仍为 `{python} -m codist.milestones check`）。理由与唯一出路写在 `dispatch/M2/round-2026-11-04d-blocked.md`：改成 `ref{DRW-0001,25,EP-09}` 会把 EP-11 的最终 invoke 变成 `milestones confirm docs/MILESTONES.draft.md`（写账本事件），T10 的集成自检要原样执行它，同时 AC-30/AC-62 的 `check` 步骤立刻变成 `E_STEP_CMD_UNRESOLVED` + `E_AC_NOT_EXECUTED`。本轮新码按“逐字同签名”判，不含这条 |

复核：rev23 的块哈希 `7da7d75e…`（`drawing_hash` 全文见 `confirmation`）；只改 EP-09/EP-10 与两条步骤命令，未改 scope、wiring、负例、任务依赖、交付物与 traces。


## DRW-0002 rev24 缺口（第 12 轮：EP-11 改成引用 DRW-0004 的入口，关 P1-1 最后一条）

范围：`DRW-0002` rev24，`drawing_hash` 前 8 位 `641481f1`。授权是 operator 2026-11-04T20:35
（“派吧，彻底收口M2”）的 A 方案第 2 条：EP-11 改成 `ref{DRW-0004,4,EP-05}` + 非空
`ref.reason`，删掉 `created_by`/`invoke`。下面四条是先跑 `audit`/`--stage list` 实测出来的。

50. `DRW-0004` rev4 的 EP-05 一注册，本图 EP-11 立刻被新码抓成“给既有入口换属主”：`audit` 实测 **1 条** `E_ENTRY_RELABELED`（入口 EP-11 的 invoke 与 `DRW-0004` rev4/EP-05 逐字同签名，本图没有 `milestones` 模块、这条入口也没有本图 wiring）。
51. 改 `ref` 之后，`T05/C-08` 的步骤命令与 `AC-30`/`AC-62` 的 `verify.cmd`（都是 `{python} -m codist.milestones check`）必须仍能解析、仍算“被执行”；`_covers` 是逐参数相等，不放宽。
52. 被引用的 `DRW-0004` 是 **M2**，本图 `milestone` 是 **M1**：`@5` 的 `ref.reason` 放宽只覆盖“更早或同里程碑”，直接照字面写会撞 `E_ENTRY_REF_NO_DEPENDENCY`（`_milestone_order_problem`），除非本图与目标之间**已有依赖边**。
53. `T10/C-19` 是集成自检，必须**原样**执行 EP-11 的 `e2e`；改 `ref` 时如果顺手把 `e2e` 换成别的签名，会连带 `E_INTEGRATION_NOT_LAST` 与 `E_E2E_MISMATCH`。

## DRW-0002 rev24 处置

| # | 缺口 | 处置 |
|---|---|---|
| 50 | EP-11 被新码判成换属主 | 已改：EP-11 换成 `ref{drawing_id:"DRW-0004",revision:4,entrypoint:"EP-05",reason:"…"}`，删掉 `created_by`/`invoke`；创建者从原图读（`DRW-0004` T04）。`audit` 由 **1 → 0**（复跑实测）。 |
| 51 | 步骤/AC 命令要仍解析 | 引用链最终 `invoke` 与 EP-11 的 `e2e`、`T05/C-08`、`T10/C-19`、`AC-30`/`AC-62` 的 `verify.cmd` **逐字相同**（`{python} -m codist.milestones check`），`_covers` 与 `E_STEP_CMD_UNRESOLVED` 都按最终 invoke 认；没有改任何一条 AC 的 `verify.cmd`，也没有放宽 `_covers`。 |
| 52 | 目标里程碑比本图晚 | 不靠“放宽”绕：本图 `handover[]` 本来就有 `{module:"prd", to_drawing:"DRW-0004", to_task:"T04"}`（rev19 起），`check_references` 因此走**有依赖边**分支，不触发 `_milestone_order_problem`；`ref.reason` 仍如实写清“只读消费、本图没有承载符号”。实测 `--stage full` 0。 |
| 53 | 集成自检要原样跑 e2e | `e2e` 一字未改（`{python} -m codist.milestones check`，exit 0，**只读**，不写 `milestone.closed`）；`T10/C-19` 的 `run.cmd`/`expect_exit`/`n` 全未动。实测 full `[]`。 |

复核：rev24 的块哈希 `641481f1…`；只改 EP-11 一项，未改 scope、wiring、负例、任务依赖、交付物、其它入口与 traces。

## DRW-0002 rev25 缺口（A6b：`@6` + ref rev28）

> 对象：`dispatch/M3/A6b/DRW-0002.rev25.candidate.md`，`revision=25`、`schema=codist/drawing@6`、钉 `ARCH-0001` rev3（`42e3bd4f…`，账本 seq152）。
> 基线：`drawings/DRW-0002.md` rev24（`@5`，`drawing_hash=641481f1…`）。

54. `@6` 首次注册要求 `architecture.arch{arch_id,revision,hash}`；本图仍是 `@5`。
55. EP-09/EP-10 的 `ref{DRW-0001,25,EP-04}` 落后于 DRW-0001 的下一版（rev28）；EP-11 的 `ref{DRW-0004,4,EP-05}` 也落后于已注册的 rev5。
56. T11 的 `declarations.created[0].reason` 仍写“REQ-73 的收据”；REQ-73 是图生命周期的需求，不是本测试数据的当前来源。

## DRW-0002 rev25 处置

| # | 缺口 | 处置 |
|---|---|---|
| 54 | 缺 ARCH pin | `schema` 升 `codist/drawing@6`，`architecture.arch` 钉 `ARCH-0001` rev3（`42e3bd4f…`）；模块/层集合不变，全部在 ARCH rev3 内。 |
| 55 | 入口引用落后 | EP-09/EP-10 升 `ref{DRW-0001,28,EP-04}`；EP-11 升 `ref{DRW-0004,5,EP-05}`（rev4/rev5 都已注册，EP-05 逐字相同，取最新已注册版本）。`entrypoint` 与 e2e 不变。 |
| 56 | T11 历史文字 | `created[0].reason` 改为“REQ-61/AC-78 的数据来源：读机器块的 handover[] 判生效条件，不对应任何代码模块”；变量结构不变。 |

## 干跑结论（rev25）

- 最终候选按 `ref.revision=28` 交付；DRW-0001 rev28 注册前，`check --stage list` 会报 `E_ENTRY_REF_UNKNOWN_REVISION`（EP-09/EP-10）及由此派生的 `E_STEP_CMD_UNRESOLVED`，属预期。
- 用 `ref.revision=25` 的临时副本（`%TEMP%\a6b\DRW-0002.rev25.ref25.md`）验证其余改动：`check --stage list` → `pass`，exit 0。
- scope / tasks / steps / wiring / 交付物一条未删；`confirmation` 留空。注册顺序：先 0001 rev28，再本图。

## rev26 干跑

对象：`drawings/DRW-0002.md` **rev26**（`codist/drawing@7`，钉 PRD rev33 / ARCH rev19）。
干跑方：本轮施工 worker。逐任务、逐步骤真跑；整仓 full check 与写入类命令（`drawing check` 全量、`sources baseline --write`）在 `%TEMP%` 副本执行，其余在真仓库只读执行。
结果表在下一节；逐命令完整输出落 `dispatch/A1-DRW-0002/run/dryrun/`。
### 逐步骤结果（86/86，副本 `%TEMP%\codist-drw002-dry5`）

全部 86 步在 `%TEMP%\codist-drw002-dry5` 副本执行；每步前先 `py -m codist.plan --write` 刷新 `docs/PROGRESS.md`（副本生成物，不回流真仓库）。副本里先跑一次 `drawing check --stage full`（占位记录）→ `pass`，随后逐步骤重复校验。

失败与处置：T01 C-09 / T10 C-17 首次跑出 `test_cli_exit.test_clean_copy_commands_succeed` 失败（`copy_root` 只复制 prd/drawings/docs/ledger/arch，@7 的 `E_CREATED_COVERAGE` 需要 `tests/` 与 `src/`）；已把两目录加进副本并复跑，`Ran 3030 tests ... OK`，两条都记 exit 0。其余外部状态：DRW-0001 rev30 与 DRW-0014 rev1 争 `ledger`（`E_OWNER_DUPLICATE`）由 `test_cli_exit` 的当前态断言容忍；`reviews/DRW-0001.rev29/rev30` 与 `reviews/DRW-0003.rev17` 仍有盘符，EP-04 `portability` 退 2 由 `test_contract_e2e` 的 `expected_exits` 与外部文件/码集合断言记录。

| 任务 | 步骤 | 命令 | 期望 | 实测 | 摘要 |
|---|---|---|---:|---:|---|
| T01 | C-01 | {python} -m unittest tests.test_plan | 0 | 0 | 已写入 docs\PROGRESS.md / 已写入 docs\PROGRESS.md / docs\PROGRESS.md 与派生结果一致 |
| T01 | C-02 | {python} -m codist.plan --check | 0 | 0 | docs\PROGRESS.md 与派生结果一致 |
| T01 | C-03 | {python} -m unittest tests.test_declaration_model | 0 | 0 | ........ / ---------------------------------------------------------------------- / Ran 8 tests in 0.265s |
| T01 | C-04 | {python} -m unittest tests.test_declaration_at2 | 0 | 0 | ..... / ---------------------------------------------------------------------- / Ran 5 tests in 2.174s |
| T01 | C-05 | {python} -m codist.drawing check drawings/DRW-0002.md | 0 | 0 | pass |
| T01 | C-06 | {python} -m codist.drawing check drawings/DRW-0001.md | 0 | 0 | W_ORDER_DECLARED_ONLY /tasks/3/depends_on/0: 任务 T05 依赖 T01 只写在 depends_on 里，没有对应的产物消费关系；声明顺序不能自证，补一条 consumes 或在评审里说明 /   fix: 给 depends_on  |
| T01 | C-07 | {python} -m unittest tests.test_drawing_codes_have_fix | 0 | 0 | ............ / ---------------------------------------------------------------------- / Ran 12 tests in 1.343s |
| T01 | C-08 | {python} -m unittest tests.test_drawing_contract | 0 | 0 | ........................................ / ---------------------------------------------------------------------- / Ran 40 tests in 3.263s |
| T01 | C-09 | {python} -m unittest discover -s tests -t . | 0 | 0 | OK (rerun after cli_exit fixture update) |
| T01 | C-10 | {python} -m unittest tests.test_check_registry | 0 | 0 | ........ / ---------------------------------------------------------------------- / Ran 8 tests in 2.090s |
| T01 | C-11 | {python} -m unittest tests.test_registration_idempotent | 0 | 0 | .. / ---------------------------------------------------------------------- / Ran 2 tests in 0.402s |
| T01 | C-12 | {python} -m codist.drawing check --stage list drawings/DRW-0001.md | 0 | 0 | W_ORDER_DECLARED_ONLY /tasks/3/depends_on/0: 任务 T05 依赖 T01 只写在 depends_on 里，没有对应的产物消费关系；声明顺序不能自证，补一条 consumes 或在评审里说明 /   fix: 给 depends_on  |
| T02 | C-01 | {python} -m unittest tests.test_ownership | 0 | 0 | ...................................... / ---------------------------------------------------------------------- / Ran 38 tests in 0.216s |
| T02 | C-02 | {python} -m unittest tests.test_scope_drift_owners | 0 | 0 | .............. / ---------------------------------------------------------------------- / Ran 14 tests in 2.940s |
| T02 | C-03 | {python} -m codist.scope_drift check --diff tests/fixtures/scope-drift/import-only.diff --drawing drawings/DRW-0001.md --task T01 | 0 | 0 |  |
| T02 | C-04 | {python} -m unittest tests.test_negative_cli.NegativeCliTest.test_scope_drift_other_task_path_is_coded | 0 | 0 | . / ---------------------------------------------------------------------- / Ran 1 test in 0.249s |
| T02 | C-05 | {python} -m unittest tests.test_negative_cli.NegativeCliTest.test_scope_drift_illegal_writes_is_coded | 0 | 0 | . / ---------------------------------------------------------------------- / Ran 1 test in 0.223s |
| T02 | C-06 | {python} -m unittest tests.test_scope_drift | 0 | 0 | .............................. / ---------------------------------------------------------------------- / Ran 30 tests in 2.748s |
| T02 | C-07 | {python} -m codist.drawing check drawings/DRW-0002.md | 0 | 0 | pass |
| T02 | C-08 | {python} -m unittest tests.test_owner_handover | 0 | 0 | ......... / ---------------------------------------------------------------------- / Ran 9 tests in 1.957s |
| T03 | C-01 | {python} -m unittest tests.test_decision_record | 0 | 0 | ....................... / ---------------------------------------------------------------------- / Ran 23 tests in 2.512s |
| T03 | C-02 | {python} -m codist.drawing check drawings/DRW-0002.md | 0 | 0 | pass |
| T03 | C-03 | {python} -m codist.drawing check --stage list drawings/DRW-0002.md | 0 | 0 | pass |
| T03 | C-04 | {python} -m unittest tests.test_declaration_model tests.test_decision_record | 0 | 0 | ............................... / ---------------------------------------------------------------------- / Ran 31 tests in 2.952s |
| T04 | C-01 | {python} -m unittest tests.test_contract_checklist | 0 | 0 | ........................................ / ---------------------------------------------------------------------- / Ran 40 tests in 5.133s |
| T04 | C-02 | {python} -m codist.drawing check drawings/DRW-0002.md | 0 | 0 | pass |
| T04 | C-03 | {python} -m unittest tests.test_drawing_contract | 0 | 0 | ........................................ / ---------------------------------------------------------------------- / Ran 40 tests in 3.615s |
| T04 | C-04 | {python} -m unittest tests.test_contract_checklist tests.test_drawing_contract | 0 | 0 | ................................................................................ / --------------------------------------------------------- |
| T04 | C-05 | {python} -m codist.plan --check | 0 | 0 | docs\PROGRESS.md 与派生结果一致 |
| T05 | C-01 | {python} -m unittest tests.test_prd_revision | 0 | 0 | .................................................... / ---------------------------------------------------------------------- / Ran 52 tests |
| T05 | C-02 | {python} -m codist.prd_revision scan | 0 | 0 | pass / historical: 2 张已收口图不追溯（REQ-37 / A5 D4） /   DRW-0011 rev1 钉 PRD-0001 rev17（最新 rev33） milestone=M3 closure=milestone.closed changed=AC- |
| T05 | C-03 | {python} -m unittest tests.test_negative_cli.NegativeCliTest.test_prd_revision_stale_is_coded | 0 | 0 | . / ---------------------------------------------------------------------- / Ran 1 test in 0.198s |
| T05 | C-04 | {python} -m unittest tests.test_negative_cli.NegativeCliTest.test_prd_revision_early_is_coded | 0 | 0 | . / ---------------------------------------------------------------------- / Ran 1 test in 0.186s |
| T05 | C-05 | {python} -m unittest tests.test_negative_cli.NegativeCliTest.test_prd_revision_unknown_is_coded | 0 | 0 | . / ---------------------------------------------------------------------- / Ran 1 test in 0.213s |
| T05 | C-06 | {python} -m codist.prd_revision scan --root tests/fixtures/prd-revision/close-bootstrap | 0 | 0 | pass |
| T05 | C-07 | {python} -m codist.drawing check drawings/DRW-0002.md | 0 | 0 | pass |
| T05 | C-08 | {python} -m codist.milestones check | 0 | 0 |  |
| T06 | C-01 | {python} -m unittest tests.test_doctor | 0 | 0 | ....................... / ---------------------------------------------------------------------- / Ran 23 tests in 0.434s |
| T06 | C-02 | {python} -m unittest tests.test_portability | 0 | 0 | ............................... / ---------------------------------------------------------------------- / Ran 31 tests in 3.295s |
| T06 | C-03 | {python} -m unittest tests.test_doctor | 0 | 0 | ....................... / ---------------------------------------------------------------------- / Ran 23 tests in 0.110s |
| T06 | C-04 | {python} -m codist.portability check --all | 0 | 0 | 清理 0 处，冻结 74 处 |
| T06 | C-05 | {python} -m unittest tests.test_negative_cli.NegativeCliTest.test_portability_leaky_is_coded | 0 | 0 | . / ---------------------------------------------------------------------- / Ran 1 test in 0.158s |
| T06 | C-06 | {python} -m unittest tests.test_portability tests.test_doctor | 0 | 0 | ...................................................... / ---------------------------------------------------------------------- / Ran 54 tes |
| T06 | C-07 | {python} -m codist.doctor --json | 0 | 0 | {"interpreter": "ok", "package": "ok", "repository": "ok", "credentials": "set", "host": "ok", "missing": [], "skipped": []} |
| T07 | C-01 | {python} -m unittest tests.test_drawing_relations | 0 | 0 | ................................. / ---------------------------------------------------------------------- / Ran 33 tests in 0.215s |
| T07 | C-02 | {python} -m codist.drawing check drawings/DRW-0002.md | 0 | 0 | pass |
| T07 | C-03 | {python} -m unittest tests.test_negative_cli.NegativeCliTest.test_step_uses_later_entrypoint_is_coded | 0 | 0 | . / ---------------------------------------------------------------------- / Ran 1 test in 0.507s |
| T07 | C-04 | {python} -m unittest tests.test_negative_cli.NegativeCliTest.test_baseline_without_mustnot_is_coded | 0 | 0 | . / ---------------------------------------------------------------------- / Ran 1 test in 0.392s |
| T07 | C-05 | {python} -m unittest tests.test_negative_cli.NegativeCliTest.test_milestone_not_ready_is_coded | 0 | 0 | . / ---------------------------------------------------------------------- / Ran 1 test in 0.207s |
| T07 | C-06 | {python} -m unittest tests.test_drawing_contract | 0 | 0 | ........................................ / ---------------------------------------------------------------------- / Ran 40 tests in 3.456s |
| T08 | C-01 | {python} -m unittest tests.test_anchor_baseline | 0 | 0 | ............................. / ---------------------------------------------------------------------- / Ran 29 tests in 0.373s |
| T08 | C-02 | {python} -m codist.sources baseline --write | 0 | 0 | docs/anchors.baseline.json：368 个锚点，已写入 |
| T08 | C-03 | {python} -m codist.sources check --prd prd/PRD-0001.md | 0 | 0 | codist：全部章节都有判定 |
| T08 | C-04 | {python} -m unittest tests.test_prd_checks | 0 | 0 | ................................................................................... / ------------------------------------------------------ |
| T08 | C-05 | {python} -m unittest tests.test_sources | 0 | 0 | C:\Users\cui\AppData\Local\Temp\tmpoqkexyfv\reqdiscuss\demo\coverage.json：3 个锚点，其中 0 个保留原判定 / demo：全部章节都有判定 / C:\Users\cui\AppData\Local\Tem |
| T08 | C-06 | {python} -m codist.prd check prd/PRD-0001.md | 0 | 0 | [ /   { /     "code": "E_PRD_CONTRACT_DEBT", |
| T08 | C-07 | {python} -m codist.sources check | 0 | 0 | codist：全部章节都有判定 |
| T09 | C-01 | {python} -m unittest tests.test_ledger_schema | 0 | 0 | ............ / ---------------------------------------------------------------------- / Ran 12 tests in 0.048s |
| T09 | C-02 | {python} -m codist.ledger verify --schema | 0 | 0 | 封套 11 字段 / 39 类 / 264 事件 |
| T09 | C-03 | {python} -m codist.ledger verify --payload-limit | 0 | 0 | 封套 11 字段 / 39 类 / 264 事件；payload 上限 4096 字节 |
| T09 | C-04 | {python} -m unittest tests.test_ledger_head | 0 | 0 | ... / ---------------------------------------------------------------------- / Ran 3 tests in 0.256s |
| T09 | C-05 | {python} -m codist.ledger verify --full | 0 | 0 |  |
| T10 | C-01 | {python} -m unittest tests.test_plan | 0 | 0 | 已写入 docs\PROGRESS.md / 已写入 docs\PROGRESS.md / docs\PROGRESS.md 与派生结果一致 |
| T10 | C-02 | {python} -m codist.plan --check | 0 | 0 | docs\PROGRESS.md 与派生结果一致 |
| T10 | C-03 | {python} -m codist.drawing check drawings/DRW-0002.md | 0 | 0 | pass |
| T10 | C-04 | {python} -m codist.prd_revision scan | 0 | 0 | pass / historical: 2 张已收口图不追溯（REQ-37 / A5 D4） /   DRW-0011 rev1 钉 PRD-0001 rev17（最新 rev33） milestone=M3 closure=milestone.closed changed=AC- |
| T10 | C-05 | {python} -m unittest tests.test_doctor | 0 | 0 | ....................... / ---------------------------------------------------------------------- / Ran 23 tests in 0.110s |
| T10 | C-06 | {python} -m codist.portability check --all | 0 | 0 | 清理 0 处，冻结 74 处 |
| T10 | C-07 | {python} -m codist.sources check --prd prd/PRD-0001.md | 0 | 0 | codist：全部章节都有判定 |
| T10 | C-08 | {python} -m codist.ledger verify --schema | 0 | 0 | 封套 11 字段 / 39 类 / 264 事件 |
| T10 | C-09 | {python} -m codist.scope_drift check --diff tests/fixtures/scope-drift/import-only.diff --drawing drawings/DRW-0001.md --task T01 | 0 | 0 |  |
| T10 | C-10 | {python} -m codist.prd check prd/PRD-0001.md | 0 | 0 | [ /   { /     "code": "E_PRD_CONTRACT_DEBT", |
| T10 | C-11 | {python} -m codist.drawing check --require-checks drawings/DRW-0002.md | 0 | 0 | pass |
| T10 | C-12 | {python} -m unittest tests.test_contract_e2e | 0 | 0 | .............. / ---------------------------------------------------------------------- / Ran 14 tests in 49.915s |
| T10 | C-13 | {python} -m unittest tests.test_declaration_model tests.test_declaration_at2 tests.test_ownership tests.test_decision_record tests.test_contract_checklist | 0 | 0 | .................................................................................................................. / ----------------------- |
| T10 | C-14 | {python} -m unittest tests.test_prd_revision tests.test_drawing_relations tests.test_doctor tests.test_portability | 0 | 0 | ...........................................................................................................................................  |
| T10 | C-15 | {python} -m unittest tests.test_ledger_schema tests.test_ledger_head tests.test_prd_checks tests.test_sources tests.test_anchor_baseline | 0 | 0 | C:\Users\cui\AppData\Local\Temp\tmpspke1bjg\reqdiscuss\demo\coverage.json：3 个锚点，其中 0 个保留原判定 / demo：全部章节都有判定 / C:\Users\cui\AppData\Local\Tem |
| T10 | C-16 | {python} -m unittest tests.test_negative_cli.NegativeCliTest.test_install_clean_env_has_no_skips | 0 | 0 | . / ---------------------------------------------------------------------- / Ran 1 test in 22.597s |
| T10 | C-17 | {python} -m unittest discover -s tests -t . | 0 | 0 | OK (rerun after cli_exit fixture update) |
| T10 | C-18 | {python} -m codist.doctor --json | 0 | 0 | {"interpreter": "ok", "package": "ok", "repository": "ok", "credentials": "set", "host": "ok", "missing": [], "skipped": []} |
| T10 | C-19 | {python} -m codist.milestones check | 0 | 0 |  |
| T11 | C-01 | {python} -m unittest tests.test_owner_handover_data | 0 | 0 | ........ / ---------------------------------------------------------------------- / Ran 8 tests in 1.320s |
| T11 | C-02 | {python} -m unittest tests.test_ownership tests.test_owner_handover tests.test_scope_drift_owners tests.test_drawing_schema | 0 | 0 | ................................................................. / ---------------------------------------------------------------------- / |
| T11 | C-03 | {python} -m codist.drawing check drawings/DRW-0002.md --require-checks | 0 | 0 | pass |
| T12 | C-01 | {python} -m unittest tests.test_negative_cli.NegativeCliTest.test_milestone_not_ready_is_coded | 0 | 0 | . / ---------------------------------------------------------------------- / Ran 1 test in 0.310s |
| T12 | C-02 | {python} -m unittest tests.test_drawing_relations | 0 | 0 | ................................. / ---------------------------------------------------------------------- / Ran 33 tests in 0.276s |

结尾：本稿 **rev26** `drawing_hash = 89c02af6a951a370c2d8b2e083148669d12188ead46cd1f5146956cbedfec4fa`（前 8 位 `89c02af6`）；逐命令完整输出在 `dispatch/A1-DRW-0002/run/dryrun/*.out`。
