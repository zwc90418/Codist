# M2 第 8 轮报告（fix-round-2026-11-04a）

> **结论先行**
>
> - **M2 没有“彻底收口”，停在只有 operator 能定的问题上**（详见 `dispatch/M2/round-2026-11-04a-blocked.md`）：① `E_ENTRY_CROSS_AUTHORITY` 只允许两个属主（`created_by` + 一个字符串 `resolution_by`），`DRW-0007/0008/0010` 的入口忠实串起 3–7 个任务的模块，没有不缩声明的合规路；`DRW-0003` 有一条**改图语义的 ref 路**，要 operator 点头。② `DRW-0002` rev22 被三道门连拒（scope 门 / AC 覆盖 / 首次注册新 revision 必须 `@4`），补丁版注册不了。**没有写第 2 条 `milestone.closed`**。
> - **已落地**：P0 两件工具（`discover` 证据口径 + `codist.drawing audit` 只读体检单）；`DRW-0009` rev2（audit **4 → 0**，seq117/118）、`DRW-0004` rev3（audit **22 → 0**，seq119/120）。账本 116 → **120**，只追加 4 条，seq108/seq111–116 一字未动。
> - **codex 共五轮复审（round8 → 8e），抓到的 P1 全部逐条修完**：discover 覆盖口径的方法名/子目录/同名遮蔽/glob/绝对路径/`load_tests` 等 6 类误放行（最终收窄到“纯点号模块 + `-t .` + 包链 + 无 `load_tests` + 大小写精确”这一可证形态，其余保守误拒见 §5.5 与 `docs/DRAWING-CODES.md` §8.16）、audit 漏跑装配层与缺检查器静默（“体检假绿”）、DRW-0004 T05 收据缺失、`resolution_by` 扩数组其实是放宽、rev22 还差 `@4` 门。全量最终 **1214 tests OK**；**最后一轮没有复评收据**（见 §5.4/§5.5），这是本轮明确的缺口，不当作已关闭。
> - **M2 的 AC 证据面**：22 条 command 型 AC **每条都至少被一个认领任务真跑过**（AC-55 是 manual）；按严判层“**每个**认领任务都要跑”口径还有 **8 条 AC / 17 个 (图,任务)**，全部落在那 4 张没升上去的图里。
> - **没有伪造、没有硬注册**：`DRW-0002` 的工作树改动已 `git restore` 回滚、账本无事件；4 张未升级的图**没有开始动**（不留半张图）。

## 1. 每张图的 findings 前后对比

| 图 | 升版前（按 `@4` 体检） | 升版后 | 状态 | 账本 |
|---|---|---|---|---|
| DRW-0003 | @2 rev13：**43**（NO_REQ 25 / AC 5 / CROSS 8 / E2E 2 / STEP 1 / WIRING 2） | —— | **blocked**（B-1） | 未动 |
| DRW-0004 | @2 rev2：**22**（NO_REQ 16 / AC 5 / CROSS 1） | @4 rev3：**0** | **已注册** | override 119 / validated 120 |
| DRW-0005 | @4 rev5：0（本轮未动） | 0 | 已注册（历史） | seq115/116 |
| DRW-0007 | @2 rev2：**29**（NO_REQ 17 / AC 7 / CROSS 5） | —— | **blocked**（B-1） | 未动 |
| DRW-0008 | @2 rev2：**26**（NO_REQ 16 / AC 2 / CROSS 7 / WIRING 1） | —— | **blocked**（B-1） | 未动 |
| DRW-0009 | @2 rev1：**4**（NO_REQ 3 / WIRING 1） | @4 rev2：**0** | **已注册** | override 117 / validated 118 |
| DRW-0010 | @2 rev2：**23**（NO_REQ 12 / AC 3 / CROSS 5 / E2E 1 / STEP 1 / WIRING 1） | —— | **blocked**（B-1） | 未动 |
| DRW-0002 | @2 rev21（未动） | rev22 试改被拒（三道门） | **blocked**（B-2），工作树已回滚 | 未写事件 |

“升版前”数字来自 `dispatch/M2/audit/<图>.before.json`（对 `44ce146` 原文按 `@4` 体检；生成方式见 `.tmp-before.py`，结果可复现）。4 张 blocked 图里 **CROSS 之外的 35/24/19/18 条都能按已授权的方式修**，卡住的只有多属主声明。

## 2. 做了什么

1. **`discover` 证据口径（P0-1）**：整仓 `unittest discover` 覆盖它 `-s/-t/-p` 范围内能发现的用例。判据（`docs/DRAWING-CODES.md` §8.16）：`discover` 必须是 `-m unittest` 后第一个位置参数；步骤只许带 `-s/-t/-p`（`-k`/`-f` 一律拒：收窄或截断执行）；`-s`/`-t` 必须是**真实且互相包含的目录**；目标必须**恰好一个**、不带会改变收集范围的选项；来源文件由读取层按**导入边界**解出（包优先、非包目录不可穿、`..`/盘符拒绝），且严格落在 `-s`/`-t` 之内、中间目录都是包、basename 匹配 `-p`。**拿不到来源文件/目录事实时一律不认覆盖**——方法名/类名冒充文件名、同名无关文件、非包目录、`-t` 指向文件、多目标、范围外、`-v discover`、单模块步骤冒充整仓 discover 全都不算。`tests/test_deliverable_trace.py::DiscoverCoverageTest` **25 条**锁住（含 codex round8/8b/8c/8d/8e 的原复现与保守护栏）。
2. **`codist.drawing audit`（P0-2，只读）**：`{python} -m codist.drawing audit <id|path> [--json]`，把**版本门**按 `@4` 打开（块与 `drawing_hash` 不动），跑结构/标识/装配（声明闭集、八问、裁决、关系）/语义（追溯、架构、接线、步骤、严判、产物闭包）/PRD 一致性；版本门**贯穿**结构、声明闭集、任务合同、语义层与引用层（`as_if_version` 一路传到底），只排除注册态（revision 单调性、里程碑门与 scope 划分、属主物化、dry-run、签名）。预期检查器加载失败**直接报错**，不会给一份“少了检查”的干净报告。输出 `{drawing,revision,schema,as_if_schema,path,findings[]}`。`docs/DRAWING-CODES.md` §8.17，`tests/test_drawing_audit.py` **18 条**（只读字节快照含每个 `*.rev*.json`；`@1` 声明闭集、缺检查器、合法 `produces` 三组对照；`AUDIT_CHECK_MODULES` 与 `CHECK_MODULES` 的差集锁）。
3. **两张图真升级并注册**：`DRW-0009` rev2（D-01/D-02 补 `req_refs:["REQ-67"]`、T01 加 C-02 真跑 EP-01 的 invoke）、`DRW-0004` rev3（8 个交付物按真实承载补 `req_refs`、T01/T03/T05 加 C-06…C-10 真跑 AC-92/93/94 的 `verify.cmd`、EP-01 加 `resolution_by:"T01"` 表达“解析归 T01、行为归 T03”）。每张：先写 dry-run rev 段与 `reviews/<图>.rev<N>.md`，supervisor 签收（`confirmation.at` 在两者落盘之后），再一条 override、一次注册、复跑幂等。
4. **codex round8 的 P1 修复**（见 §5）：discover 误放行、audit 假绿、T05 收据缺失，外加两条判断修正与三条 P2/P3。

## 3. 停在哪（要 operator 定的事）

| 代号 | 卡在哪个对象的哪条规则 | 选项 |
|---|---|---|
| **B-1a** | `DRW-0003` EP-01：4 类跨属主符号实际由 DRW-0002 的 `codist.drawing check` / `codist.prd_revision scan` 行使，可改 `ref{DRW-0002,21,EP-01/EP-02}` + `resolution_by` 数组，EP-01 只留 T02+T05、EP-02 只留 T02+T01；代价是把跨属主边从原链上改成引用入口（**改这张图记录调用链的方式**） | 授权就做（一张 override），否则走 C |
| **B-1b** | `DRW-0007/0008/0010`：跨属主符号是同一条**本图** CLI 的内部调用，没有外部入口可引；`E_ENTRY_CROSS_AUTHORITY` 只允许两个属主 | ①扩契约（`resolution_by` 数组）——codex 判定这是**放宽 REQ-58/AC-74 的属主上限**，需需求授权 + 契约版本化；②认账留 `@2`（M2 的“全 `@4`”顺延 8b） |
| **B-2** | `DRW-0002` rev22：scope 门（REQ-73 归 M2）→ 删了会 `E_TRACE_EMPTY`/`E_TRACE_AC_UNCOVERED` → 最后还有 `E_CHECK_MISSING /schema`（首次注册新 revision 必须 `@4`） | 并入将来一次获授权的完整升版（推荐），或继续开着（TODO 有 owner/到期） |

因此 **M2 重收口（P3）没有做**：4 张图还在 `@2`，此时写新的 `milestone.closed` 会把“未彻底”冻结成既成事实，还要再要 override 才能继续。M2 的 `event_digest_matches` 仍是 `false`：seq108 存的是 `568d71b3…`，本轮开工时重跑是 `be1a5022…`，两张图注册后再重跑变成 `5f629e7a…`——每注册一张图都会改证据摘要，所以“把摘要对齐到当日证据”只能在全部升版做完之后做一次。

> 时间戳事实（不阻塞）：授权记录写 `operator@2026-11-03T22:00+08:00`；实际事件时间是 `13:50:06.781Z`（北京 21:50:06）与 `14:01:28.792Z`（22:01:28），第一条早于引用字符串里的时刻。`capability_ref` 按指令逐字保留。

## 4. override 序号与账本预算

| 图 | override seq | validated seq | `scope` | `capability_ref` |
|---|---|---|---|---|
| DRW-0009 rev2 | **117** | **118** | `{"drawing_id":"DRW-0009","revision":2}` | `operator@2026-11-03T22:00+08:00:authorize-round8-m2-close#milestone-override` |
| DRW-0004 rev3 | **119** | **120** | `{"drawing_id":"DRW-0004","revision":3}` | 同上 |

授权 7 条图 override + 1 条重收口；**已用 2 条 override + 2 条 validated，剩 5 条 override 与重收口未用**。两个 override 的 payload 只有 `reason` / `capability_ref` / `scope`，actor 是 `{"role":"supervisor","id":"operator"}`。账本 116 → **120**，只追加；`ledger verify --full` exit 0。

## 5. codex 轮次与处置

### 5.1 round8（只读复审：P0 工具、两张已注册图、B-1/B-2 的技术判断）

结论原文：`能否收口：不能（P1 未处置）`；P1 三条、P2 四条、P3 两条。逐条处置：

| # | round8 条目 | 处置 | 状态 |
|---|---|---|---|
| P1-1 | discover 把“可能的文件路径”当成实际发现证据：`tests.test_layers.LayersTest.test_archived_head_hit_uses_zero_full_reads` 被 `-p test_arch*.py` 误判为覆盖；非包目录同样误放行 | 改成 `_target_file`：只认**恰好两段**点号模块或**范围内直接**的 `.py`，方法名/中间目录一律不认；文档 §8.16 改口径（“全绿不证明指定 AC 被收集”）；加 3 条反例（含 codex 原复现） | **已修** |
| P1-2 | audit 漏跑装配层：`declarations.round8_unknown` 在 audit 是 `[]`、正式 check 报 `E_DECL_UNKNOWN`（体检假绿） | audit 改跑 `declarations`/`checklist`/`decision`/`drawing_relations`（只排除 `prd_revision`/`ownership`），并**不再改块**（改用 `as_if_version` 进门，`drawing_hash` 不变）；加 `E_DECL_UNKNOWN`、缺 checklist、差集锁三组对照测试；§8.17 写明“audit 0 ≠ 注册一定过” | **已修** |
| P1-3 | `dispatch/DRW-0004/T05/receipt.md` 不存在，注册时把不存在的文件当证据；AC-92/93/94 的断言窄于 AC 原文 | 补真收据（4 条命令实测 + 逐条断言 + 未验分句）；`test_drawing_reopen` 1 → 5 条（预算、scope/凭据/理由三缺一、冻结与精确重放）、`test_drawing_lifecycle_e2e` 补冻结断言；REQ-74 三条**实现**缺口（重开取回写权、repair/fix-only 限制、写权回收）入 TODO（owner=DRW-0004 下次升版，到期=M2 收口复核前） | **收据已补；实现缺口入账** |
| P1-4 | 把 `resolution_by` 扩成数组不是“纯表达力补齐”，是放宽 REQ-58/AC-74 的属主上限；且不能直接复用 `_resolution_issue`（只看直接边）；DRW-0003 有 ref 路 | 接受：blocked 改写成 B-1a（0003 的 ref 路，要 operator 点头）/ B-1b（3 张图只能扩契约或认账），并写明扩契约需要需求授权与契约版本化、要按整条可达链核属主 | **已改判断** |
| P1-5 | rev22 还有第三道门：首次注册新 revision 必须 `@4`；只删 scope/豁免 scope 仍注册不了 | 接受：blocked B-2 写成三道门，结论“并入将来完整 `@4` 升版”；工作树已回滚 | **已改判断** |
| P2-1 | audit 没传 `prd_versions`，`prd_registered(PRD-0001,14)` 被误报 | audit 传 PRD registry 版本集合；DRW-0003 的体检从 44 → **43**（唯一变化就是那 1 条假阳性） | **已修** |
| P2-2 | 只读测试抓不到既有产物被覆盖（只比账本/REGISTRY/文件名） | 快照改成“每个 drawings 文件的 (名字, 字节哈希)”，CLI 路径也覆盖 | **已修** |
| P2-3 | “不得带任何选项”与实现不一致（`-v`/`-f` 是噪声旗标） | 文档改口径（“不得带会改变收集范围的选项”），加 `-v` 目标测试 | **已修** |
| P2-4 | `--help` 不是接线执行证据（EP-01 的 W-02…W-04） | 存量问题，不在本次升版范围：入 TODO（owner=DRW-0004 下次升版） | **入账** |
| P3-1 | 报告把事件时间概括成 `14:xxZ` 不准确 | 报告/blocked 写精确时刻 | **已修** |
| P3-2 | 报告里出现本机证据路径 | 改成“仓库外评审证据（round8-codex.md）”，不写机器路径 | **已修** |

### 5.2 round8b（P1 修复后的复评）

结论原文：`能否收口：不能（P1 未处置）`。它确认 round8 的三条 P1 里 **P1-3 已关闭、P1-1/P1-2 只部分关闭**，并指出两处新面。逐条处置：

| # | round8b 条目 | 处置 | 状态 |
|---|---|---|---|
| P1-1 | discover 仍会误放行：`test_arch_drivers.LayerTest`（类名）被拼成 `LayerTest.py`，在 `-p *ay*.py` 下算覆盖 | 改成“来源文件由读取层解出”：`drawing.test_target_resolver(root)` 按**最长前缀**命真实文件并给出包边界事实，纯函数只消费这些事实；解不出来不认。`_discoverable` 校验中间目录都是包；新增纯函数层与 resolver 事实两组测试 | **已修** |
| P1-2 | audit 仍漏检：`@1` 的声明闭集被声明版本挡掉；检查器加载失败静默跳过 | `as_if_version` 一路传到 `declarations.check` / `check_task_contracts` / `check_references`；`AUDIT_CHECK_MODULES` 里任一检查器加载不到就 `RuntimeError`（CLI exit 3）。新增 `@1` 声明闭集、缺检查器两组测试 | **已修** |
| P2-1 | audit 对合法 `produces` 仍按旧版本报 `E_FIELD_UNKNOWN` | 任务合同的版本门也吃 `as_if_version`；新增“`@2` 块 + 合法 produces 不报 `E_FIELD_UNKNOWN`”测试 | **已修** |
| P2-2 | “缺 checklist”测试没测到 checklist 检查器 | 改成结构合法、只把 `declarations.checklist` 置空，精确断言 `E_CHECKLIST_MISSING` | **已修** |
| P2-3 | 四份阶段文档仍留旧结论；报告说 `--help` 欠账已入 TODO 但没入 | 设计 §8、评审 §5、HANDOFF §1.4 全部改成 codex 的判定（扩数组=放宽、需需求授权+契约版本化；B-2 三道门）；TODO 补 `--help` 欠账（owner/到期）；blocked 的 and/or 统一 | **已修** |
| P3-1 | 收据把“只接受已注册 `(id, rev)`”写成已被断言 | 补 `test_close_only_accepts_a_registered_revision`（未注册 revision 收口被拒） | **已修** |
| P3-2 | `drawing_schema` 注释与 `as_if_version` 实际行为不符 | 注释改成“替换整道版本门”；`check_structure` 文档同步 | **已修** |

codex 侧的复跑限制：它处在只读沙箱里，`py` 不可用、临时目录不可写、账本锁拿不到，所以它跑出的 `1190 tests / 5 failures / 574 errors` **不是**本轮回归结论；本轮自己的全量是 **1206 tests OK**（命令与输出见 §7，可复核）。

### 5.3 round8c（round8b 两条 P1 的残留处置）

结论原文：`能否收口：不能（P1 未处置）`——**P1-2 已关闭**（`@1` 声明闭集、缺检查器、`produces` 三组复现全部按预期），**P1-1 只部分关闭**：来源解析与 discover 范围判定还有三处误放行（同名文件遮蔽、`-t` 指向文件、`.py` 分支 `..` 越根）与一处误拒（单段模块名）、一处既有残留（`-f` 被当噪声）。逐条处置：

| # | round8c 条目 | 处置 | 状态 |
|---|---|---|---|
| P1-1a | 最长文件前缀不等于实际来源：`tests/test_arch_drivers/LayerTest.py` 与 `tests/test_arch_drivers.py` 并存时连到无关文件 | 改成**导入边界**解析：逐段走，包（`<名>/__init__.py`）优先于同名模块，命中 `.py` 即来源文件，非包目录不可穿 | **已修** |
| P1-1b | `-t` 指向文件 / `-s` 在 `-t` 之外仍算覆盖（真实 CLI 直接报错） | `TargetResolver` 增加 `is_directory` 事实；`-s`/`-t` 必须真实存在且 `-s` 在 `-t` 之内，来源文件必须**严格**在 `-s` 内 | **已修** |
| P1-1c | `.py` 路径分支允许 `..` 越根 | 路径组件统一校验：`..`、绝对路径、盘符一律拒；解析结果必须是根内真实文件 | **已修** |
| P1-2 | `@1` 声明闭集 / 缺检查器 | 上一轮已修，round8c 复核**关闭** | 关闭 |
| P2-1 | 单段模块名被误拒（`test_arch_schema` + resolver 根 `tests`） | 导入边界解析支持单段（根下同名 `.py`）；生产根是仓库根，`tests.xxx` 仍按包走 | **已修** |
| P2-2 | `-f/--failfast` 仍被当噪声剥掉 | 从 `UNITTEST_NOISE` 移除：它会让第一个失败之后的用例不执行，必须进签名；discover 覆盖分支因此拒带 `-f` 的步骤/目标 | **已修** |
| P3 | TODO 旧条目把 0003 与另三张图合写、测试数量过期 | TODO 第 8 轮段改写（0003 的 A 路单独写、测试数改 17/18/1206），与 blocked 一致 | **已修** |

round8c 的沙箱同样跑不了全量（`1196 tests / 5 failures / 578 errors`，临时目录与账本锁阻塞）；新一轮自己的全量是 **1206 tests OK**。

### 5.4 round8d（round8c 三处误放行的残留处置）与“为什么停在这里”

结论原文：`能否收口：不能（P1 未处置）`——三个原样复现（同名遮蔽、`-t` 指向文件、`.py` 带 `..`）都拦住了，但翻出 4 处新面：`.py` 路径形式仍绕过导入边界、`-p` 的字符类被当“可选段”删掉、`-s /` 被归一化成 `.`、`-s` 在 `-t` 之下时没验起始目录可导入；另有 2 条误拒（字符类正例、包目标）。逐条处置：

| # | round8d 条目 | 处置 | 状态 |
|---|---|---|---|
| P1-1 | `.py` 路径形式绕过导入边界（被同名模块遮蔽） | **不再认路径形式目标**：unittest 会把路径再转成模块名导入，来源可能被遮蔽；AC 请写点号模块名，否则用显式步骤 | **已修（改为保守拒绝）** |
| P1-2 | `-p '[!t]*.py'` 的方括号被 `_OPTIONAL_SEGMENT` 删成 `*.py` | `command_key(..., declared=...)`：只有声明式命令（`invoke`/`e2e`）才去可选段，步骤命令与 AC 的 `verify.cmd` 原样保留（`[]`/`?` 是 glob） | **已修** |
| P1-3 | `-s /` 被 `rstrip("/")` + 空串归一化成 `.` | `_normalize_directory` 先判绝对路径/盘符再剥尾分隔符 | **已修** |
| P1-4 | `-s tests/fixtures -t .`（起始目录不是包）仍算覆盖 | `TargetResolver.is_package` + `_start_importable`：`-s` 在 `-t` 之下时每层都必须是包；`start == top` 不要求 | **已修** |
| P2-1 | 字符类正例被误拒 | 同 P1-2（模式原样保留） | **已修** |
| P2-2 | 包目标（`tests` 作为目标）被拒 | 保留保守拒绝：包没有单一来源文件，**记入口径限制**（见下） | **不修（保守）** |
| P3 | 报告声称“17 条含三个原复现”过满 | 补真实回归用例：路径形式、绝对 `-s`、非包起始目录、字符类正负例、`load_tests`；`DiscoverCoverageTest` 现 **21 条** | **已修** |

另加一层保守硬化（round8 P1-1 的原始提醒）：来源文件里出现 `def load_tests` 时也**不认** discover 覆盖——它会改写/过滤收集集合，纯函数层证明不了“这条 AC 真被收集”。

**为什么停止再跑 codex**：discover 覆盖口径连续四轮（8/8b/8c/8d）每轮都被抓出新的边界情况，每修一次都更保守；第 4 轮之后剩下的已知问题**只有误拒**（路径形式目标、包目标、namespace 包、`load_tests` 模块），全部是“宁可不认”的方向，不会把没跑的测试算成跑过。第 5 轮复评没有做——这是本轮明确的缺口，写在这里而不是藏起来：**codex 的最后一轮结论仍是“不能收口”，其中列出的 P1 全部有对应修复与回归测试，但没有复评收据**。

### 5.5 round8e（discover “误放行”清零）与最终口径

结论原文：**还有 6 类误放行**（包级 `load_tests`、模块级 `load_tests` 漏检、类/方法属性未验证、`-t` 改变导入名、Windows 大小写、`./` 前缀被擅自归一化），口径限制也没写准；没有新 P2/P3。处置不是继续打补丁，而是**把规则收窄到“可证”的那一种形态**：

| 收窄点 | 处置 |
|---|---|
| 类/方法属性段 | 命中 `.py` 后若还有剩余段 → **不认**（属性是否真被 collect 不可证） |
| 包级 / 模块级 `load_tests` | 读取层检查**整条链**（模块 + 途经的每个 `__init__.py`），出现 `load_tests` 字样（函数/赋值/别名）就不认；读不出来也不认 |
| `-t` 不是仓库根 | `_discover_scope` 直接拒（导入名会变，与 AC 的模块身份对不上） |
| Windows 大小写 | 逐段按**真实目录项**匹配（`os.listdir`），不再用大小写不敏感的 `Path.is_file()` 证明可导入 |
| `./` 前缀 / 路径目标 | 目标串按原样校验，不替调用者归一化；路径形式一律不认 |
| 包目标 / namespace 包 / 大小写不匹配的 `-p` | 保持**保守误拒**，写进 §8.16 的“已知口径限制”，要求显式步骤 |

`DiscoverCoverageTest` 现 **25 条**（含 round8e 的 4 条新反例）。全量 **1214 tests OK**。这是本轮的最终口径：**只认“纯点号模块 + `-t .` + 包链 + 无 `load_tests` + 大小写精确”**，其余一律要求显式步骤；不再有已知的误放行方向，代价是若干保守误拒。

## 6. 验收判据逐条（§6 的要求，逐条自跑）

| # | 判据 | 结果 |
|---|---|---|
| 1 | 6 张 M2 图 + DRW-0002 在新 rev 下 `--stage full --require-checks` 全 `[]` | **部分**：`DRW-0009` rev2、`DRW-0004` rev3 全 `[]` 且幂等；其余 4 张**未升版**（B-1），`DRW-0002` rev22 注册不了（B-2） |
| 2 | `audit` 对 M2 的 7 张图全 0 findings | **部分**：`DRW-0005` / `DRW-0004` / `DRW-0009` 为 0；`DRW-0003/0007/0008/0010` 分别 43/29/26/23（全部 `@2`，差在 B-1） |
| 3 | M2 的 23 条 AC 每条都被认领任务的步骤执行 | **两种口径分别成立/未成立**：22 条 command 型 AC 都至少被一个认领任务真跑过（AC-55 是 manual）；严判层“每个认领任务都要跑”口径下仍有 8 条 AC / 17 个 (图,任务)，都在未升版的 4 张图里 |
| 4 | `closure check --milestone M2` `ok:true`、`gaps:[]`、`event_digest_matches:true` | **前两项成立、第三项不成立**：`ok:true`、`gaps:[]`，但 `event_digest_matches:false`（没做重收口，见 §3） |
| 5 | `ledger verify --full`、`plan --check`、`claims check`、`sources check`、`portability check --all` 全 exit 0 | **成立**（逐条见 §7） |
| 6 | 9 张图 `--stage list` 全 pass；全量测试全绿 | **成立**：9 张图全 `[]`；`Ran 1210 tests OK` |
| 7 | 账本只新增 15 条（6+6+1+1+1） | **未按满额**：只用了授权子集 **4 条**（2 条 override + 2 条 validated，seq117–120）；剩余 5 条 override 与重收口未用（因为 B-1/B-2 卡住） |
| 8 | codex 只读复审无未处置 P0/P1 | **未完全成立**：round8/8b/8c/8d/8e 共 5 轮；最后一轮（round8e）判“不能收口”，其中 6 类误放行已在轮末收窄口径后全部关闭并加回归测试，但**没有第 6 轮复评收据**；剩余已知问题只有保守误拒（§5.5/§8.16 已写入口径限制） |

## 7. 提交清单

| 提交 | 内容 |
|---|---|
| `21352a0` | P0：`discover` 证据口径 + `codist.drawing audit`（`drawing.py`、`drawing_selfproof.py`、`drawing_audit.py`、测试、allowlist、`docs/DRAWING-CODES.md`） |
| `d51b046` | DRW-0009 rev2 注册（图/产物/REGISTRY/账本 2 行/dry-run/评审/PROGRESS） |
| `02b4b47` | DRW-0004 rev3 注册（同上） |
| `fa066dc` | round8 P1/P2/P3 修复：discover 反例、audit 装配层、T05 收据、prd_versions、只读快照、文档同步、blocked/报告/体检证据 |
| `4b82af9` | round8b P1 修复：resolver 事实层（discover）、`as_if_version` 贯穿与缺检查器报错（audit）、文档/欠账同步 |
| `b41b68e` | round8c P1 修复：导入边界解析、`-s/-t` 目录事实、`..` 阻断、单段模块名、`-f` 进签名 |
| 本轮最后一个提交 | round8d 修复：路径形式目标保守拒绝、`command_key(declared=)` 保留 glob、绝对 `-s` 拒绝、起始目录包校验、`load_tests` 不认、报告/文档同步 |

## 8. 可复核收据（当次命令 + 关键输出）

| 命令 | 结果 |
|---|---|
| `py -m codist.drawing audit DRW-0005 --json` | `findings: []`、`as_if_schema=codist/drawing@4`、exit 0 |
| `py -m codist.drawing audit DRW-0009 --json` | 改前 4 → 改后 `[]`、exit 0 |
| `py -m codist.drawing audit DRW-0004 --json` | 改前 22 → 改后 `[]`、exit 0 |
| 4 张 blocked 图的体检（`dispatch/M2/audit/*.before.json`） | 43 / 29 / 26 / 23（`@2` 原文按 `@4` 体检） |
| `check --stage full --require-checks --json`（DRW-0009、DRW-0004 各两次） | `[]` / `[]`，事件数分别保持 118、120（幂等） |
| 9 张图 `--stage list --json` | 全 `[]`、exit 0 |
| `py -m unittest discover -s tests -t .` | `Ran 1214 tests` / `OK`（1166 → 1214：discover 25、audit 18、reopen 6、e2e 断言在内） |
| `py -m codist.ledger verify --full` | exit 0（120 条） |
| `py -m codist.closure check --milestone M2 --json` | `ok:true`、`gaps:[]`、`digest=5f629e7a…`、`event.seq=108`、`event_digest_matches:false`（**没有** append，收口留给下一轮） |
| `py -m codist.plan --check` | `docs/PROGRESS.md 与派生结果一致`，exit 0 |
| `py -m codist.claims check` / `sources check --prd prd/PRD-0001.md` / `portability check --all` | exit 0 / exit 0 / `清理 0 处，冻结 69 处` exit 0 |
| M2 的 AC 执行面 | 22 条 command 型 AC 都至少被一个认领任务真跑过（AC-55 是 manual）；严判层口径下 8 条 AC / 17 个 (图,任务) 未执行，全在 4 张 blocked 图里 |

## 9. 下一轮从哪继续

1. 拿到 B-1 的决定：若 A，按 `DRW-0003` 重接入口/接线 → audit 0 → 一条 override；若 B，先出需求/契约授权，再改工具与三张图；若 C，只做文档认账。
2. 拿到 B-2 的决定：并入 `DRW-0002` 的下一次完整 `@4` 升版（一条 override + 一次注册）。
3. 上述都完成后，再跑 `closure check --milestone M2` 与 `closure confirm`（届时才写新的 `milestone.closed`），核对 `event_digest_matches:true`，并把旧 seq108 标历史、不删。
4. 可复用材料：`dispatch/M2/audit/*.before.json`、`dispatch/DRW-0004/T05/receipt.md`、`.tmp-drawlib.py` / `.tmp-reg.py`（gitignore 内）。
