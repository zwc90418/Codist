# 设计意见

**建议按两轮完成 rev22 的 15 个读点迁移。rev23 使用“已注册 ARCH 快照钉住基线、独立授权钉住额度变更”的组合。** 两个验收条件要分开：rev22 对同一输入逐字比较输出；rev23 则必须证明候选即使同时修改源码、基线和 ARCH 草稿，也不能自行取得更高额度。`arch/ARCH-0001.md:409`、`docs/TODO.md:977`、`src/codist/arch_register.py:218`

**交付状态：**当前会话只有读取权限，`dispatch/C10-DESIGN/astra-design.md` 已存在但为 0 字节。报告全文如下。本次只做静态调查，未运行测试套件，也未写 Git。

## A 读盘迁移分解

保留现有对外入口的 `root` 参数。由入口按原分支装载事实，内部判定函数只接收数据。`check_context.build()` 实际返回普通字典，且会把未提供的 `events`、`registry` 转为空集合。对需要区分“读坏”“没有”“合法空集”的输入，用具名结果单独传递。不要让纯检查器拿 `ctx["root"]` 再寻址。图纸正常检查和 audit 各有一份调用表，两边都要接到同一个适配器。`src/codist/check_context.py:8`、`src/codist/drawing.py:95`、`src/codist/drawing_audit.py:107`

| 模块 | 建议迁移的函数及落点 | 必须锁住的行为 |
|---|---|---|
| `checklist`，7 处 | `plan_inputs.read_milestone_json(root: Path) -> Any` 只读 plan；新增 `checklist_inputs`（`gates / io`），提供 `read_baseline_json(root) -> Any`、`source_paths(root: Path \| None) -> list[Path]`、`read_source(path) -> str`、`read_manual_text(root, relative_path) -> str`。`drawing_inputs` 增加 `working_drawing_paths(root) -> list[Path]`，`drawing_readers` 增加 `read_working_text(path) -> str`。`plan_inputs` 增加 `first_claim_prd(root) -> dict \| None`。上述原始读取透传 I/O、解码和 JSON 异常，由原策略所在层映射。 | `_plan_data` 缺失、坏 JSON、非对象均为 `None`。能力基线保留 `(None, 原因)` 和原文案。AST 保留两遍读取、顶层 `def main`、排序及第二遍失败时仍保留模块能力。已注册图精确匹配 `(id, rev, hash)`；PRD 按路径取第一个可解析且无 findings 的块。manual 仅在 `OSError` 时返回 `([], [])`，非法 UTF-8 仍抛出。`src/codist/checklist.py:230`、`:325`、`:360`、`:390`、`:602`、`:649`、`:1146` |
| `review_model`，2 处 | `review_store.read_draft_text(root: Path, artifact: str) -> str` 接管 `_artifact_path` 的寻址和读取；`_machine_block` 改为消费文本、后缀和 kind。`_plan_milestone_ids` 复用上一行的 `read_milestone_json`。`axes` 保留 `root` 编排。 | 绝对路径原样用，相对路径相对 root；读取失败映射为 `None`。JSON 依次取 `machine`、`block`、顶层对象；Markdown 沿用各制品 parser，保持当前对返回块的取法。计划不可读时返回 `[]`，合法 ID 保持原顺序与重复项。不能直接复用 `load_editorial`，否则坏掉的 `plan.gaps.json` 会改变评审阶段。`src/codist/review_model.py:152`、`src/codist/review_model.py:169`、`src/codist/review_model.py:308`、`src/codist/plan_inputs.py:46` |
| `drawing_relations`，2 处 | 在 `drawing_inputs` 增加 `read_repo_drawing(root, drawing_id) -> dict \| None` 和 `dry_run_input(root, drawing_id) -> tuple[Path, str \| None]`。前者沿用文本 parser；后者同时返回原诊断路径。`check_relations(block, findings, root)` 作适配器，把磁盘块、注册事实和干跑文本交给 `_check_dry_run`。 | 路径、解析或 hash 不匹配时跳过非仓库图。先匹配仓库图，再读干跑记录；保留 registry 命中即返回、否则查已验证事件的顺序。首次缺文件报 `E_DRY_RUN_MISSING`；已注册重验跳过新鲜度，仍判断现有记录中的未处置缺口。`src/codist/drawing_relations.py:238`、`src/codist/drawing_relations.py:311`、`src/codist/drawing_relations.py:339`、`tests/test_drawing_relations.py:363` |
| `sources_model`，2 处 | 新增 `sources_inputs`（`spec-sources / io`）。迁入 `project_dirs(root: Path) -> list[Path]`、`document_paths(directory) -> list[Path]`，增加 `read_document_text(path) -> str`、`read_coverage_json(directory) -> tuple[bool, Any]`。保留 `document_anchors(path, project)` 兼容入口，内部调用纯函数 `anchors_from_text(path, project, text)`。`load_coverage` 在 service 解释返回值。 | 项目目录与文档分别排序。锚点继续使用项目名、`path.stem`、同文档序号和原文行号，围栏内标题忽略。coverage 要区分不存在、JSON `null`、坏 JSON、缺 `anchors`。只有不存在返回 `{}`；仅 `JSONDecodeError` 翻为原 `SourcesError`，其他读错照旧传播。保留先检查存在、随后读取的异常口径。`src/codist/sources_model.py:55`、`src/codist/sources_model.py:75`、`src/codist/sources_model.py:98`、`src/codist/sources_model.py:113` |
| `drawing_arch_pin`，2 处 | 把 `_read_arch_body` 搬到 `arch_snapshot.read_working_block(root, arch_id) -> dict \| None`；在 `drawing_readers` 增加 `read_review_bytes(path: Path) -> bytes`，透传 `OSError`。`_reviewed_drawing_bytes` 在 service 继续负责把字节绑定到本次提交，并生成原 findings。 | 第一个读点取工作稿 `arch/<id>.md`，历史 revision 仍单独走 `body_for`。第二个读点取调用方传入的被签路径，保留 `snapshot=lambda` 的惰性。一次读出的原始字节用于 UTF-8 解码、块与提交对象核对、最终返回；重编码会改变 CRLF 等字节。现有 `_read_bytes` 会吞 `OSError`，不适合替代这个读点。`src/codist/drawing_arch_pin.py:88`、`src/codist/drawing_arch_pin.py:186`、`src/codist/drawing_arch_pin.py:588`、`src/codist/drawing_arch_pin.py:613`、`src/codist/drawing_inputs.py:179` |

**新建两个 IO 模块的理由。** `checklist_inputs` 的变更来自能力盘点、源码定位和人工 AC 记录，归 `gates`；`sources_inputs` 的变更来自讨论项目布局和 coverage 文件，归 `spec-sources`。把这两类输入放进 `ledger_store` 会混淆事实来源，把它们放进 `plan_inputs` 会让计划读取层承担无关格式。图纸、计划、ARCH 工作稿的读法已有对应组件，可直接复用。各入口只装载该分支用到的数据：例如没有 infrastructure 时，原代码根本不读能力基线；`manual_ac_ids` 使用的严格 PRD loader 也不能换成声明盘点使用的宽容扫描器。`arch/ARCH-0001.md:461`、`arch/ARCH-0001.md:1268`、`arch/ARCH-0001.md:1634`、`src/codist/checklist.py:877`、`src/codist/checklist.py:1114`

**分轮与回归。**

| 轮次 | 写入边界 | 必须提交的回归证据 |
|---|---|---|
| A：`checklist` + `review_model` | 一次定下共享计划 reader、图纸工作稿文本 reader；完成 9 个读点。维持 `evaluate` 和现有测试直接导入的函数名。`review_store` 已有 1294 行基线，落点先核额度；若不能等量移出已有读取代码，可把工作稿读取单独放进 `review_inputs`（`review / io`），避免为迁移抬额度。`src/codist/evaluate.py:25`、`tests/test_code_capability_trace.py:28`、`arch/ratchet.json:204` | 复用缺失/损坏 plan、真实能力盘点、已注册工作稿被改写和 fallback 用例。补坏 gaps + 好 plan、AST 第二遍失败、坏 PRD 后有好 PRD、manual 坏 UTF-8 与坏 JSONL 行号。对真实图纸/PRD/ARCH 留同一输入的迁移前后完整输出，比较 findings、顺序、文案及退出码。`tests/test_contract_checklist.py:309`、`tests/test_code_capability_trace.py:70`、`tests/test_review_model.py:107`、`tests/test_review_model.py:163` |
| B：另三个模块 | 复用 A 的文本 reader；完成 6 个读点以及同职责的 `glob/iterdir/exists`。两轮串行，rev22 统一登记新增模块及归层，最后用静态断言检查五个 service 的文件访问、用纯数据调用检查器。`src/codist/sources_model.py:59`、`src/codist/drawing_relations.py:396`、`arch/ARCH-0001.md:409` | 复用干跑首次/重验、项目同名锚点、ARCH 正文篡改与真实已注册图用例。补不可解码的 dry-run、coverage 缺失与 `null`、被签字节 CRLF、错误路径和块不一致。再用两个 root 连续调用，并在同一 root 替换文件后重验，防止全局缓存串根或陈旧。`tests/test_drawing_relations.py:200`、`tests/test_drawing_relations.py:385`、`tests/test_sources.py:105`、`tests/test_drawing_arch_pin.py:189`、`tests/test_drawing_arch_pin.py:319` |

## B 棘轮基线修法

现门只在 `actual > row["lines"]` 时查审批。候选把 `lines` 抬到实测值就能绕过审批分支；删除或降到 400 行的路径又会被过滤，无法由本次判定记住额度已退役。修法需要同时约束**生效额度来自哪一版、谁有权放宽、何时退役**。`src/codist/arch_ratchet.py:28`、`src/codist/arch_ratchet.py:47`、`src/codist/arch_review.py:284`

评分为 1–5。堵绕过一列越高越强，其余三列越高代表代价越大。

| 路线 | 堵绕过 | 改动面 | schema 冲突 | 测试成本 | 判断 |
|---|---:|---:|---:|---:|---|
| 侧文件自哈希，或只把哈希写入候选 ARCH | 1 | 1 | 1 | 1 | 文件和摘要均可随候选改写。即使摘要进入 `arch_hash`，新 revision 仍可提出新值。`src/codist/arch_schema.py:299`、`src/codist/arch_register.py:398` |
| 只复核 `approval.capability_ref` | 2 | 2 | 2 | 2 | 能拒绝伪造引用，但直接抬 `lines` 时不会进入审批分支。现有 `grant.recorded` 支持有版本对象和到期时间，还需绑定批准的具体额度。`src/codist/arch_review.py:285`、`src/codist/ledger_core.py:380` |
| 把行数嵌入 `modules` / `current_state`，每版比较 | 3 | 4 | 4 | 4 | 可由注册快照保存历史，但模块归层、证据行号和批准额度是三种语义。证据行指向事实出现的位置，不能兼作行数上限；仍需独立授权与退役规则。`src/codist/arch_model.py:35`、`src/codist/arch_contract.py:83`、`src/codist/arch_evidence.py:36` |
| **已注册 ARCH 钉基线快照 + 已验证账本授权 + 路径退役** | **5¹** | **3** | **3** | **4** | 复用 ARCH 注册、快照复核及授权事件，一份清单可以精确绑定多个路径。¹ 强度取决于受保护的账本前缀和下面明确的文件身份边界。`src/codist/arch_snapshot.py:97`、`src/codist/arch_register.py:357`、`src/codist/ledger_store.py:364` |

**推荐的 rev23 改动清单。**

1. **版本化机器合同。** rev23 是制品 revision，当前 schema 是 `codist/arch@4`。建议为强制新字段发布 `@5`，顶层增加 `ratchet_baseline: {format, sha256}`，进入 `content_digest`。按摘要从固定目录定位不可覆盖的基线快照，不接受候选指定任意路径。工作区的 `arch/ratchet.json` 可作提案，索引可重建。`@1`–`@4` 保留历史只读和 golden；新注册走 `@5`。同步修改 `load_text` 和 `check_block` 的 schema 分支，避免合法历史重放及新语义门漏接。`arch/ARCH-0001.md:774`、`src/codist/arch_schema.py:29`、`src/codist/arch_schema.py:299`、`src/codist/arch_schema.py:407`、`src/codist/arch_register.py:65`、`src/codist/arch_register.py:215`
2. **从可信前态取额度。** 新候选以受保护账本最新已注册 ARCH 为父版，核事件、固定快照位置、原始字节 SHA-256、块身份、`arch_hash`，再核基线快照。已注册同版按它自己的事件和快照重验。已有 `_previous_registered_block` 可复用交叉核对逻辑，但它按“小于候选 revision 的最大值”选前版，不能单独充当防倒退的头指针。缺前态、版本冲突、摘要错或源目录不可读均阻塞。提交前在账本写锁内复核父事件身份，竞争失败重新取事实。`src/codist/arch_register.py:357`、`src/codist/arch_register.py:425`、`src/codist/arch_snapshot.py:103`、`src/codist/arch_snapshot.py:119`、`src/codist/ledger_store.py:308`
3. **把授权绑定到具体变更。** 用规范编码生成待批清单摘要，至少覆盖 `{arch_id, target_rev, parent_baseline_sha256, sorted_changes}`；每项含路径、文件身份、旧 `lines`、拟准上限及动作。摘要计算排除事件引用本身，避免循环哈希。由独立 supervisor 依据操作员决定预先记录一条 `grant.recorded`，对象为本 ARCH 和目标 revision，约定 `reason` 使用带版本的精确摘要格式。`capability_ref` 指向该事件的 `seq + hash`。复核类型、角色、对象、版本、清单摘要、授权来源和有效期；一次授权覆盖一份清单，正好匹配现有按对象与版本去重的行为。普通评审 Markdown、placeholder 或同文字符串均不足以放行。`src/codist/ledger_core.py:145`、`src/codist/ledger_core.py:406`、`src/codist/ledger_core.py:428`、`src/codist/ledger_store.py:374`
4. **首次建锚单独验收。** rev22 没有前一份已钉住的基线。由操作员在候选写权限之外确认首次导入清单的摘要，再注册 rev23；禁用“找不到锚就信工作区”的回退。46 条历史基线中，五项审批的上限分别为 `arch_register.py 493`、`arch_schema.py 489`、`drawing_arch_pin.py 727`、`drawing_codes.py 808`、`milestones.py 948`。原始 C4 收据可据以核对，但五项共用一个文本引用；首次授权须绑定五组路径与额度。保留原 `lines`，这样在相同源码快照上仍产生原有五条 warning，又不会给第六个文件授权。`arch/ratchet.json:9`、`dispatch/C4/prompt-r4.md:48`、`dispatch/C4/run/10-ratchet-baseline.out:4`、`dispatch/C4/run/10-ratchet-baseline.out:27`、`src/codist/arch_review.py:290`
5. **区分额度退役与文件身份。** 在受信验收点观察到路径删除或实测 `<=400`，即在下一份已注册基线记录退役；同名再出现且 `>400` 报 `E_ARCH_RATCHET_NEW`。两个验收点之间完成删除重建时，单靠路径和最终行数无法判断发生过删除。建议为享受存量额度的内容钉源码摘要：摘要变化且仍超限，只有可核的独立连续性确认或精确授权才可沿用。代价是正常编辑超限文件也可能需要确认。若操作员只接受按注册边界观测删除，须明确登记剩余缺口。字节完全相同的重建与原文件具有相同的可观察内容。`src/codist/arch_ratchet.py:34`、`src/codist/arch_ratchet.py:47`、`docs/TODO.md:977`
6. **接线与文档。** 用 `arch_evidence` 的 IO 边界装载源码度量和基线字节；`arch_snapshot` 装载可信注册事实；`arch_ratchet` 只接收前态、提案、实测和已核授权，做确定性比较。`arch check` 和 `register` 共用这一判据。正文 §4 按实证关闭五模块债，规模章节写明首次建锚、授权、退役、重放和恢复流程；实现与回归落地后再撤 `G-ARCH-RATCHET-IO`。已有 `due` 不重新解释为阻断期限。评审范围显式纳入已有 `REQ-88`，当前 `_scope` 对 `layers/modules` 有专门处理，对这项基线变化没有对应处理。`arch/ARCH-0001.md:409`、`arch/ARCH-0001.md:600`、`arch/ARCH-0001.md:2508`、`src/codist/arch_register.py:207`、`src/codist/arch_register.py:315`、`tests/test_arch_v4_gates.py:281`

**最小拒绝与重放测试集。**

| 测试落点 | 输入与预期 |
|---|---|
| `tests/test_arch_review.py:31` | 表驱动纯判定。未经授权同时抬 `lines` 和实测值必须阻塞；旧 `lines` 加足额有效授权产生原 warning；实际超过上限报 `E_ARCH_RATCHET_GROWTH`。 |
| `tests/test_arch_v4_gates.py:259` | 伪造引用、对错路径/版本/父摘要、过期、worker 自报角色、复用别的清单均阻塞；改提案、侧文件和候选 ARCH 三者仍阻塞。对同一输入分别断言 `check`、`register` 结果，拒绝后无新增注册事件。 |
| `tests/test_arch_v4_gates.py:241` | 三步夹具：登记超限 → 登记删除或降到 400 → 同名 401 行，预期 `E_ARCH_RATCHET_NEW`。另测两个验收点之间同名换内容，缺连续性证明时不能沿用余额。 |
| `tests/test_arch_snapshot.py:1`、`tests/test_arch_register.py:1` | 基线快照缺失、快照字节被改、账本前缀不符、空源目录、父版并发推进均阻塞；同版本成功重放不覆盖快照、不重复追加。 |
| `tests/test_arch_schema_versions.py:1`、`tests/test_arch_progression.py:49` | 历史 `@4` 可读，`@5` 缺 pin 不可注册。首次导入的 46 行清单及五项历史额度做 golden；在固定源码快照下比较完整 warning。覆盖新增代码的错误码登记。 |

## 风险与未决

| 对象 | 处置 |
|---|---|
| 五模块读盘债 | **rev22 覆盖。** M4 已于 2026-11-06 收口，原到期语句已经失效。用两轮差分收据替换该项，优先保留路径、例外类型和诊断顺序。`docs/HANDOFF_TWO_MACHINES.md:8`、`arch/ARCH-0001.md:409` |
| `D-C8-RATCHET-BASELINE` | **rev23 覆盖。** 尚需操作员指定候选无法改写的信任来源，例如受保护主线中的账本头摘要或独立签收的首次清单摘要。`verified_events()` 能检查链连续性；若候选也能重写整条链和预期头，链自洽无法证明授权独立。缺这一输入时，首次注册应阻塞。`docs/TODO.md:977`、`src/codist/ledger_core.py:882`、`src/codist/ledger_store.py:165` |
| 历史 warning 数量 | **以固定输入验收。** rev22 搬走代码后，原超限模块可能自然降至旧额度以内。五条 warning 应在历史源码夹具上逐字复现；当前源码的 warning 数由当前实测决定。为凑数而抬 `lines` 或保留空行都会破坏棘轮。`src/codist/arch_review.py:284`、`dispatch/C4/run/10-ratchet-baseline.out:12` |
| 时钟债与 M2 历史缺口 | **沿原计划单列。** `D-C8-NAIVE-CLOCK-STR` 保留其 rev22 到期项；M2 的能力闭包和评审遗留沿原清单处理。这两轮的工作范围是 IO 等价迁移与 `REQ-88` 基线可信性。`docs/TODO.md:982`、`docs/M2-INPUT-GAPS.md:128`、`docs/M2-EXECUTABILITY-DESIGN.md:368`、`docs/M2-DESIGN-REVIEW.md:54` |

DESIGN: blocked — 设计已完成；指定报告文件仍为空，缺少对 `dispatch/C10-DESIGN/astra-design.md` 的写权限。