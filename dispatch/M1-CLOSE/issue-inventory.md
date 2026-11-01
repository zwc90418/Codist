# 当前问题排查（2026-10-24 20:10 · T01–T04 与修正轮均已复核；T05 已派工；3 条合同/需求级缺口 + R15 批次等 T07 后立即清）

> 目的：把"现在还有哪些问题"一次交代清楚。每条给现状、归宿与状态。
> 这份表只记未关闭项；已关闭项写在末尾一节，避免下次从头再查。

## 未关闭

| # | 问题 | 现状（可复核） | 归宿 | 状态 |
|---|---|---|---|---|
| 1 | rev23 两路评审判「不能收」的 5 条 p1：`forced` 后门、`created` 死类、`modified` 只认围栏、C-17/C-18 共用模块且漏 `cf6bf27`/`b097631`、`b786728` 在注册之后提交 | 原文在 `dispatch/DRW-0001/review-rev23/`；rev23 已入库但不收 | DRW-0001 **rev24** | 未修 |
| 2 | `forced` 是绕过 `writes` 的后门，可认领任意 `src/**` | T01 已让 `forced` 不在 `@2` 闭集里（出现即 `E_DECL_UNKNOWN`）；但 `scope_drift.py:304-340/425-426` 仍按 `forced` 判权 | 0002 T02 删 `forced` 判权，换 `OWNERS` | 一半 |
| 3 | 入口级测试（`test_cli_exit`、`test_scope_reverse`）没有属主 | REQ-51 只给 `tests/test_<模块>_*.py` | 0002 T02：仓库级 `OWNERS.json`（33 条） | 待 T02 |
| 4 | `created` 只对 HEAD 里不存在的路径有效；判定要 `--baseline`，不读 git | T01 的 `@2` 复验走隔离副本（`tests/test_declaration_at2.py`）；判定本体仍在 `scope_drift` | 0002 T02（拆 `ownership`） | 待 T02 |
| 5 | `modified` 只判"`+` 行是否在围栏里"，纯删除与围栏内改任意字段都能过 | 同上 | 0002 T02 | 待 T02 |
| 6 | C-17/C-18 共用 `tests.test_scope_reverse`，且清单缺 `cf6bf27`/`b097631` | rev23 回执自认 | rev24 | 未修 |
| 7 | `b786728`（代码）在注册提交 `e7c3fc4` 之后 71 秒才提交 | `git log` | rev24 | 未修 |
| 8 | `confirmation.at` 写的是"拟写盘时刻"而不是真实注册时刻 | rev23 图纸 | rev24（并由校验器写） | 未修 |
| 9 | `AC-29` 未进 0001 的 scope/traces；`milestones propose --prd` 仍退 2 | 命令实测退 2 | 0001 rev24 | 未修 |
| 10 | `AC-02`（要 M5 tick）、`AC-61`（要 M3 状态机）在 M1 无法验证 | 两条都是 manual | 收口时写 `ac_deferred[]`（AC-02→M5、AC-61→M3） | 待收口 |
| 11 | M1 的 12 条 manual AC 没有人工判定记录 | 草稿已出：`dispatch/M1-CLOSE/manual-AC-draft.md`（10 条待签 + 2 条 defer） | operator 签；记录落点 `dispatch/M1/manual.jsonl` | 待签 |
| 12 | **AC-05「拒绝本身留痕」不成立**：越权只抛 `E_CAPABILITY`，账本无 `capability.denied` | 代码只有 `rotate/verify/recover`，无 append；拒绝不写事件 | 0001 **rev24** 加 `capability.denied` | **硬阻塞** |
| 13 | M1 收口门禁 `milestone.closed` 只在 DRW-0003 | `EVENT_TYPES` 无该型 | DRW-0003（DEC-10 允许它先注册） | 待排期 |
| 14 | 干净副本 12 条依赖 `.git` 的测试失败 | `test_contract_author`×8 等 | DEC-22：到期=rev24 | 已挂账 |
| 15 | DSH 密钥轮换收据 | 泄漏的那份**至今有效**（文件 mtime 2026-10-12、指纹 `5ac65598…`）；`dispatch/M1-CLOSE/secret-rotation.md` 已填"轮换前" | 动作 operator 做，V1–V4 我补 | 等 operator |
| 16 | **`ownership#check_registration` 不在合同符号里**（`drawings/**` 出现 0 次），而 `drawing.py` 已按此名调用 | `dispatch/DRW-0002/T01/review.md` §3.1 | T02 任务书钉死 + rev15 补符号与 wiring 边 | **已定策，未入册** |
| 17 | **引导期注册自锁**：六项检查器此前不齐，任何新 `(id, rev)` 首次注册都被拒（隔离干跑实测 5×`E_CHECK_MISSING`） | 实测缺项只有 `drawing_relations`（T07）+ `prd_revision`（T05）——**不是我先前说的 T09**；六项在 **T07 收口时齐** | 是设计结果，不是缺陷；期间合同缺陷攒批，**T07 后**立即 rev15 一次入册（R15-5 写进合同） | 已更正（2026-10-24） |
| 18 | 共享测试夹具没有属主：T01 改了 `tests/drawing_support.py`（+8 行，向后兼容）被判 `E_SCOPE_DRIFT` | `scope_drift check` 实测 1 条 | rev15 登记属主；此后任务书显式授权 | 已记录 |
| 19 | 收据口径：T01 的 C 表没有 `scope_drift` 自审，越权只能事后发现 | 同上 | 此后每个任务的收据必须含 `scope_drift check` 结论 | 已定，写任务书 |
| 20 | `E_SCHEMA_UNKNOWN` 成了死码（校验器改发 `E_SCHEMA_UNSUPPORTED`） | `drawing_schema.py` 已不发旧码 | rev15：标弃用 + 退役动作 | 已挂账 |
| 21 | manual AC 记录的落点与字段合同未定义 | `dispatch/M1-CLOSE/manual-AC-draft.md` §3 给了建议形状 | T04 / 收口工具 | 待 T04 |
| 22 | `codist.doctor` 与 `dsh_bridge.credential_state` 尚未交付 | `No module named codist.doctor` | 0002 T06 | 待 T06 |
| 23 | `ownership.py` **779 行** > 图纸声明的 `ceilings.file_lines: 400`（新增文件，R1「新增或恶化阻断」） | `dispatch/DRW-0002/T02/review.md` §4.1：合同自己把三项职责塞进一个模块，`scope_drift` 又被要求压到 ≤400 | **ratchet 例外**：owner=supervisor，到期=rev15（拆 `ownership.py` + `owners_table.py`），R15-6 | 已挂账 |
| 24 | `drawing check` 不判声明合法性：`illegal-writes.md` 在 list 阶段 `pass` | 写权只在审 diff 时由 `scope_drift` 判 | 注册前"八问"必须覆盖 → T04 验收点 | 待 T04 |
| 25 | `tests/test_check_registry.py` 属主是 `DRW-0002/T01`（已收），但它的断言随检查器交付一路变化 | T02 的 C-12/C-13 两次跨任务授权改它 | rev15 改属主到 T10（R15-8） | 已挂账 |

| 26 | `ownership.py` **871 行**（T-R1 之后又涨），R15-6 的拆分必须在 rev15 注册前做完 | `dispatch/DRW-0002/T-R1/review.md` §4.1 | rev15（R15-6） | 已挂账 |
| 27 | AC-79「没有记录时注册被拒」在 `@2` 图上仍无机器判据 | T03 收据 §口径 | T04 的注册前八问兜住；rev15 定稿（G-26） | 待 T04 |
| 28 | 检查器签名已统一为 `(block, findings, root)`（F6 连带），T04–T09 任务书必须照此写 | `dispatch/DRW-0002/T-R1/review.md` | 各任务书 + rev15（R15-10） | 已定，待入册 |
| 29 | **八问与字段认领的适用面没定**：整张图没有 `checklist` 也通过；字段认领可被本图用 `contracts` 声明关掉 | `dispatch/DRW-0002/review-round3-codex.md` 第 1/2 条（我已复现） | rev15：新建 `@2` 图至少一套覆盖全图的八问 + 字段认领必开；删 `contracts` 开关 | 已挂账（G-29） |
| 30 | **10 个必填字段没有 REQ 认领**（`forbidden`、`touches` 等） | 同上第 3 条 | PRD rev12 或图纸 rev15：补认领或降级必填 | 已挂账（G-30） |
| 31 | AC-79「没有记录时注册被拒」仍无判据；原计划「交八问兜住」**不成立** | T03/T04 复核 | rev15（G-31） | 已挂账 |
| 32 | **T05 的"钉最新"收窄**：只在 `block.revision > 该图 registry 最大 revision` 时判，首次注册的新图不判「必须钉最新已确认 PRD」 | T05 任务书 §4.3（不这么收窄会让 45 个合成图纸的代码夹具全红） | rev15 定稿：首版是否也强制钉最新（G-32） | 已定策，待入册 |
| 33 | `prd_revision` 会新增对 `drawing_registry` / `prd_registry` / `ledger_store` 的调用边，而这三条不在 `architecture.wiring` 里；`changed_refs` 被 D-01 点名却不在 `authority_of` | 与 #16 同型（`ownership` 的两条） | rev15 补符号与三条边（R15-11） | 待 T05 收据确认后入册 |
| 34 | **操作员指令（2026-10-24）**：T09 后立即清 G-29/30/31 并改 `drawings/**` 与 PRD | 已更正为 **T07 收口即开**（见 #17）；批次 = rev15 + 可能的 PRD rev12，由督导写，worker 只施工 | R15 批次（T07 后第一件事） | 已入册 |
| 35 | **`dispatch/**` 里被"修改"的既有文件没有属主派生**：给 worker 派工后再回填 `dispatch/.../dispatch.md` 会报 `E_OWNER_UNKNOWN`；`docs/HANDOFF-SUPERVISOR.md` 报 `E_SCOPE_DRIFT`（全局属主是 0002/T06） | T05 的 R1 自审里由我的 `009c6db` 暴露（3 条，均已点名分开列） | rev15：给 `dispatch/**` 定属主或显式排除（R15-12） | 已挂账 |
| 36 | **`changed_refs` 的字段投影没进合同**：只比 REQ 的 `statement`、AC 的 `criterion`+`verify`，交换两个 REQ 的 `acceptance` 归属、改 `origin`/`source_refs` 都不算"变更" | codex 第 4 轮 §合同级第 2 条（我已读实现确认） | rev15/PRD rev12 明定忽略字段清单，或改比规范化后的完整内容（G-33） | 已挂账 |
| 37 | **`tests/test_prd_revision.py` 930 行** > `ceilings.file_lines: 400`；合同没有测试例外，现有 ceilings 只查形状不查实际长度 | codex 第 4 轮 §合同级第 4 条 | rev15：拆分或登记完整例外（R15-13） | 已挂账 |
| 38 | `scan` 在 `drawings/` 里一张匹配图都没有时直接 `pass/0`，连 plan 都不读；已登记但缺 md 的图也不会被发现 | codex 第 4 轮 p3 覆盖边界 | rev15 明定"空扫描"的出口与覆盖范围 | 已挂账（p3） |
| 39 | **`scan` 的输入完整性**：`scope.req_refs=[]`、缺 `prd.hash`、缺块内 `drawing_id` 时仍 pass | codex 第 5 轮 p2（历史遗留，非 R2 引入） | 挂账 G-34，到期 T10/rev15；结构权威仍是 `drawing.py`（三种图它都拒），M1 收口的 C 表同时跑 `drawing check` | 已挂账（G-34） |
| 40 | **`prd_revision.py` 455 行 > `ceilings.file_lines: 400`**（R2 后从 372 涨上来）；`tests/test_prd_revision.py` 1130 行 | 第 5 轮 p2；R2 是 fix-only，拆分要动 `architecture.modules` 与 wiring | **ratchet 例外 R15-14**：owner=supervisor，到期 rev15（拆 `_load_plan`/`_closed_milestones`） | 已挂账（R15-14） |
| 41 | plan 的 `id` 只查非空、允许前后空格；`after` 允许重复元素 | codex 第 5 轮 p3 | 挂账 G-35：rev15 复用 `milestones.MILESTONE_ID`（`M\d{1,2}`）；重复元素只重复显示前置 | 已挂账（G-35） |
| 42 | **督导口径错**：T06 任务书 §5 把盘符钉成 `[A-Za-z]:[\\/]`，必然命中 `http://`/`https://`，逼得 worker 改文档迁就规则（DSH-BRIDGE 去 scheme、HANDOFF_TWO_MACHINES 改 SSH、HANDOFF.md 改解释器说法） | codex 第 6 轮 p1-4 + 我的复现（`s:/`、`p:/` 命中） | R3 收紧为 `(?<![A-Za-z0-9_])[A-Za-z]:[\\/]` 并恢复文档；本条目防止下次再钉同类窄口径 | 已定（G-36） |
| 43 | **`drawing_checks._portable` 的盘符正则仍无左边界**：`codist.drawing check` 会把含 `scheme://` 的合法命令判 `E_CMD_NOT_PORTABLE`（实测 `_portable("… --base http://…") == False`）。这是**两个口径坑**：R3 已给 `portability.py` 加左边界，但 `drawing_checks.py` 属 T01，不在 T06 授权面 | codex 第 7 轮 p2-6 + 我的复现；同时暴露我 R3 让 worker 把 `HANDOFF-SUPERVISOR.md:131` 一句真话改成假话 | 挂账 **G-37**：rev15 在 T01 范畴给 `_portable` 加同一左边界并补正反例（URL 放行、真盘符仍拒）；R4 只恢复文档原句，不越权改该模块 | 已挂账（G-37） |
| 44 | **代码里的关键字实参会被当成明文凭据**：`with self.subTest(token=token):` 命中 `E_PORT_SECRET`。R4 曾把 `tests/test_contract_checklist.py` 整个文件冻进豁免表；R5 改为**授权一行改名**（`token` → `ref`）并删掉该条目——不改检测面 | codex 第 8 轮 p2-3 + 我的复现（命中 1 条） | 已定：**优先改调用点，不冻结整文件**；同类再现时按同一做法处理。剩余风险：`token=`/`secret=` 在代码里确实与配置赋值不可区分，只能靠命名规避 | 已定（G-38） |
| 45 | **rev15 干跑开出的 4 条偏差**：G-39 模块触达按 `path_prefix` 归并（REQ-43 要求逐模块）、G-40 干跑门禁不判"记录先于签署"、G-41 缺口清单缺稳定 id（缺口与记录一起遗漏时无对象可判）、G-42 `ratchet_exceptions` 无消费方 | rev15 干跑（codex 独立只读）第 17/18/21/24 条 | 全部登记 owner=supervisor、到期 rev16；`dispatch/M1-CLOSE/rev15-batch.md` §3 有清单 | 已挂账（G-39…G-42） |
| 46 | **DRW-0001 rev24 已注册**（2026-10-27）：五遍独立只读干跑，最终"除签前准备外无阻断"；账本 seq 62，`drawing_hash = feabbf4e…` | `dispatch/DRW-0001/dry-run.md`、`rev24/ruling.md` §6 | 已签并注册；3 条 p2 转 G-46/G-47/G-48 | 已关闭 |
| 47 | **DSH 凭据**：本机已于 2026-10-27 轮换成功（`ffabc0c5…` → `27f62973…`，V1/V3/V4 pass）。但文档记录的泄漏值 `5ac6…` 属于另一台机器，本机轮换不能让它作废 | `secret-rotation.md` §9；`docs/closure/M1.json` | 在仍持有 `5ac6…` 的机器上按 §8 轮换，或书面确认旧机退役 | 本机已轮换；旧机待 operator |
| 48 | **G-45**：DRW-0002 的 DEC-01/DEC-13 对 rev24 的旧移交描述与本稿差异 | 第五遍干跑 | owner=supervisor，到期 0002 rev16 | 已挂账 |
| 49 | **G-46**：W-07 的"HEAD 与链不符时写一条"概括与 T02 D-01 完整分支不一致 | 第五遍干跑 p2 | owner=supervisor，到期 rev16 | 已挂账 |
| 50 | **G-47**：T03 的 transaction 总称"写盘只碰 replay"过宽（C-04 写 docs、C-12 物化产物） | 第五遍干跑 p2 | owner=supervisor，到期 rev16 | 已挂账 |
| 51 | **G-48**：正文新增文件规则未注明受 DRW-0002 基线与全局属主约束 | 第五遍干跑 p2 | owner=supervisor，到期 rev16 | 已挂账 |

## 已关闭（本轮）

| 项 | 结果 |
|---|---|
| **T02 施工** | C-01…C-08 全 0，加我方追加的 C-12/C-13 收尾；523 测试 OK、0 skip；13 个本地提交、未 push；复核通过：`dispatch/DRW-0002/T02/review.md` |
| 属主判定 | `ownership.py`：六条有序规则 + AC-78 rev11 口径（模块 `path_prefix` 且该图 `modules` 声明）；`forced` 判权彻底删除 |
| `OWNERS.json` | 33 条、无重复、`reason` 全填，由任何一次 full check 物化（同内容不重写、原子替换）；换图检查不覆写 |
| `scope_drift` 拆分 | 539 → **272 行**，净减 267；既有越界用例一条不少 |
| 注册口第六项 | `ownership.check_registration` 就位；`--require-checks` 缺项里不再出现 `ownership` |
| 门禁用例的静默降级 | C-12 的 `skipTest` 被打回；C-13 用 `hidden_checker` 显式模拟缺席，负例永不跳过 |
|---|---|
| **T01 施工** | 11 条 C 全 0、470 测试绿、15 个本地提交、未 push；复核通过：`dispatch/DRW-0002/T01/review.md` |
| 声明闭集 / 版本门控 | `declarations.py`：21 键闭集、`@1` 只读兼容、`@2` 判闭集、`forced` 出闭集 |
| 注册门禁 | 账本为准、`REGISTRY` 只作索引、`E_REGISTRY_MISMATCH`、同 rev 改内容 `E_REVISION_REWRITTEN`、重验幂等 |
| 码表 | `docs/DRAWING-CODES.md`（83 行，每个码带 fix 与归属任务），从常量派生 |
| DRW-0002 rev12/13/14 | seq 58/59/60；rev12→rev13 修双路 6 条；rev13→rev14 恢复 T08 D-03 |
| 密钥泄漏面 | `.tmp-secret.txt` 未入 git、已删，`fb5b8eb` 留痕 |

## 门禁快照（本文件写时）

| 门禁 | 结果 |
|---|---|
| `prd check` | 0（23 warn，全是 `E_AC_UNREACHABLE`） |
| `sources check` | 0（234 锚点） |
| `milestones check` | 0（钉 rev11） |
| `plan --check` | 0 |
| `drawing check`（0001 / 0002） | pass / pass（rev23 / rev14） |
| `ledger verify --full` | 0（60 事件；T02 未新增事件） |
| `unittest discover` | **596 OK，0 skip**（本文件写于 T02 之后；最新是 797，见下） |

## 2026-11-01：T08 收口后的增量（上面的表未回填，以此节为准）

| 项 | 现状 | 归宿 |
|---|---|---|
| T08 交付 | 术语表判定（`E_TERM_UNDEFINED`/`E_TERM_NO_SOURCE`）、锚点基线与 `sources baseline --write`、`docs/anchors.baseline.json`（234 锚点）、`tests/test_anchor_baseline.py` 22 条 | 已完成；见 `dispatch/DRW-0002/T08/review.md` |
| AC-57 | **机器半已交付**；人工半未签：rev11 无术语表，判定惰性 | G-49；是否先补 PRD rev12 由 operator 定 |
| G-49 | 真实 PRD 无术语表 → 术语检查未生效 | supervisor，到期 PRD rev12 |
| G-50 | 码表计数写死、文档需手工同步（T08 只按 R1.2 做 29→31） | supervisor，rev16 |
| G-51 | `VERDICTS` 长期缺 `retired`，REQ-60 的 retired 判定此前不可表达 | T08 已补（含 `E_SRC_RETIRED_INCOMPLETE`）；记账 |
| 门禁快照（2026-11-01） | `unittest discover` **797 OK / 0 skip**；`prd check` 0 退出、16 warn 全 `E_AC_UNREACHABLE`；`sources check --prd` 含基线 0；其余八道全 0 | 复跑记录 |
