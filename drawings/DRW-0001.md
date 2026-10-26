# DRW-0001 M1 地基：跨段读取面、消费者出口与 DSH 会话通道

第一张图。它要解决两件事：账本一旦切段，**所有读过它的人都不许掉事件**；账本结构一旦坏掉，**每个读它的人都要用自己的码说出来**，不许漏成「内部错误」或 traceback。

rev6 定死了 HEAD 的字段与归档段命名（5 个键、相对路径、无时间戳）。rev7–rev11 一直在补接缝：HEAD 的旧键、空段轮转、`system.recovered` 的写者、跨段读取面的属主、拒绝码表、导入面迁移的交付归属。rev12 把 `import_only` 的判定从 T01 摘成独立任务 T05，把 `segment` 写死成"**链尾所在段**"的路径，把 `recover` 的分支排成固定顺序。rev14 起每改一稿都重新盖章（rev13 的签名是假的：只换了哈希，没动 `confirmation.at`）。

rev19 加了两圈：结构损坏的出口（REQ-54）与 DSH 会话通道（REQ-55）。前者是被逼出来的——T01 派工干跑卡在 C-08，追下去发现"只删 `current.jsonl`"在新语义下是篡改而不是缓存缺失，而四条读账本的命令里两条把它打成 3「内部错误」、两条直接 traceback。后者是因为配方已经验通，却只活在 `docs/DSH-BRIDGE.md` 里：没有需求、没有实现、没有收据。

rev20 处置两路独立评审（codex 与一个不知情的会话），把两边重合的六条落进合同：`plan` 没有属主、`milestones` 的出口挂在错误的命令上、T02 越权改 T01 的两个符号、`ledger_codes` 有模块无属主、T05 的测试文件规则与 REQ-51 的前缀规则打架、T07 的失败码缺离线夹具。

rev21 处置 rev20 的复审：越界规则②的「有 wiring 关系」改成按**符号**判——否则 T01 会因为新加的 W-18/W-19 顺带整文件认领 `drawing.py`，`import_only` 当场作废；`recover` 不再拒掉最普通的崩溃（事件已落盘、HEAD 没更新），只有 HEAD 的 seq 落在链的范围外才算丢段；`milestones` 的拒绝说明改回 `confirm`（`check` 全程不读账本）。


rev22 是**修缺陷稿**。rev21 的七个任务已经施工完、400 条测试全绿，随后一轮独立审计（`docs/M1-CLOSE-BRIEF.md` §1）对着成品又判了 6 条缺陷；两轮独立评审（不知情会话 + codex）把第一版 rev22 打回，指出最要紧的一条：**C-14 要拿 `scope_drift` 判自己的提交，可 rev22 要改的 `.gitignore`、`docs/DSH-BRIDGE.md`、`tests/test_cli_exit.py`、`tests/test_plan_segments.py` 四个文件在旧规则下全会被判越界。**所以 rev22 不只是补合同，它要先把"可声明什么"补上：新增第五类声明（`writes` / `created` / `materialized` / `generated` / `modified`），让"我不能落进模块"这件事变成一条带理由的、可被工具读的声明。

| 缺陷 | 位置 | 现象 | rev22 落在哪 |
|---|---|---|---|
| D1 | `scope_drift.py` | 空的新文件被判成"修改"：git 对空文件只发 `new file mode`，不发 `---/+++` | T05 D-05 |
| D2 | `ledger_core.allowed_roles` | 能力表只登记 10 个类型，未登记的默认返回 `{"supervisor"}` | T01 D-15 |
| D3 | 图纸 EP-03 | EP-03 的解析在 `ledger#main`（T01 的符号），图纸却记在 T02 名下 | T01 D-17 |
| D4 | T03 的两个改动 | 改了 T06 的 `test_cli_exit.py` 与 T04 的 `test_plan_segments.py` | T03 D-02（声明不碰）+ T06/T04 各自处置 |
| D5 | `ledger_core.LedgerBusy` | 继承默认码 `E_SEGMENT_TAMPERED`，并发冲突被打印成"篡改" | T01 D-16 |
| D6 | `dsh_bridge._read_secret` | 只认 `kind: client-connection`，当前 DSH 写 `kind: grant` | T07 D-05 |

编号是**任务内**唯一的（`D-03` 在 T06 与 T07 里各有含义），这是 rev1–rev21 一直的形状；`expected[].run` 与 `done_when.evidence` 都在任务对象内解析。本稿的收据编号一律以机器块为准，正文不再手写 C/X 映射（手写计数会随修订过期）。

前几稿的教训写在这里，因为它们决定了这一稿的形状：

| 版本 | 被抓到的问题 |
|---|---|
| rev1 | 干跑时 worker 开不了工：red 步骤要求退出 0、`--full` 归属前后不一、缺入口模块 |
| rev2 | 六步全绿、246 测试通过，但切段后 `plan_model` 丢事件 |
| rev3 | 三路评审抓到 17 处：HEAD 语义、空段轮转、`system.recovered` 无人可写、跨段读取面无主、夹具无收据、退出码假绿 |
| rev18 派工 | 真跑一遍：C-08 与 C-11 卡住——旧夹具与新语义冲突，而它属于 `prd` 而不属于 T01 |
| rev21 施工 | 400 测试全绿却留下 6 条缺陷：**测试绿不等于合同对**。`scope_drift` 没对着自己的提交跑过，`dsh_bridge` 的夹具是旧形状，`allowed_roles` 没人查过未登记类型 |
| rev22 初稿 | 两轮评审都判"不能收"：给了任务要改的文件，却没给认领它们的声明类别；同一条收据在两个地方编号不同 |

rev23 是**督导裁定之后的前滚稿**，只做五件事：D-18 真改文件、C-16 指向真实模块、规则⑤ 收紧、`plan` 加锁、重号即拒。第一批的提交不回滚——rev22 的 `seq 39` 到此冻结，rev23 走 `seq 40` 的新事件。

| 裁定 | 内容 | rev23 的落点 |
|---|---|---|
| ① 自判 | 手写排除清单作废，改**派生分类**：同一 rev 段里，只碰允许集且块 hash 与 registry 对得上的那条提交是"契约作者提交"；它之后不许再改契约 | DEC-27 / `tests.test_contract_author` |
| ② `plan` | 与写者共用同一把锁；`LedgerBusy` 分支因此变活，退 4 | T04 D-05 / T01 X-09 |
| ③ `writes` | 只认无模块 authority 的路径；`created` 只在 HEAD 不存在时有效；`modified` 只许改机器块围栏内的行 | T05 D-07 |
| ④ 重号 | 注册已存在的 rev 号且 hash 不同必须拒绝 | DEC-24 / `tests.test_revision_rewritten` |
| ⑤ 判据 1 | **不数测试条数**，改成"每条 C-xx 有且只有一条可复跑收据" | 各任务回执的 C → 命令 → 退出码 表 |

`cf6bf27` 动的是 `tests/`，按 ① 它是普通提交，不是契约作者提交——rev23 曾用 T03 的 `forced` 声明认领它；**rev24 起 `forced` 已从 `@2` 闭集删除**，该路径的属主改由仓库级 `OWNERS.json` 承担。

最要紧的一条：**退出码不是证据**。凡是要证明"链没断"的地方，证据一律来自测试断言，不来自退出码。带 `intent: red` 的步骤是**施工期证据**，复跑时只要求转绿后的退出码；不能要求成品仍退出 1。

## 依据

PRD-0001 **rev11**（`975fdf07…`）：61 REQ / 80 AC。本图 scope 覆盖 `REQ-01`、`REQ-03`、`REQ-04`、`REQ-06`、`REQ-20`、`REQ-47`、`REQ-48`、`REQ-50`、`REQ-51`、`REQ-54`、`REQ-55`；`AC-01`、`AC-05`、`AC-06`、`AC-07`、`AC-29`、`AC-63`、`AC-64`、`AC-66`、`AC-67`、`AC-70`、`AC-71`。里程碑 M1。

> 历史叙述：rev8（`38f4e15c…`）是本图 rev1–rev23 的钉版；rev24 起一律钉 rev11。rev8 当时改了四处口径：REQ-54 补"缓存缺失仍按 REQ-04 重建"，REQ-55 的失败分类从三类补到四类（投递提示失败也要有码），REQ-25/AC-35 的码表从 46 改成 48，AC-12 的 blocked 码数与 REQ-07 对齐。

## 结构

十二个模块，各自一个文件：

| 模块 | 层 | 文件 | 管什么 |
|---|---|---|---|
| `ledger_core` | `domain` | `src/codist/ledger_core.py` | 事件封套、payload 校验、链校验、切段判定、能力表。纯函数 |
| `ledger_codes` | `domain` | `src/codist/ledger_codes.py` | 账本拒绝码闭集与 fix 文案；对外只暴露 `spec()` |
| `ledger_store` | `io` | `src/codist/ledger_store.py` | 段文件枚举、跨段读取、追加、HEAD、归档、rotate、recover 的公开入口 |
| `ledger_recover` | `io` | `src/codist/_ledger_recover.py` | 冷启动恢复的扫描与 `system.recovered` 写入，仅供 `ledger_store.recover` 调用 |
| `ledger` | `cli` | `src/codist/ledger.py` | 只管 `-m codist.ledger` 的参数与退出码，**不做重导出** |
| `plan_model` | `io` | `src/codist/plan_model.py` | 派生进度模型，读取面走 `ledger_store` |
| `plan` | `cli` | `src/codist/plan.py` | `-m codist.plan` 的参数、退出码与拒绝码输出 |
| `scope_drift` | `io` | `src/codist/scope_drift.py` | 只读 diff 的越界判定：已声明 / `import_only` / 新增文件 |
| `prd` | `cli` | `src/codist/prd.py` | `-m codist.prd` 的参数、退出码与拒绝码输出 |
| `drawing` | `cli` | `src/codist/drawing.py` | `-m codist.drawing` 同上 |
| `milestones` | `cli` | `src/codist/milestones.py` | `-m codist.milestones` 同上 |
| `dsh_bridge` | `io` | `src/codist/dsh_bridge.py` | 本地签 cookie、建会话、投递提示；密钥只在内存 |

关键约束：`ledger.py` 是入口层，**除了 `-m` 之外谁都不许 import 它**。`prd.py`、`drawing.py`、`milestones.py`、`prd_consistency.py` 与四个测试文件改成从 `ledger_store` / `ledger_core` 导入（`EVENT_TYPES` 的属主是 `ledger_core`）。

属主按符号分，不按文件分：`prd.py` 里 T01 只拿 `prd#main` 与 `prd#_full`（拒绝出口与夹具修正都在这里）；`prd_consistency.py` 与 `tests/test_drawing_contract.py` 只动 import 行，写进 T01 的 `declarations.import_only`；`plan.py` 的拒绝出口归 T04（`plan#main`）；`drawing.py`、`milestones.py` 在 T01 那次只动 import 行，随后由 T06 各加一条拒绝出口。`test_ledger.py`、`test_prd_register.py` 这类旧测试靠"测试文件的属主是模块属主"算已声明——`tests/test_<模块>_*.py` 按**最长模块名前缀**认（`test_ledger_split` 归 `ledger`，`test_prd_register` 归 `prd`），这是 REQ-51 rev11 的口径。

迁移只允许改 import 行，所以**名字必须原样继续导出**：`Ledger`、`LedgerBusy`、`LedgerError`、`verify_events` 这四个符号现在被 `prd.py`、`drawing.py`、`milestones.py` 与四个测试文件直接引用，新家（`ledger_store` 或 `ledger_core`）必须继续提供同名符号，谁都不许在这一步顺手改名——改名会让"只改 import 行"的前提当场破掉。

## 任务

七个任务：T01 建跨段读取面、切段、HEAD 与 `prd` 的拒绝出口；T02 做冷启动恢复；T04 把派生视图迁到读取面上并补 `plan` 的出口；T05 做越界判定；T06 补 `drawing` 与 `milestones` 的出口；T07 做 DSH 会话通道；T03 收口。T02、T04、T05、T07 只依赖 T01；T06 依赖 T01 与 T04（它那条 `test_cli_exit` 要同时看见四个消费者）；T03 依赖其余全部。

收口任务刻意重复各任务的 e2e：它要证明的不是"每条命令单独能跑"，而是"一起跑也成立"。所以它的收口步骤里近一半是别人的收据，这不算空话——但它自己必须多断言一件别人没断言的事（事件数不变、already 不新增事件）。

## 接线

| 入口 | 调用链 | 正向 | 反向 |
|---|---|---|---|
| `EP-01` `rotate --force` | `ledger#main` → `ledger_store#rotate` | 退出 0，archive 多一段 | 账本不存在退出 2 |
| `EP-02` `verify --full` | `ledger#main` → `ledger_store#verify` → `ledger_core#verify_chain` | 退出 0 | 归档段被改退出 2 |
| `EP-03` `recover` | `ledger#main` → `ledger_store#recover` → `ledger_recover#_recover` | 退出 0 | 账本不存在退出 2 |
| `EP-04` `plan --check` | `plan#main` → `plan_model#load_events` | 退出 0 | 派生过期退出 2；账本结构坏也退出 2 |
| `EP-05` `scope_drift check` | `scope_drift#check` | 只改 import 行的 diff 退出 0 | 已声明 `import_only` 的文件改到实现行，退出 2 |
| `EP-06` `dsh_bridge new` | `dsh_bridge#main` → `#sign_cookie` / `#create_session` / `#send_prompt` | 两次 POST 成功，打印 sessionId 与 workspaceId | 认证失败 / 连不上 / 建会话被拒 / 投递被拒各有码 |
| `EP-07` `prd check` | `prd#main` → `prd#_full` → `ledger_store#events` | 退出 0 | 半账本退出 2 且首行带码 |
| `EP-08` `drawing check` | `drawing#main` → `ledger_store#events` | 退出 0 | 半账本退出 2 且首行带码 |
| `EP-09` `milestones confirm` | `milestones#main` → `ledger_store#events` | 退出 0 | 半账本退出 2，且不落半个产物 |

`EP-09` 的 e2e 用只读的 `milestones check`：`confirm` 会写账本事件，自检不在真仓库上跑它；它的拒绝由 `tests.test_cli_exit` 在临时副本上断言。

## 越界判定

`codist.scope_drift check` 只吃**传进来的 diff 文本**，不读工作区的 git 状态。**执行顺序与判定细节以 DRW-0002 的 `scope_drift`/`ownership` 为唯一权威**：forbidden → 删除 → writes → 新增/created → import_only → 模块与模块测试 → generated → OWNERS/modified；`import_only` 的限制**先于**模块路径放行。下表按规则归类，不是另一套算法。

| # | 规则 | 说明 |
|---|---|---|
| ⓪ | `forbidden` 先判 | 路径命中 `drawing.forbidden`（`.git/**`、`prd/**`、`drawings/**`）一律 `E_SCOPE_DRIFT`，**不管它是新增、修改还是删除**。这条排在最前，因为后面每一条都是"这个文件属于我"的论证，而禁区不参与论证 |
| ① | 新增文件 | diff 里 `new file mode` 的文件是本任务的新交付。新文件改不了既有行为，评审 pass 2 会看它，所以不在这里拦 |
| ② | 模块路径 | **在 `import_only` 之后判**：文件等于某模块的 `path_prefix`，且该模块是本任务 `authority_of` 里的模块。**wiring 只记录依赖，不授予写权**（AC-78 rev11 / DRW-0002 的 `ownership`） |
| ③ | 测试文件 | 文件形如 `tests/test_<模块>.py` 或 `tests/test_<模块>_<后缀>.py`，`<模块>` 取"能当上 **最长前缀** 且确实是本任务 `authority_of` 里某条 `模块#符号` 的模块"（REQ-51 rev11）。`tests/test_ledger_split.py` 归 `ledger`，不归 `ledger_store`；`tests/test_prd_register.py` 归 `prd`，靠前缀而不是精确同名 |
| ④ | `import_only` | 文件在 `declarations.import_only` 里，且**每一处变更行都是完整的单行 import 语句**。出现任何一行实现改动就报，文案写"已声明 import_only 却改了实现行" |
| ⑤ | 五类显式声明 | `declarations` 里的 `writes` / `created` / `materialized` / `generated` / `modified`，用于**模块认领不到**的既有文件。**rev24 的现行口径**：`writes` 由本图判（整文件可改，但不许认领 `src/**`、模块测试或模块 `path_prefix`）；`created` / `modified` / `head_paths` 的权威与实现已移交 **DRW-0002**（`ownership` + `scope_drift`），本图不再定义其判法，历史规则见下一条。`generated` / `materialized` 只按 DRW-0002 的口径引用。 |

**删除不算声明**：`deleted file mode` 的文件不在上面任何一条里——删掉一个测试或一个 import_only 文件同样是新能力，必须改声明。不命中任何一条就是 `E_SCOPE_DRIFT`，每条点名文件、行号与该行内容摘要（≤60 字符）。`import_only` 自身形状非法（非数组 / 非字符串 / 空串 / 绝对路径 / 含 `..`）报 `E_SCOPE_DECL_INVALID`，不猜。findings 按 `(path, 首个行号, code)` 排序——同一份 diff 跑两次输出逐字相同。

刻意不做的一件事：**不比对真实 git 提交**。越界判定要能在评审里离线重跑，所以输入就是一份 diff 文本；谁去取这份 diff 是派工侧的事，不是这张图的。

## 边界

- **HEAD 是缓存，不是真值。** 追加顺序是：事件 fsync 落盘 → 原子替换 HEAD。两者之间崩溃时，按 HEAD 回退会丢掉已落盘的事件，所以恢复一律以**有效事件链**为准重建 HEAD；链有多长，HEAD 就回到多长。**零事件的账本没有 HEAD**：首次追加时才写，所以空链上的 `recover` 只补建空的 `current.jsonl`，不写 HEAD、不写事件、退出 0。
- **HEAD 与段名格式定死，不留解释空间**：`ledger/HEAD.json` 就 5 个键，形状照抄：

  ```json
  {"schema":"codist/ledger-head@1","segment":"current.jsonl","first_seq":1,"last_seq":7,"last_hash":"<64 位小写 hex>"}
  ```

  `segment` 是**链尾所在段**的路径，相对 `ledger/`：多数时候是 `current.jsonl`，`rotate` 把 current 改名归档之后它指 `archive/segment-000001.jsonl`，也就是"current 变空之后仍指前段段尾"。它必须指向真实存在的段，且该段包含 `last_seq`/`last_hash`。`first_seq`/`last_seq`/`last_hash` 是账本全局，`rotate` 不改这三个，只改 `segment`。没有时间戳、没有主机名、没有绝对路径——换机器、换目录、换时区都改不出不同结果，worker 也不用猜。旧格式（`seg`/`head_hash`/`snapshot_seq`）不是"另一个版本"，是缓存缺失。
- **结构损坏与缓存缺失是两件事**：缺段、段重名、seq 空洞是**篡改**，读面硬拒绝、报 `E_SEGMENT_TAMPERED`，谁都不许在读取路径重建；HEAD 缺失、旧键、`ledger/` 整个不存在是**缓存缺失**，按 REQ-04 静默重建。四条读账本的命令遇到前者必须转成自己的退出 2 与首行 `{code}: {detail}`（REQ-54），落地点在 T01（`prd`）、T04（`plan`）、T06（`drawing`、`milestones confirm`）。
- **`recover` 是修复面，不是第二个读取面**：崩在"改名"与"新建"之间时 `current.jsonl` 缺失而归档齐全，`recover` 直接看 `archive/` 与 HEAD 把它补回来，不经过读面的缺段拒绝。消费者仍然只许走读面。
- **`import_only` 是逐行许可，不是整文件通行证**：`declarations.import_only` 里的每个文件，只允许出现**完整的单行 import 语句**的变化；出现任何一行实现改动，就是新能力，必须回到 `authority_of` 声明。跨行（括号续行）的 import 一律视为**不可证明**：从 unified diff 上看，它与"改了某次函数调用的实参"可以生成一模一样的改动行，所以要么把它写成一行，要么改用 `authority_of`。
- **空段轮转是幂等空操作**：`rotate --force` 遇到空 current 返回 0、不产生新段、不改 HEAD；**账本目录或 `current.jsonl` 缺失才返回 2**（REQ-50 的原话）。空 current 与缺 current 是两件事：前者是切完段的正常状态，后者是崩在"改名"与"新建"之间，交给 `recover` 补建，`rotate` 自己不造空段。
- **`system.recovered` 只有一个写者**：`recover`。它先过一遍读取面的连续性检查**和哈希链校验**——链本身坏了就不是缓存问题，直接 2，不修也不写。链好之后才看 HEAD：HEAD 的 `first_seq`/`last_seq` 落在链的**范围外**（小于链首 = 头部丢段，大于链尾 = 尾部丢段）一律 2；落在范围内就更简单——那是最普通的崩溃（事件已落盘、HEAD 没更新），只按链重建 HEAD，不许拒绝；因为"段被删干净"和"HEAD 记错了"在只读证据上分不开，宁可拒绝。只有首尾对得上、而同一 seq 的 hash 不一致时，才是可证的缓存错误：追加一条 `system.recovered`（actor `{"role":"validator","id":"codist.ledger"}`，能力表必须登记——那一行归 T01 的 `ledger_core` 交付，T02 只消费不修改），重复执行不再追加。`verify` 只读，永不写事件。
- **拒绝要给码，不靠退出码猜**：所有拒绝在 stderr 首行输出 `{code}: {detail}`，code 取自 `E_LEDGER_MISSING` / `E_SEGMENT_TAMPERED` / `E_HEAD_MISMATCH` / `E_CAPABILITY`（`ledger_codes.py`，属主 T01）与 `E_USAGE`（留在各自入口）。测试断言码，不只看 2。
- **并发冲突不是篡改**：`LedgerBusy` 的码是 `E_LEDGER_BUSY`（码表 4 → 5），退出码 4 表示可重试，不许再继承 `E_SEGMENT_TAMPERED`。**按命令的实测口径**：真实持锁下 `drawing check` / `plan --check` / `plan --write` / `milestones confirm` 退 4，stderr 首行 `E_LEDGER_BUSY: {detail}`；只读面 `prd check`（已注册版）与 `ledger verify` 不吃锁、退 0；`codist.ledger` 的 `rotate`/`recover` 抢锁，但入口按通用出口退 2，首行仍是这个码——码先于退出码，读第一条就够了。
- **能力表与事件闭集同源**：`allowed_roles` 覆盖 `EVENT_TYPES` 全部 31 个类型，现有十条映射原样保留；**未登记的类型返回空集**，`append` 先按闭集拒未登记类型并报 `E_CAPABILITY`。能力表与闭集在导入时逐条比对，少一条、多一条都在 import 期失败，不留到运行期。REQ-03 的 `capability.denied` 留痕已由本图的 AC-05（T03 C-19）落地，本条只判能力表。
- **`.gitignore` 的锁规则只剩覆盖者一行 `**/ledger/*.lock`**：它同时匹配根账本与 `tests/fixtures/replay/ledger/*.lock`。收据是 `tests.test_gitignore_lock_rule`：只剩一条 `*.lock` 规则、两条 `git check-ignore` 都命中它、对照（去掉覆盖者后夹具锁文件不再被忽略），以及在临时副本里真跑一次 `rotate` 后锁文件仍被忽略且不出现在 `git status --porcelain`。
- **DSH 凭据按记录键定位，再校验 `kind`**：规范键 `records/client-connection/browser-session` 优先，其次是记录数组的 `@<下标>` 形式；`kind` 必须在允许闭集 `client-connection` / `grant` 内（未知 kind 报 `E_DSH_AUTH`，不是放行）。键名认不出是**凭据缺失**（`E_DSH_AUTH`），不是连不上。服务端拒绝时 detail 里带截断到 ≤200 字符的 message，并把长 base64url 串打码——服务端可能把 cookie 原样回显。
- 切段判定只看段内字节数与事件条数，不看主机时间。触发点在追加路径：写前已到 90% 就先切段；写前没到、写后过 100% 也照常写完，不截断不回滚。
- 本图不碰 snapshot：`recover` 只管 HEAD，"删快照后等价全量回放"这条 AC 留给实现快照的那张图。
- **DSH 通道只碰三样东西**：本地签 cookie、建会话、投递提示。四类失败各有码；密钥只在内存里活一次，用完不落盘、不进日志、不进 prompt、不进账本；成功路径打 `{sessionId, workspaceId}`。GUI 的 `?token=` 那条路 agent 用不了（token 只在进程内存里），本图不走它。

## 环境前提（已知缺口）

- 所有命令都要求仓库的 `src/` 在 import 路径上（`PYTHONPATH=src`）。干净的 checkout 直接跑 `{python} -m codist.ledger` 会 `ModuleNotFoundError`，而 `prerequisite` 的谓词闭集里没有 `env()`。这一条见 PRD rev11 的 REQ-49（见 `docs/TODO.md`），本图不解决。
- **REQ-43 的关系检查与 REQ-44 的干跑门禁在 rev23 时还没实现**：`E_MODULE_UNREACHABLE`、`E_ENTRY_CREATED_TWICE`、`E_STEP_USES_LATER_ENTRYPOINT`、`E_DRY_RUN_*` 当时都不在码表里，所以 AC-59/AC-60 只能靠评审与人；本图按这些规则**手工自检过**（每个模块都有 wiring、九个入口各一个创建者、没有步骤用到后置任务创建的入口）。这两项现已由 DRW-0002 T07 交付（码与门禁都已入册），本图保留当时的手工自检记录，不声称本图实现它们。
- **rev22 的签名是手工升版**：`codist.drawing amend`（REQ-38，M2 范围）不存在，所以 rev22 是"改机器块 → 重算 `drawing_hash` → 写回 `confirmation`"三步手做的。`confirmation.by` 仍是 `operator`（派工侧代操作员生成），`confirmation.at` 更新为本稿实际写盘的时刻。
- **`prd_consistency.LEDGER_CODES` 是第二份账本草表**（R4 违反）：它没有跟着 `E_LEDGER_BUSY` 更新，而它所在的文件在 T01 的 `import_only` 里，改实现行需要单独声明。rev22 不动它，记欠账。
- **REQ-03 的 `capability.denied` 留痕在 rev23 时没做**：D-15 只修能力表与拒绝码；拒绝动作要写一条留痕事件，那需要新的事件流路径。该缺口已由 rev24 的 AC-05（T03 C-19）补上。
- **`_ledger_recover.py` 在 rev23 时不在 `architecture.modules` 里**：rev21 就有的账。rev24 把它正式登记为 `ledger_recover` 模块（io，属主 T02），T02 的能力从 `ledger_store#recover` 改为 `ledger_recover#_recover`，`ledger_store` 的唯一属主回到 T01；这条账关闭。
- **`seq 39` 被整行改写过一次**：rev22 第一稿（`506ee42`）落下的 `drawing.validated rev22` 是 `e81209c1`，被两路评审判红之后，`e615eac` 把同一行改写成 `c9c0b13f`。前 38 行没动，但这一行不是追加、是改写——账本本该 append-only。rev23 起 `seq 39` 冻结，新的注册一律追加新事件。
- **规则⑤ 在 rev23 收紧，`forced` 在 rev24 废止**：`writes` 不许认领 `src/**`、`tests/test_<模块>.py` 或任何模块的 `path_prefix`；`created` / `modified` 的具体判法从 rev24 起以 **DRW-0002** 的 `ownership` + `scope_drift` 为唯一权威（本图不再复述，见 DEC-26 / DEC-28）。`forced` 是 rev23 引入的 per-task 例外（按文件指名一个既有测试/文档由本任务改组），**rev24 起从 `@2` 闭集删除**：入口级测试与文档的属主一律由仓库级 `OWNERS.json` 派生（一文件一属主、理由必填）。

## 不做什么

不碰评审、派工与督导；不实现快照；不实现 REQ-43/44 的关系检查与干跑门禁。`prd.py` 只加拒绝出口并改那一条夹具，不动校验逻辑；`plan.py` 只加拒绝出口，不动命令表面；`prd_consistency.py` 只改 import 行；`drawing.py` 与 `milestones.py` 在 T01 那次只改 import 行，拒绝出口归 T06。越界判定只吃传进来的 diff 文本，不读工作区的真实 git 状态，也不写账本。

rev22 尤其不做：不加模块、不加入口、不加 wiring、不动 `milestone`（仍是 M1）、不提前钉版本（rev22 当时仍钉 rev8 `38f4e15c…`；rev24 已重钉 rev11 `975fdf07…`）、不改 `forbidden`；不实现 REQ-37/41/42/43/44/45/46 与 `doctor`/`portability`（那些归 `DRW-0002`）。T02 不动：审计没有落在它身上的缺陷，历史越界由 T03 的收据点名，不靠改图纸洗掉。
```codist-drawing
{
  "schema": "codist/drawing@2",
  "drawing_id": "DRW-0001",
  "revision": 24,
  "title": "M1 地基：跨段读取面、消费者出口与 DSH 会话通道",
  "milestone": "M1",
  "prd": {
    "id": "PRD-0001",
    "rev": 11,
    "hash": "975fdf07cbfeca0b659423aa93924c091e7f84458cb0db569a8cb8bdf3a8776e"
  },
  "scope": {
    "req_refs": [
      "REQ-01",
      "REQ-03",
      "REQ-04",
      "REQ-06",
      "REQ-20",
      "REQ-47",
      "REQ-48",
      "REQ-50",
      "REQ-51",
      "REQ-54",
      "REQ-55"
    ],
    "ac_refs": [
      "AC-01",
      "AC-05",
      "AC-06",
      "AC-07",
      "AC-63",
      "AC-64",
      "AC-66",
      "AC-67",
      "AC-70",
      "AC-71",
      "AC-29"
    ]
  },
  "entry": "T01",
  "architecture": {
    "layers": [
      {
        "id": "domain",
        "may_depend_on": [],
        "must_not_depend_on": [
          "io",
          "cli"
        ]
      },
      {
        "id": "io",
        "may_depend_on": [
          "domain"
        ],
        "must_not_depend_on": [
          "cli"
        ]
      },
      {
        "id": "cli",
        "may_depend_on": [
          "domain",
          "io"
        ],
        "must_not_depend_on": []
      }
    ],
    "modules": [
      {
        "id": "ledger",
        "layer": "cli",
        "path_prefix": "src/codist/ledger.py",
        "responsibility": "-m codist.ledger 的参数解析、退出码与拒绝码输出",
        "change_reason": "命令表面或退出码变化"
      },
      {
        "id": "ledger_codes",
        "layer": "domain",
        "path_prefix": "src/codist/ledger_codes.py",
        "responsibility": "账本拒绝码闭集与 fix 文案",
        "change_reason": "拒绝码增删或文案变化"
      },
      {
        "id": "ledger_core",
        "layer": "domain",
        "path_prefix": "src/codist/ledger_core.py",
        "responsibility": "事件封套、EVENT_TYPES 闭集、链校验、切段判定的纯函数",
        "change_reason": "事件语义或链规则变化"
      },
      {
        "id": "ledger_store",
        "layer": "io",
        "path_prefix": "src/codist/ledger_store.py",
        "responsibility": "段枚举与跨段读取、追加、HEAD、归档、rotate、recover",
        "change_reason": "存储布局或轮转策略变化"
      },
      {
        "id": "ledger_recover",
        "layer": "io",
        "path_prefix": "src/codist/_ledger_recover.py",
        "responsibility": "冷启动恢复的扫描与 system.recovered 写入，仅供 ledger_store.recover 调用",
        "change_reason": "恢复分支或 system.recovered 的写入变化"
      },
      {
        "id": "plan_model",
        "layer": "io",
        "path_prefix": "src/codist/plan_model.py",
        "responsibility": "派生进度模型，事件读取走 ledger_store",
        "change_reason": "派生口径或读取面变化"
      },
      {
        "id": "scope_drift",
        "layer": "io",
        "path_prefix": "src/codist/scope_drift.py",
        "responsibility": "只读 diff 的越界判定：已声明 / import_only / 新增文件",
        "change_reason": "越界判定口径变化"
      },
      {
        "id": "prd",
        "layer": "cli",
        "path_prefix": "src/codist/prd.py",
        "responsibility": "-m codist.prd 的参数解析、退出码与拒绝码输出",
        "change_reason": "PRD 校验/注册的退出码或命令表面变化"
      },
      {
        "id": "drawing",
        "layer": "cli",
        "path_prefix": "src/codist/drawing.py",
        "responsibility": "-m codist.drawing 的参数解析、退出码与拒绝码输出",
        "change_reason": "图纸校验的退出码或命令表面变化"
      },
      {
        "id": "milestones",
        "layer": "cli",
        "path_prefix": "src/codist/milestones.py",
        "responsibility": "-m codist.milestones 的参数解析、退出码与拒绝码输出",
        "change_reason": "里程碑校验/确认的退出码或命令表面变化"
      },
      {
        "id": "dsh_bridge",
        "layer": "io",
        "path_prefix": "src/codist/dsh_bridge.py",
        "responsibility": "本地签 cookie、建会话、投递提示；密钥只在内存，不进日志",
        "change_reason": "DSH 接口路径、cookie 格式或失败分类变化"
      },
      {
        "id": "plan",
        "layer": "cli",
        "path_prefix": "src/codist/plan.py",
        "responsibility": "-m codist.plan 的参数解析、退出码与拒绝码输出",
        "change_reason": "派生视图命令的退出码或命令表面变化"
      }
    ],
    "forbidden_edges": [
      {
        "from": "domain",
        "to": "io",
        "reason": "纯函数层不得触碰文件系统"
      },
      {
        "from": "domain",
        "to": "cli",
        "reason": "纯函数层不得依赖入口"
      },
      {
        "from": "io",
        "to": "cli",
        "reason": "存储层不得依赖入口；入口只做分发"
      }
    ],
    "ceilings": {
      "file_lines": 400,
      "type_members": 15,
      "method_lines": 60
    },
    "entrypoints": [
      {
        "id": "EP-01",
        "kind": "cli",
        "created_by": "T01",
        "invoke": "{python} -m codist.ledger rotate --force [--root PATH]",
        "auth": "none",
        "limits": {
          "timeout_s": 30
        },
        "e2e": {
          "cmd": "{python} -m codist.ledger rotate --force --root tests/fixtures/replay",
          "expect_exit": 0
        }
      },
      {
        "id": "EP-02",
        "kind": "cli",
        "created_by": "T01",
        "invoke": "{python} -m codist.ledger verify --full [--root PATH]",
        "auth": "none",
        "limits": {
          "timeout_s": 120
        },
        "e2e": {
          "cmd": "{python} -m codist.ledger verify --full --root tests/fixtures/replay",
          "expect_exit": 0
        }
      },
      {
        "id": "EP-03",
        "kind": "cli",
        "created_by": "T01",
        "invoke": "{python} -m codist.ledger recover [--root PATH]（解析归 T01；恢复步骤归 T02 的 ledger_recover）",
        "auth": "none",
        "limits": {
          "timeout_s": 60
        },
        "e2e": {
          "cmd": "{python} -m codist.ledger recover --root tests/fixtures/replay",
          "expect_exit": 0
        }
      },
      {
        "id": "EP-04",
        "kind": "cli",
        "created_by": "T04",
        "invoke": "{python} -m codist.plan --check [--root PATH]",
        "auth": "none",
        "limits": {
          "timeout_s": 60
        },
        "e2e": {
          "cmd": "{python} -m codist.plan --check",
          "expect_exit": 0
        }
      },
      {
        "id": "EP-05",
        "kind": "cli",
        "created_by": "T05",
        "invoke": "{python} -m codist.scope_drift check --diff PATH --drawing PATH --task TASK_ID [--root PATH]",
        "auth": "none",
        "limits": {
          "timeout_s": 30
        },
        "e2e": {
          "cmd": "{python} -m codist.scope_drift check --diff tests/fixtures/scope-drift/import-only.diff --drawing drawings/DRW-0001.md --task T01",
          "expect_exit": 0
        }
      },
      {
        "id": "EP-06",
        "kind": "cli",
        "created_by": "T07",
        "invoke": "{python} -m codist.dsh_bridge new --title T --prompt-file P --workspace W [--base host:port] [--credentials PATH]",
        "auth": "本地 cookie 签名：密钥取自 DSH_HOME 下 .credentials.yaml 的 client-connection/browser-session，只读内存",
        "limits": {
          "timeout_s": 60
        },
        "e2e": {
          "cmd": "{python} -m unittest tests.test_dsh_bridge",
          "expect_exit": 0
        }
      },
      {
        "id": "EP-07",
        "kind": "cli",
        "created_by": "T01",
        "invoke": "{python} -m codist.prd check prd/PRD-0001.md",
        "auth": "none",
        "limits": {
          "timeout_s": 60
        },
        "e2e": {
          "cmd": "{python} -m codist.prd check prd/PRD-0001.md",
          "expect_exit": 0
        }
      },
      {
        "id": "EP-08",
        "kind": "cli",
        "created_by": "T06",
        "invoke": "{python} -m codist.drawing check drawings/DRW-0001.md",
        "auth": "none",
        "limits": {
          "timeout_s": 120
        },
        "e2e": {
          "cmd": "{python} -m codist.drawing check drawings/DRW-0001.md",
          "expect_exit": 0
        }
      },
      {
        "id": "EP-09",
        "kind": "cli",
        "created_by": "T06",
        "invoke": "{python} -m codist.milestones confirm docs/MILESTONES.draft.md",
        "auth": "none；e2e 只跑只读的 check：confirm 会写账本事件，自检不在真仓库上跑它",
        "limits": {
          "timeout_s": 60
        },
        "e2e": {
          "cmd": "{python} -m codist.milestones check docs/MILESTONES.draft.md",
          "expect_exit": 0
        }
      }
    ],
    "wiring": [
      {
        "id": "W-01",
        "from": "entrypoint:EP-01",
        "to": "ledger#main",
        "negative_case": "不带子命令时退出 3 并打印 E_USAGE",
        "e2e": {
          "cmd": "{python} -m codist.ledger rotate --force --root tests/fixtures/replay",
          "expect_exit": 0
        },
        "negative": {
          "cmd": "{python} -m codist.ledger",
          "expect_exit": 3
        }
      },
      {
        "id": "W-02",
        "from": "ledger#main",
        "to": "ledger_store#rotate",
        "negative_case": "账本不存在时退出 2 并打印 E_LEDGER_MISSING，不创建空段",
        "e2e": {
          "cmd": "{python} -m codist.ledger rotate --force --root tests/fixtures/replay",
          "expect_exit": 0
        },
        "negative": {
          "cmd": "{python} -m codist.ledger rotate --force --root tests/fixtures/no-ledger",
          "expect_exit": 2
        }
      },
      {
        "id": "W-03",
        "from": "entrypoint:EP-02",
        "to": "ledger#main",
        "negative_case": "未知旗标时退出 3 并打印 E_USAGE",
        "e2e": {
          "cmd": "{python} -m codist.ledger verify --full",
          "expect_exit": 0
        },
        "negative": {
          "cmd": "{python} -m codist.ledger verify --full --bogus",
          "expect_exit": 3
        }
      },
      {
        "id": "W-04",
        "from": "ledger#main",
        "to": "ledger_store#verify",
        "negative_case": "归档段被改写时退出 2 并打印 E_SEGMENT_TAMPERED，点名段与 seq",
        "e2e": {
          "cmd": "{python} -m codist.ledger verify --full",
          "expect_exit": 0
        },
        "negative": {
          "cmd": "{python} -m codist.ledger verify --full --root tests/fixtures/tampered",
          "expect_exit": 2
        }
      },
      {
        "id": "W-05",
        "from": "ledger_store#verify",
        "to": "ledger_core#verify_chain",
        "negative_case": "链在同一段内断开时退出 2 且指出 seq，不允许跳过继续",
        "e2e": {
          "cmd": "{python} -m codist.ledger verify --full",
          "expect_exit": 0
        },
        "negative": {
          "cmd": "{python} -m codist.ledger verify --full --root tests/fixtures/tampered",
          "expect_exit": 2
        }
      },
      {
        "id": "W-06",
        "from": "entrypoint:EP-03",
        "to": "ledger#main",
        "negative_case": "账本不存在时退出 2 并打印 E_LEDGER_MISSING",
        "e2e": {
          "cmd": "{python} -m codist.ledger recover --root tests/fixtures/replay",
          "expect_exit": 0
        },
        "negative": {
          "cmd": "{python} -m codist.ledger recover --root tests/fixtures/no-ledger",
          "expect_exit": 2
        }
      },
      {
        "id": "W-07",
        "from": "ledger#main",
        "to": "ledger_store#recover",
        "negative_case": "HEAD 与链不符时写一条 system.recovered 后仍退出 0；账本缺失才退出 2",
        "e2e": {
          "cmd": "{python} -m codist.ledger recover --root tests/fixtures/replay",
          "expect_exit": 0
        },
        "negative": {
          "cmd": "{python} -m codist.ledger recover --root tests/fixtures/no-ledger",
          "expect_exit": 2
        }
      },
      {
        "id": "W-08",
        "from": "entrypoint:EP-04",
        "to": "plan#main",
        "negative_case": "派生视图过期时退出 2，不静默重算",
        "e2e": {
          "cmd": "{python} -m codist.plan --check",
          "expect_exit": 0
        },
        "negative": {
          "cmd": "{python} -m codist.plan --check --root tests/fixtures/stale-plan",
          "expect_exit": 2
        }
      },
      {
        "id": "W-09",
        "from": "plan_model#load_events",
        "to": "ledger_store#events",
        "negative_case": "输入缺失时退出 3（不是 2），不允许把「没有事件」当成正常派生",
        "e2e": {
          "cmd": "{python} -m codist.plan --check",
          "expect_exit": 0
        },
        "negative": {
          "cmd": "{python} -m codist.plan --check --root tests/fixtures/no-ledger",
          "expect_exit": 3
        }
      },
      {
        "id": "W-10",
        "from": "ledger_recover#_recover",
        "to": "ledger_core#allowed_roles",
        "negative_case": "role=worker 与 role=system 写 system.recovered 必须被拒并报 E_CAPABILITY；该拒绝由 test_ledger_recover 断言，CLI 上没有第二个入口能触发它",
        "e2e": {
          "cmd": "{python} -m codist.ledger recover --root tests/fixtures/replay",
          "expect_exit": 0
        },
        "negative": {
          "cmd": "{python} -m unittest tests.test_ledger_recover",
          "expect_exit": 0
        }
      },
      {
        "id": "W-11",
        "from": "entrypoint:EP-05",
        "to": "scope_drift#check",
        "negative_case": "已声明 import_only 的文件出现非 import 变更行时退出 2，首行点名 E_SCOPE_DRIFT 与行号",
        "e2e": {
          "cmd": "{python} -m codist.scope_drift check --diff tests/fixtures/scope-drift/import-only.diff --drawing drawings/DRW-0001.md --task T01",
          "expect_exit": 0
        },
        "negative": {
          "cmd": "{python} -m codist.scope_drift check --diff tests/fixtures/scope-drift/impl-line.diff --drawing drawings/DRW-0001.md --task T01",
          "expect_exit": 2
        }
      },
      {
        "id": "W-12",
        "from": "entrypoint:EP-06",
        "to": "dsh_bridge#main",
        "negative_case": "连不上时退出 2 并打印 E_DSH_UNREACHABLE，不留 traceback",
        "e2e": {
          "cmd": "{python} -m unittest tests.test_dsh_bridge",
          "expect_exit": 0
        },
        "negative": {
          "cmd": "{python} -m codist.dsh_bridge new --title t --prompt-file tests/fixtures/dsh/prompt.txt --workspace W --credentials tests/fixtures/dsh/credentials.yaml --base 127.0.0.1:9",
          "expect_exit": 2
        }
      },
      {
        "id": "W-13",
        "from": "dsh_bridge#main",
        "to": "dsh_bridge#sign_cookie",
        "negative_case": "密钥文件缺失时退出 2 并打印 E_DSH_AUTH，且不打印密钥",
        "e2e": {
          "cmd": "{python} -m unittest tests.test_dsh_bridge",
          "expect_exit": 0
        },
        "negative": {
          "cmd": "{python} -m codist.dsh_bridge new --title t --prompt-file tests/fixtures/dsh/prompt.txt --workspace W --credentials tests/fixtures/dsh/missing.yaml --base 127.0.0.1:9",
          "expect_exit": 2
        }
      },
      {
        "id": "W-14",
        "from": "dsh_bridge#main",
        "to": "dsh_bridge#create_session",
        "negative_case": "服务端 ok:false 时退出 2 并打印 E_DSH_CREATE_REJECTED，不重试、不自造 sessionId（这条拒绝只可能在测试的假端点上复现，真实端点不会替我们演 ok:false）",
        "e2e": {
          "cmd": "{python} -m unittest tests.test_dsh_bridge",
          "expect_exit": 0
        },
        "negative": {
          "cmd": "{python} -m unittest tests.test_dsh_bridge",
          "expect_exit": 0
        }
      },
      {
        "id": "W-15",
        "from": "dsh_bridge#main",
        "to": "dsh_bridge#send_prompt",
        "negative_case": "第一次 POST 失败时不得再发第二次：提示不许投进一个没建成的会话（这条拒绝只可能在测试的假端点上复现，真实端点不会替我们演 ok:false）",
        "e2e": {
          "cmd": "{python} -m unittest tests.test_dsh_bridge",
          "expect_exit": 0
        },
        "negative": {
          "cmd": "{python} -m unittest tests.test_dsh_bridge",
          "expect_exit": 0
        }
      },
      {
        "id": "W-16",
        "from": "prd#main",
        "to": "prd#_full",
        "negative_case": "半账本上 prd check 退出 2 且首行是 E_SEGMENT_TAMPERED，不是 3「内部错误」（由 tests.test_cli_exit 在临时副本上断言，CLI 上没有第二条只读入口能触发它）",
        "e2e": {
          "cmd": "{python} -m codist.prd check prd/PRD-0001.md",
          "expect_exit": 0
        },
        "negative": {
          "cmd": "{python} -m unittest tests.test_prd_register",
          "expect_exit": 0
        }
      },
      {
        "id": "W-17",
        "from": "prd#_full",
        "to": "ledger_store#events",
        "negative_case": "读取面遇到结构损坏抛带码拒绝，由 W-16 的出口转成 2；读取路径不重建（由 tests.test_cli_exit 在临时副本上断言，CLI 上没有第二条只读入口能触发它）",
        "e2e": {
          "cmd": "{python} -m codist.prd check prd/PRD-0001.md",
          "expect_exit": 0
        },
        "negative": {
          "cmd": "{python} -m unittest tests.test_prd_register",
          "expect_exit": 0
        }
      },
      {
        "id": "W-18",
        "from": "drawing#main",
        "to": "ledger_store#events",
        "negative_case": "半账本上 drawing check 退出 2 并首行带码，不是 3「内部错误」（由 tests.test_cli_exit 在临时副本上断言，CLI 上没有第二条只读入口能触发它）",
        "e2e": {
          "cmd": "{python} -m codist.drawing check drawings/DRW-0001.md",
          "expect_exit": 0
        },
        "negative": {
          "cmd": "{python} -m unittest tests.test_cli_exit",
          "expect_exit": 0
        }
      },
      {
        "id": "W-19",
        "from": "milestones#main",
        "to": "ledger_store#events",
        "negative_case": "半账本上 milestones confirm 退出 2 并首行带码，不是 traceback（由 tests.test_cli_exit 在临时副本上断言，CLI 上没有第二条只读入口能触发它）",
        "e2e": {
          "cmd": "{python} -m codist.milestones check docs/MILESTONES.draft.md",
          "expect_exit": 0
        },
        "negative": {
          "cmd": "{python} -m unittest tests.test_cli_exit",
          "expect_exit": 0
        }
      },
      {
        "id": "W-20",
        "from": "entrypoint:EP-07",
        "to": "prd#main",
        "negative_case": "半账本上 prd check 退出 2 并首行带码，不退化成 3「内部错误」（由 tests.test_cli_exit 在临时副本上断言，CLI 上没有第二条只读入口能触发它）",
        "e2e": {
          "cmd": "{python} -m codist.prd check prd/PRD-0001.md",
          "expect_exit": 0
        },
        "negative": {
          "cmd": "{python} -m unittest tests.test_prd_register",
          "expect_exit": 0
        }
      },
      {
        "id": "W-21",
        "from": "entrypoint:EP-08",
        "to": "drawing#main",
        "negative_case": "半账本上 drawing check 退出 2 并首行带码，不退化成 3「内部错误」（由 tests.test_cli_exit 在临时副本上断言，CLI 上没有第二条只读入口能触发它）",
        "e2e": {
          "cmd": "{python} -m codist.drawing check drawings/DRW-0001.md",
          "expect_exit": 0
        },
        "negative": {
          "cmd": "{python} -m unittest tests.test_cli_exit",
          "expect_exit": 0
        }
      },
      {
        "id": "W-22",
        "from": "entrypoint:EP-09",
        "to": "milestones#main",
        "negative_case": "半账本上 milestones confirm 退出 2 并首行带码，不是 traceback（由 tests.test_cli_exit 在临时副本上断言；check 全程不读账本，别拿它当证据）",
        "e2e": {
          "cmd": "{python} -m codist.milestones check docs/MILESTONES.draft.md",
          "expect_exit": 0
        },
        "negative": {
          "cmd": "{python} -m unittest tests.test_cli_exit",
          "expect_exit": 0
        }
      },
      {
        "id": "W-23",
        "from": "ledger_store#events",
        "to": "ledger_codes#spec",
        "negative_case": "结构损坏抛的码必须来自码表，不许现编字符串；测试断言码本身",
        "e2e": {
          "cmd": "{python} -m unittest tests.test_ledger_codes",
          "expect_exit": 0
        },
        "negative": {
          "cmd": "{python} -m codist.ledger verify --full --root tests/fixtures/no-ledger",
          "expect_exit": 2
        }
      },
      {
        "id": "W-24",
        "from": "plan#main",
        "to": "plan_model#load_events",
        "negative_case": "半账本上 plan 退出 2 并首行带码（由 tests.test_plan_segments 的子进程用例断言）",
        "e2e": {
          "cmd": "{python} -m codist.plan --check",
          "expect_exit": 0
        },
        "negative": {
          "cmd": "{python} -m unittest tests.test_plan_segments",
          "expect_exit": 0
        }
      },
      {
        "id": "W-25",
        "from": "ledger_store#recover",
        "to": "ledger_recover#_recover",
        "negative_case": "归档齐全但 current.jsonl 缺失时补建空 current 且不写事件（崩在改名与新建之间）",
        "e2e": {
          "cmd": "{python} -m codist.ledger recover --root tests/fixtures/replay",
          "expect_exit": 0
        },
        "negative": {
          "cmd": "{python} -m unittest tests.test_ledger_recover",
          "expect_exit": 0
        }
      }
    ]
  },
  "tasks": [
    {
      "task_id": "T01",
      "title": "跨段读取面、切段与 HEAD",
      "kind": "build",
      "depends_on": [],
      "prerequisite": [
        "prd_registered(PRD-0001,11)"
      ],
      "deliverables": [
        {
          "id": "D-01",
          "kind": "artifact",
          "name": "ledger_store#events / last",
          "shape": "events() 按 seq 升序读全部段；seq 空洞、段重名、段缺失一律硬失败并报 E_SEGMENT_TAMPERED，不许跳过或吞掉；ledger/ 整个不存在按零事件返回（不是缺段，否则重建路径永远走不通）；不校验哈希链。last() 返回最后一条或 None"
        },
        {
          "id": "D-02",
          "kind": "command",
          "name": "codist.ledger rotate --force",
          "shape": "顺序：①把 current.jsonl 改名为 archive/segment-<首seq，六位零填充>.jsonl ②新建空 current ③原子替换 HEAD。current 为空时退出 0、不产生新段、不改 HEAD；ledger/ 不存在或 current.jsonl 缺失时退出 2（E_LEDGER_MISSING），不造空段；崩在①与②之间时 current 缺失但归档齐全，按 REQ-50 由 recover 补建，rotate 不在这里自作主张"
        },
        {
          "id": "D-03",
          "kind": "artifact",
          "name": "ledger/HEAD.json",
          "shape": "固定 5 键 schema/segment/first_seq/last_seq/last_hash，键排序、LF、原子替换，无时间戳/主机名/绝对路径。segment 是链尾所在段的相对路径：通常 current.jsonl，rotate 归档后指向 archive/segment-<首seq六位>.jsonl，必须真实存在且含 last_seq/last_hash。三个 seq/hash 是账本全局，rotate 只改 segment 不改它们。旧格式（seg/head_hash/snapshot_seq）与缺键当缓存缺失：静默重建，不写事件"
        },
        {
          "id": "D-04",
          "kind": "artifact",
          "name": "Ledger.append 的高水位切段",
          "shape": "追加前若当前段用量已达上限 90%（8 MiB 或 20000 条任一）就先切段再写；写后超 100% 也照常写完，不截断不回滚；跨段后 seq 连续、prev_hash 接得上前一段的段尾"
        },
        {
          "id": "D-05",
          "kind": "command",
          "name": "codist.ledger verify --full",
          "shape": "按 seq 升序扫全部段，跨段校验 prev_hash；拒绝时 stderr 首行是 E_SEGMENT_TAMPERED 或 E_HEAD_MISMATCH 加段名与 seq；只读，不写事件"
        },
        {
          "id": "D-06",
          "kind": "artifact",
          "name": "src/codist/ledger.py",
          "shape": "只做 argparse 与退出码；不重导出；拒绝时打印 {code}: {detail}；用法错误 3，校验拒绝 2。同一任务内把 prd.py、drawing.py、milestones.py、prd_consistency.py 与 4 个测试文件的 import 改到 ledger_store/ledger_core，并把 test_ledger.py 的 HEAD 断言迁到 last_hash；旧格式用例落在 test_ledger_split"
        },
        {
          "id": "D-07",
          "kind": "artifact",
          "name": "tests/fixtures/replay/、tests/fixtures/tampered/、tests/fixtures/no-ledger/",
          "shape": "replay 是含三条已注册事件的账本根，写盘类 CLI 步骤都指向它（重复执行时 current 可能为空，按 REQ-50 视为幂等，不要求每次都有新段）；tampered 是两个段（current + archive/segment-000001.jsonl），归档段里改过一条事件的 prev_hash；no-ledger 是没有 ledger/ 的目录，靠 .gitkeep 入库"
        },
        {
          "id": "D-08",
          "kind": "artifact",
          "name": "tests/test_layers.py",
          "shape": "只查本任务交付的模块：ledger.py 不被任何模块 import；ledger_core 不 import 文件系统与 ledger_store；ledger_store 不 import ledger；ledger_codes 只放码表，除 __future__ 外不 import 模块；命中 HEAD 时不得退化成全量读取（用计数器断言）"
        },
        {
          "id": "D-09",
          "kind": "artifact",
          "name": "tests/test_ledger_read.py",
          "shape": "切段前后同一消费者读取结果逐字相同；缺段、重名、seq 空洞三种输入都必须报 E_SEGMENT_TAMPERED；该文件就是 AC-63 的收据"
        },
        {
          "id": "D-10",
          "kind": "artifact",
          "name": "拒绝码登记",
          "shape": "新建独立的 src/codist/ledger_codes.py 登记 E_LEDGER_MISSING / E_SEGMENT_TAMPERED / E_HEAD_MISMATCH / E_CAPABILITY，每个带 fix，配 tests/test_ledger_codes.py 兜底；E_USAGE 留在 ledger.py，不进任何码表。不要动 PRD 的 codes.py（它有码表计数测试，数字别抄进图纸）"
        },
        {
          "id": "D-11",
          "kind": "artifact",
          "name": "tests/test_ledger_split.py 与 tests/test_watermark.py",
          "shape": "C-01/C-03 的收据是 test_ledger_split（跨段读取、rotate、HEAD、空段幂等、current 缺失为 2、拒绝码），C-04 的收据是 test_watermark；两个文件都由本任务交付"
        },
        {
          "id": "D-12",
          "kind": "artifact",
          "name": "tests/baseline-ids.txt",
          "shape": "写任何新测试**之前**先跑一次全量 discover，把用例 id 排序落进本文件（rev15 登记时的 245 条）。只许新增、不许改名；确需改名的在文件末尾写一行 rename: <旧id> -> <新id>，比对器认这一行"
        },
        {
          "id": "D-13",
          "kind": "artifact",
          "name": "tests/test_baseline_gate.py",
          "shape": "unittest 用例：只加载并运行基线清单里的 245 个 id（排除自己在内），全部通过才算过；另带一组负例自测——缺一条 id、或未登记的改名，比较器必须判 fail。只读，不许自己写基线"
        },
        {
          "id": "D-14",
          "kind": "artifact",
          "name": "prd check 的结构损坏出口",
          "shape": "prd 的 main 只加一条 except：把带码的账本拒绝转成退出 2 与首行 {code}: {detail}，不动校验逻辑；tests/test_prd_register.py 的「空账本」夹具改成删整个 ledger/，并补一条半账本→退出 2 的断言"
        },
        {
          "id": "D-15",
          "kind": "artifact",
          "name": "能力表闭集与 E_CAPABILITY",
          "shape": "能力表分两步补，顺序不能反：①把 _CAPABILITIES 补到 EVENT_TYPES 的 31 个类型，现有 10 条映射原样保留（六条 validator 写路径靠它们），其余 21 条按 REQ-03 登记发起者；②把未登记类型的返回值从 supervisor 默认改为空集 frozenset()，append 对未登记事件类型改抛 E_CAPABILITY（现为 E_SEGMENT_TAMPERED）。只修能力表与拒绝码；REQ-03 的 capability.denied 留痕已由 AC-05（T03 C-19）补齐，本条不再记欠账。"
        },
        {
          "id": "D-16",
          "kind": "artifact",
          "name": "E_LEDGER_BUSY 与四个有锁入口",
          "shape": "新增 E_LEDGER_BUSY（码表 4→5，带 fix），LedgerBusy.code 用它。实测：真实持锁下 drawing / plan --check / plan --write / milestones confirm 退 4、首行 E_LEDGER_BUSY；prd check（已注册版）与 ledger verify 退 0；ledger rotate/recover 退 2、首行同码。prd register 的持锁出口不在 C-21 里。prd_consistency.LEDGER_CODES 不动。"
        },
        {
          "id": "D-17",
          "kind": "artifact",
          "name": "recover 的解析归 T01",
          "shape": "按符号拆不按文件拆：`-m codist.ledger recover` 的参数解析与退出码归 `ledger#main`（T01）；`ledger_store#recover` 是 T01 拥有的公开薄包装（只转调），恢复步骤归 T02 的 `ledger_recover#_recover`，T02 本轮不动。rev21 的历史提交 31d1d34 确实改了 ledger.py，--task T02 判它仍是 E_SCOPE_DRIFT，那是历史事实，不改写也不洗掉"
        },
        {
          "id": "D-18",
          "kind": "artifact",
          "name": ".gitignore 锁规则冗余",
          "shape": "已按修订执行：撤掉被覆盖的 `ledger/*.lock`，只留覆盖者 `**/ledger/*.lock`。收据是 `tests.test_gitignore_lock_rule`：两条 `git check-ignore` 都命中覆盖者；临时副本里造锁文件确认被忽略，再做一条对照（去掉覆盖者后夹具锁文件不再被忽略）"
        }
      ],
      "expected": [
        {
          "id": "X-01",
          "kind": "machine",
          "run": "C-03",
          "assert": "rotate 后 archive 多 1 段且段名含首 seq、HEAD 的 last_seq/last_hash 不变、空段再 rotate 为 0 且不新增段；ledger 缺失为 2，ledger 在而 current.jsonl 缺失也为 2（E_LEDGER_MISSING）且不造空段"
        },
        {
          "id": "X-02",
          "kind": "machine",
          "run": "C-04",
          "assert": "段用量到 90% 后下一次 append 落进新段，旧段字节数不再增长；写后超过 100% 的事件完整落在段尾"
        },
        {
          "id": "X-03",
          "kind": "machine",
          "run": "C-06",
          "assert": "篡改夹具被拒，退出 2 且 stderr 首行含 E_SEGMENT_TAMPERED"
        },
        {
          "id": "X-04",
          "kind": "machine",
          "run": "C-07",
          "assert": "分层与导入面断言全部通过；D-09 的三种缺段输入都被拒并带 E_SEGMENT_TAMPERED"
        },
        {
          "id": "X-05",
          "kind": "machine",
          "run": "C-11",
          "assert": "C-11 退出 0：基线里的用例 id 全部在场且通过；删掉一条、或改名不登记，C-11 必须退出 1"
        },
        {
          "id": "X-06",
          "kind": "machine",
          "run": "C-09",
          "assert": "用法错误退出 3，与校验拒绝的 2 区分得开；C-10 的未知旗标同为 3"
        },
        {
          "id": "X-07",
          "kind": "machine",
          "run": "C-12",
          "assert": "半账本上 prd check 退出 2 且首行带 E_SEGMENT_TAMPERED（不是 3「内部错误」）；空账本仍按缓存重建；全量 discover 与基线 gate 保持绿"
        },
        {
          "id": "X-08",
          "kind": "machine",
          "run": "C-14",
          "assert": "set(_CAPABILITIES) == EVENT_TYPES；现有 10 条映射逐条不变；allowed_roles(\"not.a.type\") == frozenset()；append 未登记类型报 E_CAPABILITY"
        },
        {
          "id": "X-09",
          "kind": "machine",
          "run": "C-15",
          "assert": "真实持锁（另一子进程用 OS 文件锁持住 ledger/.lock）下：写入口 drawing check / plan --check / plan --write / milestones confirm 退 4 且首行 E_LEDGER_BUSY；ledger rotate 退 2 且点名该码；只读面（已注册版 prd check、ledger verify）不吃锁、退 0。收据 tests.test_ledger_busy（mock 接住）+ tests.test_ledger_busy_real（真锁传播）"
        },
        {
          "id": "X-10",
          "kind": "machine",
          "run": "C-16",
          "assert": "只剩一条 `*.lock` 规则 `**/ledger/*.lock`；两条 git check-ignore 都命中它；去掉覆盖者后夹具锁文件不再被忽略（对照）；临时副本里真跑 rotate 后锁文件仍被忽略且不出现在 git status（C-16）"
        }
      ],
      "must_not": [
        "不得改写任何已归档段的内容",
        "不得用主机时间或绝对路径决定段号",
        "不得在写后超过 100% 时截断或回滚已写入的事件",
        "不得改 plan_model.py：它的读取面归 T04；wiring 不授予写权，T01 不得修改",
        "不得在 ledger.py 里重导出符号，也不得让任何模块 import 它；ledger_core 不得依赖 ledger_store 或 ledger"
      ],
      "steps": [
        {
          "action": "落基线：在写任何新测试之前跑一次全量 discover，把用例 id 排序写进 tests/baseline-ids.txt",
          "run": {
            "id": "C-00",
            "cmd": "{python} -m unittest discover -s tests -t .",
            "expect_exit": 0
          },
          "n": 1
        },
        {
          "n": 2,
          "action": "写跨段读取、rotate、HEAD 与拒绝码的对抗测试（先红）",
          "run": {
            "id": "C-01",
            "cmd": "{python} -m unittest tests.test_ledger_split",
            "expect_exit": 1
          },
          "intent": "red",
          "expect": "失败且原因匹配：跨段读取与 rotate 尚未实现，不是测试自身写错"
        },
        {
          "n": 3,
          "action": "实现读取面、rotate 与 HEAD，并让 CLI 长出来（含 prd 的拒绝出口与空账本夹具，见 D-14）",
          "run": {
            "id": "C-02",
            "cmd": "{python} -m codist.ledger rotate --force --root tests/fixtures/replay",
            "expect_exit": 0
          }
        },
        {
          "n": 4,
          "action": "复跑第 2 步（C-01）那份测试，必须转绿",
          "run": {
            "id": "C-03",
            "cmd": "{python} -m unittest tests.test_ledger_split",
            "expect_exit": 0
          }
        },
        {
          "n": 5,
          "action": "实现追加路径的高水位判定并跑水线测试",
          "run": {
            "id": "C-04",
            "cmd": "{python} -m unittest tests.test_watermark",
            "expect_exit": 0
          }
        },
        {
          "n": 6,
          "action": "切段后跑一次全量校验",
          "run": {
            "id": "C-05",
            "cmd": "{python} -m codist.ledger verify --full --root tests/fixtures/replay",
            "expect_exit": 0
          }
        },
        {
          "n": 7,
          "action": "拿篡改夹具验拒绝路径",
          "run": {
            "id": "C-06",
            "cmd": "{python} -m codist.ledger verify --full --root tests/fixtures/tampered",
            "expect_exit": 2
          }
        },
        {
          "n": 8,
          "action": "验分层与导入面",
          "run": {
            "id": "C-07",
            "cmd": "{python} -m unittest tests.test_layers tests.test_ledger_read",
            "expect_exit": 0
          }
        },
        {
          "n": 9,
          "action": "全量回归，确认拆分没弄坏既有调用方",
          "run": {
            "id": "C-08",
            "cmd": "{python} -m unittest discover -s tests -t .",
            "expect_exit": 0
          }
        },
        {
          "n": 10,
          "action": "不带子命令时必须被当成用法错误",
          "run": {
            "id": "C-09",
            "cmd": "{python} -m codist.ledger",
            "expect_exit": 3
          }
        },
        {
          "n": 11,
          "action": "未知旗标必须被当成用法错误，且与校验拒绝区分开",
          "run": {
            "id": "C-10",
            "cmd": "{python} -m codist.ledger verify --full --bogus",
            "expect_exit": 3
          }
        },
        {
          "action": "对基线：基线里的每条用例 id 都还在、都通过，且比较器的负例自测也通过",
          "run": {
            "id": "C-11",
            "cmd": "{python} -m unittest tests.test_baseline_gate",
            "expect_exit": 0
          },
          "n": 12
        },
        {
          "n": 13,
          "action": "账本结构损坏时 prd check 必须是带码拒绝，空账本仍按缓存重建",
          "run": {
            "id": "C-12",
            "cmd": "{python} -m unittest tests.test_prd_register",
            "expect_exit": 0
          }
        },
        {
          "n": 14,
          "action": "验能力表闭集与 append 的 E_CAPABILITY",
          "run": {
            "id": "C-14",
            "cmd": "{python} -m unittest tests.test_capability_table",
            "expect_exit": 0
          }
        },
        {
          "n": 15,
          "action": "验并发码与四个入口的出口",
          "run": {
            "id": "C-15",
            "cmd": "{python} -m unittest tests.test_ledger_busy tests.test_ledger_busy_real",
            "expect_exit": 0
          }
        },
        {
          "n": 16,
          "action": "验 .gitignore 只剩覆盖者：两条 check-ignore 命中，且对照组证明它不是装饰",
          "run": {
            "id": "C-16",
            "cmd": "{python} -m unittest tests.test_gitignore_lock_rule",
            "expect_exit": 0
          }
        }
      ],
      "done_when": {
        "evidence": [
          "C-00",
          "C-01",
          "C-02",
          "C-03",
          "C-04",
          "C-05",
          "C-06",
          "C-07",
          "C-08",
          "C-09",
          "C-10",
          "C-11",
          "C-12",
          "C-14",
          "C-15",
          "C-16"
        ],
        "fail": [
          "C-01 退出 1 但原因是测试本身写错或导入失败",
          "current 非空时 C-02 退出 0 却没有新段（空实现的假绿）；current 为空时不许因此判失败",
          "C-04 通过但写后超过 100% 时发生截断或回滚",
          "C-06 退出 2 但 stderr 没有 E_SEGMENT_TAMPERED",
          "C-08 出现拆分前就通过、拆分后失败的用例",
          "C-11 退出 0 但基线里少了一条 id（比对器被改成永远 0）",
          "C-12 通过但半账本上是 traceback 或退出 3：断言只看了退出码 0 不够，必须看首行码"
        ]
      },
      "traces": {
        "prd": {
          "id": "PRD-0001",
          "rev": 11,
          "hash": "975fdf07cbfeca0b659423aa93924c091e7f84458cb0db569a8cb8bdf3a8776e"
        },
        "req_refs": [
          "REQ-01",
          "REQ-03",
          "REQ-04",
          "REQ-06",
          "REQ-47",
          "REQ-50",
          "REQ-51",
          "REQ-54"
        ],
        "ac_refs": [
          "AC-01",
          "AC-05",
          "AC-06",
          "AC-63",
          "AC-66",
          "AC-67",
          "AC-70"
        ]
      },
      "touches": [
        "persistence",
        "errors"
      ],
      "declarations": {
        "authority_of": [
          "ledger#main",
          "ledger_store#rotate",
          "ledger_store#verify",
          "ledger_store#events",
          "ledger_core#verify_chain",
          "ledger_core#allowed_roles",
          "prd#main",
          "prd#_full",
          "ledger_codes#spec",
          "ledger_store#recover"
        ],
        "idempotency": {
          "key": [
            "type",
            "last_hash"
          ],
          "unique": [
            "type",
            "last_hash"
          ],
          "transaction": "单写者持锁内完成切段、HEAD 替换与追加"
        },
        "error_taxonomy": [
          "input",
          "conflict",
          "not_found",
          "system"
        ],
        "import_only": [
          "src/codist/drawing.py",
          "src/codist/milestones.py",
          "src/codist/prd_consistency.py",
          "tests/test_drawing_contract.py"
        ],
        "writes": [
          ".gitignore"
        ]
      }
    },
    {
      "task_id": "T02",
      "title": "冷启动恢复与 system.recovered 的唯一写者",
      "kind": "build",
      "depends_on": [
        "T01"
      ],
      "prerequisite": [
        "task_accepted(T01)"
      ],
      "deliverables": [
        {
          "id": "D-01",
          "kind": "command",
          "name": "codist.ledger recover",
          "shape": "命中即止：① ledger/ 不存在 → 2（E_LEDGER_MISSING）；② 读取面报 seq 空洞/段重名或哈希链不通过 → 2（E_SEGMENT_TAMPERED）；③ HEAD 读不出（缺失/旧键/非法）→ 重建不写；④ HEAD 的首/尾 seq 落在链的**范围外**（小于链首=头丢段，大于链尾=尾丢段）→ 2；落在范围内只走⑤⑥，不许拒；⑤ 范围对得上且该 seq hash 一致 → 只重建不写；⑥ 同 seq hash 不一致 → 写一条 system.recovered 再重建，幂等。重建后补建缺失的 current.jsonl（不写事件）"
        },
        {
          "id": "D-02",
          "kind": "artifact",
          "name": "system.recovered 的能力登记",
          "shape": "能力表里 system.recovered 只允许 validator，那一行由 T01 的 ledger_core 交付；recover 用 actor {role:validator,id:codist.ledger} 写入，payload 固定 {head_seq, head_last_hash, chain_len}，幂等键 (type,last_hash)；role=worker 与 role=system 写入被拒并报 E_CAPABILITY"
        },
        {
          "id": "D-03",
          "kind": "command",
          "name": "codist.ledger verify --full（加固）",
          "shape": "verify --full 的拒绝收据（实现归 T01 的 ledger_store#verify）：归档段被改写点名段与 seq；缺段报 E_SEGMENT_TAMPERED 并点名期望与实际；本任务只加断言，不改 verify 的实现"
        }
      ],
      "expected": [
        {
          "id": "X-01",
          "kind": "machine",
          "run": "C-03",
          "assert": "删 HEAD 后重建且事件数不变；改坏 last_hash 后首次 +1 条 system.recovered、二次 +0；删链尾归档段、删链首归档段、改中间段一条 payload 三种都在 2 上被拒并报 E_SEGMENT_TAMPERED；归档齐全但 current.jsonl 缺失（崩在改名与新建之间）时补建空 current 并退出 0；HEAD.last_seq 落后链尾（事件已落盘、HEAD 没更新，也就是最普通的崩溃）时只重建 HEAD、不拒绝"
        },
        {
          "id": "X-02",
          "kind": "machine",
          "run": "C-03",
          "assert": "role=validator 写入成功且同一 last_hash 只一条；role=worker 与 role=system 写入被拒并报 E_CAPABILITY"
        },
        {
          "id": "X-03",
          "kind": "machine",
          "run": "C-04",
          "assert": "全量测试 0 失败"
        }
      ],
      "must_not": [
        "不得把缓存缺失当作账本损坏",
        "不得静默修复被改过的归档段",
        "不得让 verify 写任何事件",
        "不得为了校验方便重排或重写段文件",
        "不得把修复面（直接看 archive/ 与 HEAD）当成第二个读取面：消费者仍然只许走读取面"
      ],
      "steps": [
        {
          "n": 1,
          "action": "写冷启动两条分支、幂等与能力登记的测试（先红）",
          "run": {
            "id": "C-01",
            "cmd": "{python} -m unittest tests.test_ledger_recover",
            "expect_exit": 1
          },
          "intent": "red",
          "expect": "失败且原因匹配：recover 尚未实现，不是测试自身写错"
        },
        {
          "n": 2,
          "action": "实现 recover；能力表与 verify 的行为归 T01，这一步只验证它们已被消费",
          "run": {
            "id": "C-02",
            "cmd": "{python} -m codist.ledger recover --root tests/fixtures/replay",
            "expect_exit": 0
          }
        },
        {
          "n": 3,
          "action": "复跑第 1 步那份测试，必须转绿",
          "run": {
            "id": "C-03",
            "cmd": "{python} -m unittest tests.test_ledger_recover",
            "expect_exit": 0
          }
        },
        {
          "n": 4,
          "action": "全量回归",
          "run": {
            "id": "C-04",
            "cmd": "{python} -m unittest discover -s tests -t .",
            "expect_exit": 0
          }
        }
      ],
      "done_when": {
        "evidence": [
          "C-01",
          "C-02",
          "C-03",
          "C-04"
        ],
        "fail": [
          "C-01 退出 1 但原因是测试本身写错",
          "C-02 在健康账本上追加了事件",
          "同一不一致状态被 recover 两次写成两条 system.recovered"
        ]
      },
      "traces": {
        "prd": {
          "id": "PRD-0001",
          "rev": 11,
          "hash": "975fdf07cbfeca0b659423aa93924c091e7f84458cb0db569a8cb8bdf3a8776e"
        },
        "req_refs": [
          "REQ-01",
          "REQ-04",
          "REQ-48"
        ],
        "ac_refs": [
          "AC-06",
          "AC-07",
          "AC-64"
        ]
      },
      "touches": [
        "persistence",
        "recovery",
        "errors"
      ],
      "declarations": {
        "authority_of": [
          "ledger_recover#_recover"
        ],
        "idempotency": {
          "key": [
            "type",
            "last_hash"
          ],
          "unique": [
            "type",
            "last_hash"
          ],
          "transaction": "同一不一致状态只写一条 system.recovered；重建只读不写"
        },
        "error_taxonomy": [
          "input",
          "conflict",
          "not_found",
          "system"
        ]
      }
    },
    {
      "task_id": "T04",
      "title": "派生视图迁移到跨段读取面",
      "kind": "build",
      "depends_on": [
        "T01"
      ],
      "prerequisite": [
        "task_accepted(T01)"
      ],
      "deliverables": [
        {
          "id": "D-01",
          "kind": "artifact",
          "name": "src/codist/plan_model.py",
          "shape": "load_events 从 ledger_store 的跨段读取面取事件，不再自己打开 current.jsonl，也不 import codist.ledger；切段前与切段后派生结果逐字相同"
        },
        {
          "id": "D-02",
          "kind": "artifact",
          "name": "tests/fixtures/stale-plan/",
          "shape": "一个可解析的最小仓库根：prd/PRD-9999.md 带合法机器块、docs/plan.milestones.json、drawings/（.gitkeep）、ledger/current.jsonl（一条合法 prd.registered 事件，保证不撞缺输入），外加一份故意过期的 docs/PROGRESS.md"
        },
        {
          "id": "D-03",
          "kind": "artifact",
          "name": "tests/test_plan_segments.py 里的全仓断言",
          "shape": "除 ledger_store 外不得出现直读 current.jsonl 的代码（夹具与测试名录白名单）；切段前后派生结果逐字相同"
        },
        {
          "id": "D-04",
          "kind": "artifact",
          "name": "plan 的结构损坏出口",
          "shape": "plan main 补一条 except：把带码的账本拒绝转成退出 2 与首行 {code}: {detail}；plan_model 不再自己打开 current.jsonl 之后，结构损坏必须从这里出来，不许留 traceback"
        },
        {
          "id": "D-05",
          "kind": "artifact",
          "name": "plan 的 busy 出口与白名单接收",
          "shape": "两件事都属于 T04 的符号：①plan#main 现在把 LedgerBusy 落进通用 LedgerError（退 2、首行 E_SEGMENT_TAMPERED），改成为它退 4 且首行 E_LEDGER_BUSY；②tests/test_plan_segments.py 的直读白名单归 T04，rev21 的 T03 越权加进tests/test_ledger_e2e.py，rev22 由 T04 正式裁定保留（e2e 的 seed、HEAD 与字节断言确实要直读段文件），并在表旁注释写明理由与属主"
        }
      ],
      "expected": [
        {
          "id": "X-01",
          "kind": "machine",
          "run": "C-03",
          "assert": "同一份账本切段前后，派生结果逐字相同"
        },
        {
          "id": "X-02",
          "kind": "machine",
          "run": "C-05",
          "assert": "过期派生被拒，退出 2"
        },
        {
          "id": "X-03",
          "kind": "machine",
          "run": "C-06",
          "assert": "全量测试 0 失败"
        },
        {
          "id": "X-04",
          "kind": "machine",
          "run": "C-03",
          "assert": "test_plan_segments 里的子进程用例：半账本上 -m codist.plan --check 退出 2 且首行带 E_SEGMENT_TAMPERED、stderr 无 Traceback；干净根上仍退出 0"
        },
        {
          "id": "X-05",
          "kind": "machine",
          "run": "C-07",
          "assert": "真实持锁下 plan --check 退 4 且首行 E_LEDGER_BUSY；不持锁时照常；test_plan_segments 全绿（C-07 同时跑 tests.test_plan_segments 与 tests.test_ledger_busy_real）"
        }
      ],
      "must_not": [
        "不得为了兼容保留第二条读取路径",
        "不得在 plan_model 里自己解析段文件或归档目录",
        "不得改动进度表的派生口径",
        "不得改 plan.py 的命令表面（旗标与子命令）；只许补拒绝出口，不许在读取路径重建"
      ],
      "steps": [
        {
          "n": 1,
          "action": "写切段前后派生一致的回归测试（先红）",
          "run": {
            "id": "C-01",
            "cmd": "{python} -m unittest tests.test_plan_segments",
            "expect_exit": 1
          },
          "intent": "red",
          "expect": "失败且原因匹配：切段后进度模型读不到归档里的事件"
        },
        {
          "n": 2,
          "action": "把读取面切到 ledger_store，按新口径重新生成进度表",
          "run": {
            "id": "C-02",
            "cmd": "{python} -m codist.plan --write",
            "expect_exit": 0
          }
        },
        {
          "n": 3,
          "action": "复跑第 1 步那份测试，必须转绿",
          "run": {
            "id": "C-03",
            "cmd": "{python} -m unittest tests.test_plan_segments",
            "expect_exit": 0
          }
        },
        {
          "n": 4,
          "action": "确认生成物与派生结果一致",
          "run": {
            "id": "C-04",
            "cmd": "{python} -m codist.plan --check",
            "expect_exit": 0
          }
        },
        {
          "n": 5,
          "action": "拿过期夹具验拒绝路径",
          "run": {
            "id": "C-05",
            "cmd": "{python} -m codist.plan --check --root tests/fixtures/stale-plan",
            "expect_exit": 2
          }
        },
        {
          "n": 6,
          "action": "全量回归",
          "run": {
            "id": "C-06",
            "cmd": "{python} -m unittest discover -s tests -t .",
            "expect_exit": 0
          }
        },
        {
          "n": 7,
          "action": "验 plan 加锁：持锁下 plan --check 退 4 首行 E_LEDGER_BUSY；不持锁时照常",
          "run": {
            "id": "C-07",
            "cmd": "{python} -m unittest tests.test_plan_segments tests.test_ledger_busy_real",
            "expect_exit": 0
          }
        }
      ],
      "done_when": {
        "evidence": [
          "C-01",
          "C-02",
          "C-03",
          "C-04",
          "C-05",
          "C-06",
          "C-07"
        ],
        "fail": [
          "C-03 通过但 plan_model 仍然直接打开 current.jsonl",
          "C-04 退出 2（说明生成物没跟上派生结果）",
          "C-05 退出 3（夹具缺输入，不是真的被拒）"
        ]
      },
      "traces": {
        "prd": {
          "id": "PRD-0001",
          "rev": 11,
          "hash": "975fdf07cbfeca0b659423aa93924c091e7f84458cb0db569a8cb8bdf3a8776e"
        },
        "req_refs": [
          "REQ-04",
          "REQ-47",
          "REQ-54"
        ],
        "ac_refs": [
          "AC-06",
          "AC-63",
          "AC-70"
        ]
      },
      "touches": [
        "persistence",
        "errors"
      ],
      "declarations": {
        "authority_of": [
          "plan_model#load_events",
          "plan#main"
        ],
        "idempotency": {
          "key": [
            "seq"
          ],
          "unique": [
            "seq"
          ],
          "transaction": "只读派生，不写账本"
        },
        "error_taxonomy": [
          "input",
          "conflict"
        ]
      }
    },
    {
      "task_id": "T05",
      "title": "越界判定与 import_only",
      "kind": "build",
      "depends_on": [
        "T01"
      ],
      "prerequisite": [
        "prd_registered(PRD-0001,11)",
        "task_accepted(T01)"
      ],
      "deliverables": [
        {
          "id": "D-01",
          "kind": "command",
          "name": "codist.scope_drift check",
          "shape": "参数 --diff PATH --drawing PATH --task TASK_ID [--root PATH]。判定顺序与细节以 DRW-0002 的 scope_drift/ownership 为唯一权威：forbidden → 删除 → writes → 新增/created → import_only → 模块与模块测试 → generated → OWNERS/modified；import_only 先于模块放行。本任务只做 CLI 与既有正反例。退出码 0/2/3；按 (path,行号,code) 排序，不读 git"
        },
        {
          "id": "D-02",
          "kind": "artifact",
          "name": "src/codist/scope_drift.py",
          "shape": "parse_diff(text) → 被改文件与变更行（支持多个 diff --git 段），judge(...) → findings，纯函数；CLI 只做 argv 与退出码。两个拒绝码在模块内 SCOPE_CODES 闭集（E_SCOPE_DRIFT / E_SCOPE_DECL_INVALID），每个带 fix；import_only 形状非法（非数组/非字符串/空串/绝对路径/含 ..）报 E_SCOPE_DECL_INVALID。图纸机器块用 codist.drawing_parse 解析；不 import codist.ledger，不写文件"
        },
        {
          "id": "D-03",
          "kind": "artifact",
          "name": "tests/fixtures/scope-drift/",
          "shape": "三个 unified diff：import-only.diff 是 T01 那次迁移的脱敏片段（只改 src/codist/drawing.py 的一行 import）；impl-line.diff 改同一文件的一行实现；undeclared.diff 改 src/codist/prd_checks.py 一行（该文件不属于任何模块，也不在 import_only 里）"
        },
        {
          "id": "D-04",
          "kind": "artifact",
          "name": "tests/test_scope_drift.py",
          "shape": "AC-67 的收据，十条：①只改 import 行放行 ②import_only 文件出现实现行 → 报并点名行号 ③未声明文件（prd_checks.py）→ 报 ④tests/test_ledger.py（ledger 属 T01）放行 ⑤新增文件放行，但 prd/** 下的不放行 ⑥跨行 import 判不可证明 → 报 ⑦import_only 里出现 forbidden 路径 → 报 ⑧删除文件 → 报 ⑨拿 T02 的声明判 tests/test_ledger.py → 报（它归 ledger，不归 ledger_store）⑩SCOPE_CODES 恰好 2 个且都有 fix"
        },
        {
          "id": "D-05",
          "kind": "artifact",
          "name": "新文件判定认 new file mode",
          "shape": "FileDiff.is_new 改为 (diff 头有 new file mode) or (old is None)。git 对空文件只发 new file mode（没有 ---/+++），现值只看 old is None，于是空的 .gitkeep 被判成修改而越界。保留 old is None 是为了不动手写夹具（test_scope_drift 的 diff(new=True) 只发 --- /dev/null）"
        },
        {
          "id": "D-06",
          "kind": "artifact",
          "name": "finding 的行内容摘要",
          "shape": "finding 的 detail 在有变更行时追加首个变更行的内容摘要（去掉 + / - 前缀，换行制表换空格，按字符截到 ≤60）；没有变更行（空新文件、纯 mode、纯删除）用固定文案不要摘要。字段名是 detail 不是 message"
        },
        {
          "id": "D-07",
          "kind": "artifact",
          "name": "规则⑤收紧：writes 不认领模块路径；forced 废止；created/modified 移交 0002",
          "shape": "writes 不许认领 src/**、tests/test_<模块>.py 或模块的 path_prefix；违反报 E_SCOPE_DECL_INVALID。created/modified/head_paths 的判定已移交 DRW-0002（ownership+scope_drift，T02/T05 收据），本图 T05 不实现、不断言。forced 已从 @2 闭集删除；入口级测试与文档一律由仓库级 OWNERS.json 派生。C-08 只跑跨图回归。"
        }
      ],
      "expected": [
        {
          "id": "X-01",
          "kind": "machine",
          "run": "C-03",
          "assert": "D-04 列出的断言全绿；同一份 diff 跑两次输出逐字相同（排序确定，不掺时间和路径）"
        },
        {
          "id": "X-02",
          "kind": "machine",
          "run": "C-02",
          "assert": "同一入口上 import-only.diff 退出 0，impl-line.diff 退出 2 且首行含 E_SCOPE_DRIFT：放行与拒绝必须成对出现"
        },
        {
          "id": "X-03",
          "kind": "machine",
          "run": "C-05",
          "assert": "全量测试 0 失败：改动前通过的用例一条不少"
        },
        {
          "id": "X-04",
          "kind": "machine",
          "run": "C-07",
          "assert": "只有 new file mode 的空新文件被判新增并放行；prd/** 下同形状仍被 forbidden 拦；有变更行的 detail 含 ≤60 字符摘要；无变更行用固定文案（C-07 同时跑 tests.test_scope_drift_rev22）"
        },
        {
          "id": "X-05",
          "kind": "machine",
          "run": "C-08",
          "assert": "writes 认领 src/ 或 tests/test_<模块>.py 报 E_SCOPE_DECL_INVALID（C-08 三条精确用例）；`forced` 在 @2 上出现即 E_DECL_UNKNOWN（tests.test_declaration_at2 的 forced 用例）；created/modified 的实现与权威归 DRW-0002，本图不作验收要求"
        }
      ],
      "must_not": [
        "不得读工作区的真实 git 状态：只吃传入的 diff 文本，测试与 e2e 都能离线重跑",
        "不得把 import_only 当成整文件通行证：同一文件出现非 import 变更行必须报",
        "不得写账本、图纸或任何派生文件",
        "不得用路径前缀或 glob 近似代替 import 行判定",
        "不得 import codist.ledger：本任务不碰账本"
      ],
      "steps": [
        {
          "n": 1,
          "action": "写 D-04 所列断言的测试与三个夹具 diff（先红）",
          "run": {
            "id": "C-01",
            "cmd": "{python} -m unittest tests.test_scope_drift",
            "expect_exit": 1
          },
          "intent": "red",
          "expect": "失败且原因匹配：codist.scope_drift 还不存在，不是测试自身写错"
        },
        {
          "n": 2,
          "action": "实现判定与 CLI，先拿只改 import 行的夹具验放行路径",
          "run": {
            "id": "C-02",
            "cmd": "{python} -m codist.scope_drift check --diff tests/fixtures/scope-drift/import-only.diff --drawing drawings/DRW-0001.md --task T01",
            "expect_exit": 0
          }
        },
        {
          "n": 3,
          "action": "复跑第 1 步那份测试（含改到实现行必须被拒），必须转绿",
          "run": {
            "id": "C-03",
            "cmd": "{python} -m unittest tests.test_scope_drift",
            "expect_exit": 0
          }
        },
        {
          "n": 4,
          "action": "拿未声明文件的 diff 再验一次拒绝路径（CLI 上第二组成对证据）",
          "run": {
            "id": "C-04",
            "cmd": "{python} -m codist.scope_drift check --diff tests/fixtures/scope-drift/undeclared.diff --drawing drawings/DRW-0001.md --task T01",
            "expect_exit": 2
          }
        },
        {
          "n": 5,
          "action": "全量回归",
          "run": {
            "id": "C-05",
            "cmd": "{python} -m unittest discover -s tests -t .",
            "expect_exit": 0
          }
        },
        {
          "n": 6,
          "action": "验空新文件、prd 空文件与行摘要",
          "run": {
            "id": "C-07",
            "cmd": "{python} -m unittest tests.test_scope_drift tests.test_scope_drift_rev22",
            "expect_exit": 0
          }
        },
        {
          "n": 7,
          "action": "跑声明收紧的跨图回归（created/modified 的判据归 DRW-0002）",
          "run": {
            "id": "C-08",
            "cmd": "{python} -m unittest tests.test_declaration_tightening.DeclarationTighteningTest.test_writes_cannot_claim_src tests.test_declaration_tightening.DeclarationTighteningTest.test_writes_cannot_claim_module_test_file tests.test_declaration_tightening.DeclarationTighteningTest.test_writes_cannot_claim_module_path_prefix tests.test_declaration_at2.DeclarationAt2Test.test_at2_copy_still_judges_forced",
            "expect_exit": 0
          }
        }
      ],
      "done_when": {
        "evidence": [
          "C-01",
          "C-02",
          "C-03",
          "C-04",
          "C-05",
          "C-07",
          "C-08"
        ],
        "fail": [
          "C-01 退出 1 但原因是测试本身写错或导入失败",
          "C-02 退出 0 但根本没判 drift（空实现的假绿）：放行必须与 impl-line 的拒绝成对出现",
          "C-03 通过但 import_only 只按文件名放行、不看变更行",
          "C-05 出现改动前就通过、改动后失败的用例"
        ]
      },
      "traces": {
        "prd": {
          "id": "PRD-0001",
          "rev": 11,
          "hash": "975fdf07cbfeca0b659423aa93924c091e7f84458cb0db569a8cb8bdf3a8776e"
        },
        "req_refs": [
          "REQ-51"
        ],
        "ac_refs": [
          "AC-67"
        ]
      },
      "touches": [
        "errors",
        "output"
      ],
      "declarations": {
        "authority_of": [
          "scope_drift#check"
        ],
        "idempotency": {
          "key": [
            "diff_sha256",
            "task_id"
          ],
          "unique": [
            "diff_sha256",
            "task_id"
          ],
          "transaction": "只读判定：不写账本、不写图纸、不落盘；同一 diff 与任务重复执行结果逐字相同"
        },
        "determinism": {
          "sort_keys": true,
          "clock": "none",
          "input_hash": "diff 文本与图纸机器块的 sha256"
        },
        "error_taxonomy": [
          "input",
          "conflict"
        ]
      },
      "order_reason": "正例就是 T01 那次 import 迁移，夹具要等 T01 的真实 diff 落地才定稿；但判定器本身不依赖 T01 的代码"
    },
    {
      "task_id": "T06",
      "title": "drawing 与 milestones 的结构损坏出口",
      "kind": "build",
      "depends_on": [
        "T01",
        "T04"
      ],
      "prerequisite": [
        "prd_registered(PRD-0001,11)",
        "task_accepted(T01)",
        "task_accepted(T04)"
      ],
      "deliverables": [
        {
          "id": "D-01",
          "kind": "artifact",
          "name": "drawing#main 与 milestones#main 的拒绝出口",
          "shape": "milestones 只有 confirm 会 append，check 全程不读账本，所以出口在 confirm 路径；两条命令的 main 各包一层，把带码的账本拒绝转成退出 2 与首行 {code}: {detail}；confirm 必须先过读取面再落盘，拒绝时不许留下新的 plan.milestones.json"
        },
        {
          "id": "D-02",
          "kind": "artifact",
          "name": "tests/test_cli_exit.py",
          "shape": "四条命令（prd、drawing、milestones confirm、plan）在临时副本的半账本上各跑一次子进程：退出 2、首行含自己的码、stderr 无 Traceback；干净副本上四条仍退出 0；不碰仓库里的账本"
        },
        {
          "id": "D-03",
          "kind": "artifact",
          "name": "半账本夹具与 drawing/milestones 的 busy 出口",
          "shape": "夹具已自己造 HEAD（half_ledger 在 HEAD 缺失时调 Ledger(root).last()），本条不改它造 HEAD 的方式，只把那行显式删 HEAD 改成先判存在再删（干净克隆里 HEAD 本来就没有）。另补 drawing 与 milestones 的 busy 出口：把 LedgerBusy 转成退 4 与首行 E_LEDGER_BUSY: {detail}（现在退 4 但文案没有码）"
        }
      ],
      "expected": [
        {
          "id": "X-01",
          "kind": "machine",
          "run": "C-03",
          "assert": "半账本副本上 drawing check 与 milestones confirm 都退出 2 且首行带 E_SEGMENT_TAMPERED；confirm 被拒后 plan.milestones.json 没被改写；stderr 不含 Traceback；干净副本上四条都退出 0"
        },
        {
          "id": "X-02",
          "kind": "machine",
          "run": "C-13",
          "assert": "没有 ledger/HEAD.json 的干净副本里 tests.test_cli_exit 退出 0；drawing 与 milestones 持锁下退 4 且首行 E_LEDGER_BUSY（C-13 同时跑 tests.test_ledger_busy_real）"
        }
      ],
      "must_not": [
        "不得在 except 里重建或修复账本：结构损坏是拒绝，不是恢复",
        "不得改 plan.py 与 prd.py 的出口（它们归 T04 与 T01），也不得为了让测试变绿去动它们",
        "不得只改文案不改退出码：断言落在退出码与首行码上",
        "不得在拒绝路径上先写文件再读账本：confirm 先过读取面，拒绝时不许留下半个产物"
      ],
      "steps": [
        {
          "n": 1,
          "action": "先写四条命令的出口测试（先红）",
          "run": {
            "id": "C-01",
            "cmd": "{python} -m unittest tests.test_cli_exit",
            "expect_exit": 1
          },
          "intent": "red",
          "expect": "失败且原因匹配：两条命令还在把结构损坏打成 3 或 traceback，不是测试自身写错"
        },
        {
          "n": 2,
          "action": "给两个 CLI 补拒绝出口",
          "run": {
            "id": "C-02",
            "cmd": "{python} -m codist.drawing check drawings/DRW-0001.md",
            "expect_exit": 0
          }
        },
        {
          "n": 3,
          "action": "复跑第 1 步那份测试，必须转绿",
          "run": {
            "id": "C-03",
            "cmd": "{python} -m unittest tests.test_cli_exit",
            "expect_exit": 0
          }
        },
        {
          "n": 4,
          "action": "全量回归",
          "run": {
            "id": "C-04",
            "cmd": "{python} -m unittest discover -s tests -t .",
            "expect_exit": 0
          }
        },
        {
          "n": 5,
          "action": "验干净副本与 busy 首行",
          "run": {
            "id": "C-13",
            "cmd": "{python} -m unittest tests.test_cli_exit tests.test_ledger_busy_real",
            "expect_exit": 0
          }
        }
      ],
      "done_when": {
        "evidence": [
          "C-01",
          "C-02",
          "C-03",
          "C-04",
          "C-13"
        ],
        "fail": [
          "C-01 红的原因是导入失败或文件不存在",
          "C-03 通过但只断言了退出码，没断言首行码",
          "任何一条命令的 stderr 出现 Traceback"
        ]
      },
      "traces": {
        "prd": {
          "id": "PRD-0001",
          "rev": 11,
          "hash": "975fdf07cbfeca0b659423aa93924c091e7f84458cb0db569a8cb8bdf3a8776e"
        },
        "req_refs": [
          "REQ-54"
        ],
        "ac_refs": [
          "AC-70"
        ]
      },
      "touches": [
        "errors"
      ],
      "declarations": {
        "authority_of": [
          "drawing#main",
          "milestones#main"
        ],
        "error_taxonomy": [
          "input",
          "conflict",
          "system"
        ]
      }
    },
    {
      "task_id": "T07",
      "title": "DSH 会话通道：本地签 cookie 与建会话",
      "kind": "build",
      "depends_on": [
        "T01"
      ],
      "prerequisite": [
        "prd_registered(PRD-0001,11)",
        "task_accepted(T01)"
      ],
      "deliverables": [
        {
          "id": "D-01",
          "kind": "artifact",
          "name": "dsh_bridge#sign_cookie / create_session / send_prompt",
          "shape": "用 client-connection/browser-session 记录的 32 字节密钥签 dsh-auth-<b64url(sha256(authority))>=v1.<payload>.<hmac>；authority 由 base URL 推出；密钥只在内存，用完不落盘、不进日志"
        },
        {
          "id": "D-02",
          "kind": "artifact",
          "name": "src/codist/dsh_bridge.py 的命令表面",
          "shape": "-m codist.dsh_bridge new --title T --prompt-file P --workspace W [--base host:port] [--credentials PATH]：成功时打印 {sessionId, workspaceId}，失败打印 {code}: {detail} 并退出 2；base 缺省取 DSH_WEB_URL，credentials 缺省取 DSH_HOME 下那份"
        },
        {
          "id": "D-03",
          "kind": "artifact",
          "name": "tests/test_dsh_bridge.py",
          "shape": "golden：固定密钥与固定 issuedAt 签出的 cookie 逐字节相等；四态假端点（401、连不上、建会话 ok:false、投递 4xx）各返回自己的码；成功路径断言两次 POST 的路径与方法，全程无真实网络"
        },
        {
          "id": "D-04",
          "kind": "artifact",
          "name": "tests/fixtures/dsh/",
          "shape": "prompt.txt 一行提示 + 一份固定密钥的 credentials.yaml + 四份假响应（建会话成功、ok:false、401、投递 4xx）；127.0.0.1:9 当连不上的默认目标，测试与 e2e 都不碰真实 DSH"
        },
        {
          "id": "D-05",
          "kind": "artifact",
          "name": "_read_secret 按记录键认凭据",
          "shape": "_read_secret 按记录键定位：先找 records/client-connection/browser-session，找不到再接受该记录的 @ 下标形式；定位后再校验 kind 在 grant / client-connection 闭集内（未知 kind 仍拒）。两种形状都必须解出同一个 32 字节密钥；键名或形状不对报 E_DSH_AUTH。单测保留旧形状并新增 grant 形状"
        },
        {
          "id": "D-06",
          "kind": "artifact",
          "name": "拒绝时按 message 报",
          "shape": "docs/DSH-BRIDGE.md §5（文档归 DRW-0002/T06）要求按服务端 message 报；本任务选①：把 message 截断到 ≤200 字符、控制字符换空格后拼进 detail，绝不回显 cookie 或密钥；不改 docs。"
        }
      ],
      "expected": [
        {
          "id": "X-01",
          "kind": "machine",
          "run": "C-03",
          "assert": "golden cookie 逐字节相等；四态分别返回 E_DSH_AUTH / E_DSH_UNREACHABLE / E_DSH_CREATE_REJECTED / E_DSH_PROMPT_REJECTED；成功路径两次 POST 的路径与 payload 都被断言；密钥没出现在日志里"
        },
        {
          "id": "X-02",
          "kind": "machine",
          "run": "C-05",
          "assert": "kind: grant 与 kind: client-connection 两种形状解出同一个 32 字节密钥；@ 下标形式（legacy）同样可读；未知 kind 被拒（C-05 同时跑 tests.test_dsh_bridge_rev22 的 RecordKeyTest）"
        },
        {
          "id": "X-03",
          "kind": "machine",
          "run": "C-05",
          "assert": "记录键名不对时报 E_DSH_AUTH，不是 E_DSH_UNREACHABLE"
        },
        {
          "id": "X-04",
          "kind": "machine",
          "run": "C-05",
          "assert": "服务端拒绝时 detail 含截断后的 message（或文档已改成固定文案），且不含 cookie 与密钥"
        }
      ],
      "must_not": [
        "不得把密钥写进日志、prompt、账本或仓库文件：它只在内存里活一次",
        "不得重启、停止或另起 DSH 服务，也不许走 ?token= 那条路",
        "不得只交一次性探针：实现必须在 src/codist/dsh_bridge.py，tests/ 只是证据"
      ],
      "steps": [
        {
          "n": 1,
          "action": "先写 golden cookie 与三态假端点的测试（先红）",
          "run": {
            "id": "C-01",
            "cmd": "{python} -m unittest tests.test_dsh_bridge",
            "expect_exit": 1
          },
          "intent": "red",
          "expect": "失败且原因匹配：模块还不存在或还没有签名实现，不是测试自身写错"
        },
        {
          "n": 2,
          "action": "实现签名与两次 POST，再拿不可达端口验失败码",
          "run": {
            "id": "C-02",
            "cmd": "{python} -m codist.dsh_bridge new --title t --prompt-file tests/fixtures/dsh/prompt.txt --workspace W --credentials tests/fixtures/dsh/credentials.yaml --base 127.0.0.1:9",
            "expect_exit": 2
          }
        },
        {
          "n": 3,
          "action": "复跑第 1 步那份测试，必须转绿",
          "run": {
            "id": "C-03",
            "cmd": "{python} -m unittest tests.test_dsh_bridge",
            "expect_exit": 0
          }
        },
        {
          "n": 4,
          "action": "全量回归",
          "run": {
            "id": "C-04",
            "cmd": "{python} -m unittest discover -s tests -t .",
            "expect_exit": 0
          }
        },
        {
          "n": 5,
          "action": "验两种凭据形状、键名错误与拒绝文案",
          "run": {
            "id": "C-05",
            "cmd": "{python} -m unittest tests.test_dsh_bridge tests.test_dsh_bridge_rev22",
            "expect_exit": 0
          }
        }
      ],
      "done_when": {
        "evidence": [
          "C-01",
          "C-02",
          "C-03",
          "C-04",
          "C-05"
        ],
        "fail": [
          "C-01 红的原因是导入失败，而不是还没实现",
          "C-02 退出 2 但 stderr 没有 E_DSH_UNREACHABLE",
          "测试里出现了真实网络请求，或密钥被写进了任何文件"
        ]
      },
      "traces": {
        "prd": {
          "id": "PRD-0001",
          "rev": 11,
          "hash": "975fdf07cbfeca0b659423aa93924c091e7f84458cb0db569a8cb8bdf3a8776e"
        },
        "req_refs": [
          "REQ-55"
        ],
        "ac_refs": [
          "AC-71"
        ]
      },
      "touches": [
        "errors",
        "config"
      ],
      "declarations": {
        "authority_of": [
          "dsh_bridge#main",
          "dsh_bridge#sign_cookie",
          "dsh_bridge#create_session",
          "dsh_bridge#send_prompt"
        ],
        "error_taxonomy": [
          "input",
          "business_reject",
          "system",
          "retryable"
        ],
        "config": [
          {
            "name": "DSH_HOME",
            "source": "环境变量",
            "default": "无：缺失即拒，不猜凭据位置",
            "runtime": "-m 启动时解析，失败退出 2 并打印码"
          },
          {
            "name": "DSH_WEB_URL",
            "source": "环境变量或 --base",
            "default": "无：两者都缺即拒",
            "runtime": "-m 启动时解析；--base 优先，host:port 形式"
          }
        ]
      }
    },
    {
      "task_id": "T03",
      "title": "端到端自检：切段、校验、恢复、派生与三条命令的出口",
      "kind": "integration",
      "depends_on": [
        "T01",
        "T02",
        "T04",
        "T05",
        "T06",
        "T07"
      ],
      "prerequisite": [
        "task_accepted(T01)",
        "task_accepted(T02)",
        "task_accepted(T04)",
        "task_accepted(T05)",
        "task_accepted(T06)",
        "task_accepted(T07)"
      ],
      "deliverables": [
        {
          "id": "D-01",
          "kind": "artifact",
          "name": "tests/test_ledger_e2e.py",
          "shape": "在临时副本里按序跑四条命令：rotate --force、verify --full、recover、plan --check，并断言每次的退出码与拒绝码"
        },
        {
          "id": "D-02",
          "kind": "artifact",
          "name": "T03 不碰别人的文件",
          "shape": "rev21 的 T03 改了两个不属于自己的文件（test_cli_exit 的 missing_ok、test_plan_segments 的白名单）。rev22 的处置是声明加自证不碰，不是替属主撤销：T06 重做夹具、T04 裁定白名单。T03 只把 e2e 的事件数断言改走 Ledger.events()，seed 与字节断言保留直读"
        },
        {
          "id": "D-03",
          "kind": "command",
          "name": "scope_drift 反向判第一批的提交（C-17）",
          "shape": "收口按 dispatch/DRW-0001/T03/rev22-commits.txt 登记的 (sha, task) 做**冻结口径回放**：从 git 的注册提交 e7c3fc4 读 rev23 注册态（drawing_hash 78e5f8fe…），不读当前 drawings/DRW-0001.md；C-17 用 tests.test_scope_reverse 的 unit-level judge，逐条退出 0。现行属主规则由 DRW-0002 另测，两者不共用结论。"
        },
        {
          "id": "D-04",
          "kind": "artifact",
          "name": "dry-run 记录（REQ-44 的存量）",
          "shape": "dispatch/DRW-0001/dry-run.md 记录 rev24 的独立只读干跑：干跑对象与 revision、评审原文、缺口清单与逐条处置；confirmation.at 必须晚于该文件 mtime（机器门禁不比较时间，由督导在记录里人工核验）。REQ-44 的机器门禁已由 DRW-0002 的 T07 交付（E_DRY_RUN_*），本条只交付记录本身"
        }
      ],
      "expected": [
        {
          "id": "X-01",
          "kind": "machine",
          "run": "C-07",
          "assert": "e2e 测试内部断言四条命令退出码依次为 0/0/0/0，篡改副本上为 2 且带 E_SEGMENT_TAMPERED"
        },
        {
          "id": "X-02",
          "kind": "machine",
          "run": "C-07",
          "assert": "全程账本只追加，system.recovered 一条都不多"
        },
        {
          "id": "X-03",
          "kind": "machine",
          "run": "C-09",
          "assert": "C-09 退出 0：两次 POST 与 golden cookie 在假端点上成立，全程没有真实 DSH"
        },
        {
          "id": "X-04",
          "kind": "machine",
          "run": "C-10",
          "assert": "C-10 退出 0：四条命令在半账本上都退出 2 且首行带码，没有一条漏成 traceback"
        },
        {
          "id": "X-05",
          "kind": "machine",
          "run": "C-11",
          "assert": "C-11 退出 0：干净账本上 prd check 通过；半账本上的拒绝由 tests.test_cli_exit 断言"
        },
        {
          "id": "X-06",
          "kind": "machine",
          "run": "C-23",
          "assert": "C-23 退出 0：首次注册 +1 条事件、同哈希重复校验 +0 条（tests.test_registration_idempotent）；C-12 只证明正式校验通过"
        },
        {
          "id": "X-07",
          "kind": "machine",
          "run": "C-13",
          "assert": "C-13 退出 0：里程碑提案与当前 PRD rev11 一致，6 个里程碑覆盖 61 条需求；C-20（AC-29）另证 propose 只打印不写盘"
        },
        {
          "id": "X-08",
          "kind": "machine",
          "run": "C-16",
          "assert": "tests.test_ledger_e2e / test_plan_segments / test_cli_exit 一起退出 0"
        },
        {
          "id": "X-09",
          "kind": "machine",
          "run": "C-21",
          "assert": "真实持锁下写入口退 4（drawing check / plan --check / plan --write / milestones confirm），`ledger rotate` 退 2 且点名 E_LEDGER_BUSY；只读面（已注册版 prd check、ledger verify）不吃锁、退 0——收据 `tests.test_ledger_busy_real`（C-21）"
        },
        {
          "id": "X-10",
          "kind": "machine",
          "run": "C-17",
          "assert": "rev22-commits.txt 里每个 (sha, task) 在**冻结的 rev23 注册态**下判 0（快照提交 e7c3fc4、hash 固定 78e5f8fe…；C-17）；其中 task=T03 的提交 diff 不含 tests/test_cli_exit.py 与 tests/test_plan_segments.py。现行 OWNERS 判定下的移交漂移另见 DRW-0002，不在本条"
        },
        {
          "id": "X-11",
          "kind": "machine",
          "run": "C-19",
          "assert": "C-19 退出 0：worker 追加 prd.registered 被拒（E_CAPABILITY）且账本恰多一条 capability.denied；未登记事件类型同样留痕；合法写不产生该事件；留痕 payload 不含被拒内容"
        },
        {
          "id": "X-12",
          "kind": "machine",
          "run": "C-20",
          "assert": "C-20 退出 0：输出同时含 `rev11` 与 `61 条需求`（两次包含断言）；跑前跑后 docs/plan.milestones.json 与 docs/MILESTONES.draft.md 的 sha256 不变；显式给不存在的 --prd 退 3 且带 E_MS_PRD_MISMATCH（四项都在 tests.test_milestones_propose_prd 里断言）"
        },
        {
          "id": "X-13",
          "kind": "machine",
          "run": "C-22",
          "assert": "C-22 退出 0：两条 E_REVISION_REWRITTEN 路径各自独立可观察（只坏账本 / 只坏 registry 各一条；在 stage=list 下隔离，该阶段不判 confirmation），另有一条两侧同哈希不报的对照"
        }
      ],
      "must_not": [
        "不得为了通过自检放宽校验",
        "不得在自检里跳过归档段",
        "不得把退出码当唯一证据：断言要落在事件数与拒绝码上"
      ],
      "steps": [
        {
          "n": 1,
          "action": "切段；账本为空时这一步是幂等空操作，不要求 archive 新增段",
          "run": {
            "id": "C-01",
            "cmd": "{python} -m codist.ledger rotate --force --root tests/fixtures/replay",
            "expect_exit": 0
          }
        },
        {
          "n": 2,
          "action": "跨段校验",
          "run": {
            "id": "C-02",
            "cmd": "{python} -m codist.ledger verify --full --root tests/fixtures/replay",
            "expect_exit": 0
          }
        },
        {
          "n": 3,
          "action": "冷启动恢复",
          "run": {
            "id": "C-03",
            "cmd": "{python} -m codist.ledger recover --root tests/fixtures/replay",
            "expect_exit": 0
          }
        },
        {
          "n": 4,
          "action": "按当前账本重新生成进度表",
          "run": {
            "id": "C-04",
            "cmd": "{python} -m codist.plan --write",
            "expect_exit": 0
          }
        },
        {
          "n": 5,
          "action": "切段之后派生视图仍然一致",
          "run": {
            "id": "C-05",
            "cmd": "{python} -m codist.plan --check",
            "expect_exit": 0
          }
        },
        {
          "n": 6,
          "action": "拿篡改夹具验拒绝路径",
          "run": {
            "id": "C-06",
            "cmd": "{python} -m codist.ledger verify --full --root tests/fixtures/tampered",
            "expect_exit": 2
          }
        },
        {
          "n": 7,
          "action": "跑自检脚本，逐条断言退出码与事件数",
          "run": {
            "id": "C-07",
            "cmd": "{python} -m unittest tests.test_ledger_e2e",
            "expect_exit": 0
          }
        },
        {
          "n": 8,
          "action": "越界判定跑一次：只改 import 行的 diff 必须放行",
          "run": {
            "id": "C-08",
            "cmd": "{python} -m codist.scope_drift check --diff tests/fixtures/scope-drift/import-only.diff --drawing drawings/DRW-0001.md --task T01",
            "expect_exit": 0
          }
        },
        {
          "n": 9,
          "action": "跑 DSH 通道的离线 e2e（EP-06）",
          "run": {
            "id": "C-09",
            "cmd": "{python} -m unittest tests.test_dsh_bridge",
            "expect_exit": 0
          }
        },
        {
          "n": 10,
          "action": "四条命令的结构损坏出口各自成立",
          "run": {
            "id": "C-10",
            "cmd": "{python} -m unittest tests.test_cli_exit",
            "expect_exit": 0
          }
        },
        {
          "n": 11,
          "action": "PRD 校验跑一次（EP-07），账本干净时应通过",
          "run": {
            "id": "C-11",
            "cmd": "{python} -m codist.prd check prd/PRD-0001.md",
            "expect_exit": 0
          }
        },
        {
          "n": 12,
          "action": "图纸正式校验跑一次（EP-08），应当 already 而不是新记一条事件",
          "run": {
            "id": "C-12",
            "cmd": "{python} -m codist.drawing check drawings/DRW-0001.md",
            "expect_exit": 0
          }
        },
        {
          "n": 13,
          "action": "里程碑提案复核跑一次（EP-09）",
          "run": {
            "id": "C-13",
            "cmd": "{python} -m codist.milestones check docs/MILESTONES.draft.md",
            "expect_exit": 0
          }
        },
        {
          "n": 14,
          "action": "验三个测试模块一起绿",
          "run": {
            "id": "C-16",
            "cmd": "{python} -m unittest tests.test_ledger_e2e tests.test_plan_segments tests.test_cli_exit",
            "expect_exit": 0
          }
        },
        {
          "n": 15,
          "action": "对 rev22-commits.txt 逐条反向判越界",
          "run": {
            "id": "C-17",
            "cmd": "{python} -m unittest tests.test_scope_reverse",
            "expect_exit": 0
          }
        },
        {
          "n": 16,
          "action": "契约作者派生分类的规则面收据（只跑 SegmentRuleTest，不跑旧历史段）",
          "run": {
            "id": "C-18",
            "cmd": "{python} -m unittest tests.test_contract_author.SegmentRuleTest",
            "expect_exit": 0
          }
        },
        {
          "n": 17,
          "action": "AC-05：越权拒绝本身留痕（capability.denied）",
          "run": {
            "id": "C-19",
            "cmd": "{python} -m unittest tests.test_ledger_capability_denied",
            "expect_exit": 0
          }
        },
        {
          "n": 18,
          "action": "AC-29：打印、快照与错误路径的收据（不写 plan）",
          "run": {
            "id": "C-20",
            "cmd": "{python} -m unittest tests.test_milestones_propose_prd",
            "expect_exit": 0
          }
        },
        {
          "n": 19,
          "action": "真实持锁收据：写入口退 4、只读面退 0、rotate 退 2",
          "run": {
            "id": "C-21",
            "cmd": "{python} -m unittest tests.test_ledger_busy_real",
            "expect_exit": 0
          }
        },
        {
          "n": 20,
          "action": "两条 E_REVISION_REWRITTEN 路径的隔离收据",
          "run": {
            "id": "C-22",
            "cmd": "{python} -m unittest tests.test_revision_rewritten",
            "expect_exit": 0
          }
        },
        {
          "n": 21,
          "action": "注册幂等：首次 +1、同哈希重复 +0",
          "run": {
            "id": "C-23",
            "cmd": "{python} -m unittest tests.test_registration_idempotent",
            "expect_exit": 0
          }
        }
      ],
      "done_when": {
        "evidence": [
          "C-01",
          "C-02",
          "C-03",
          "C-04",
          "C-05",
          "C-06",
          "C-07",
          "C-08",
          "C-09",
          "C-10",
          "C-11",
          "C-12",
          "C-13",
          "C-16",
          "C-17",
          "C-18",
          "C-19",
          "C-20",
          "C-21",
          "C-22",
          "C-23"
        ],
        "fail": [
          "任一条命令的退出码与期望不符",
          "同一个 last_hash 上出现第二条 system.recovered",
          "C-07 通过但它没断言事件数，只断言了退出码",
          "C-08 退出 2：T01 的 import 迁移没有被 import_only 认下来，越界判定会挡住自己的任务",
          "C-10 通过但只覆盖四条命令里的三条：少一条就不算收口"
        ]
      },
      "traces": {
        "prd": {
          "id": "PRD-0001",
          "rev": 11,
          "hash": "975fdf07cbfeca0b659423aa93924c091e7f84458cb0db569a8cb8bdf3a8776e"
        },
        "req_refs": [
          "REQ-01",
          "REQ-03",
          "REQ-04",
          "REQ-20",
          "REQ-47",
          "REQ-54",
          "REQ-55"
        ],
        "ac_refs": [
          "AC-01",
          "AC-05",
          "AC-06",
          "AC-07",
          "AC-29",
          "AC-63",
          "AC-70",
          "AC-71"
        ]
      },
      "touches": [
        "persistence",
        "recovery",
        "errors"
      ],
      "declarations": {
        "decisions": [
          {
            "id": "DEC-23",
            "gap": "rev23 的 forced 后门：两个任务用 forced 认领入口级测试，等于绕过写权收紧（p1-1）",
            "options": "①删 forced 换成 OWNERS 表派生 ②把 forced 登记进 @2 闭集 ③保持现状",
            "decision": "①：forced 已从 @2 闭集与两处声明里删除；tests/test_cli_exit.py 与 tests/test_scope_reverse.py 的属主在仓库级 OWNERS.json 里（DRW-0001/T06、T03），不需要 per-task 例外",
            "owner": "supervisor",
            "revisit": "rev25（若 OWNERS 表删条目会立刻暴露）"
          },
          {
            "id": "DEC-24",
            "gap": "E_REVISION_REWRITTEN 有两条发出路径（registry 与账本），rev23 的测试无法区分是哪条在拒（p1-4）",
            "options": "①保留两条、分别加隔离测试 ②只留账本一条 ③交给评审",
            "decision": "①：两条路径都保留（registry 是索引、账本才是事实，见 DRW-0002 rev15 的 DEC-03）。隔离收据并入 `tests.test_revision_rewritten`（RevisionRewrittenPathTest：只坏 registry / 只坏账本各一条，另有一条两侧同哈希不报的对照；原 `_paths` 文件已合并删除），由 C-22 执行；该测试用 stage=list 隔离（不判 confirmation），所以只证明“两条路径各自可观察”，不声称 full 下无 stale 混报。同一模块另证“拒绝时不写事件、不改 registry”。",
            "owner": "supervisor",
            "revisit": "已由 C-22 关闭；M2 若合并两条路径需重看"
          },
          {
            "id": "DEC-25",
            "gap": "b786728（代码）晚于 rev23 的注册提交 e7c3fc4 71 秒落地，rev23 的收据与账本 seq 40 都早于它（p1-7）",
            "options": "①回滚重签 ②前滚并在 rev24 记录事实 ③忽略",
            "decision": "②：历史提交不回滚（rev1…rev23 不回滚）。事实固定为：`b786728` 是 rev23 注册后修改代码的提交；rev24 的收据以该提交的代码内容为基线，在提交 `009abd3`（同步后的可移植性修复）上复跑 C-07/C-16，结果写入 `dispatch/DRW-0001/T03/receipt.md`；本图不再用“当前 HEAD”这种会移动的说法",
            "owner": "supervisor",
            "revisit": "rev25 起在派工书里强制“先提交、后注册”"
          },
          {
            "id": "DEC-26",
            "gap": "rev23 的 created 是死类、modified 只判围栏、head_paths 读 git（p1-2/p1-3）",
            "options": "①在 rev24 重写这三条判定 ②交给 rev25 的实现轮 ③只改合同措辞",
            "decision": "②：`created` / `modified` / `head_paths` 三条判定的实现与权威归 DRW-0002（`ownership` + `scope_drift`，T02/T05 的收据）；本图 T05 的 D-07 只保留 `writes` 收紧与 `forced` 废止，X-05 不再断言 created/modified。承接收据：`dispatch/DRW-0002/T02/review.md`、`dispatch/DRW-0002/T05/review.md`；本图只保留 C-08 的四条精确用例（三条 writes + 一条 forced），created/modified 的回归不在本图",
            "owner": "supervisor",
            "revisit": "rev25 起 0001 不再新增 created/modified 要求；M2 合并判定器时重看"
          },
          {
            "id": "DEC-27",
            "gap": "契约作者派生分类的“段检测”在真实历史上不可用：revision_segment(23) 会把 151 条提交都算进 rev23，其中 12 条被判成契约作者提交（rev23 p1-1 的实质没修）",
            "options": "①在本轮重写段检测 ②只交规则函数并登记债务 ③删掉 C-18",
            "decision": "②：rev24 新增纯函数 segment_errors（恰好一条 + 必须在最前）与 5 条合成用例（1 正 4 反），C-18 只验规则面；真实历史的“段”如何切（按注册事件切还是按图纸 revision 字段切）需要重写 revision_segment，登记 G-43，owner=supervisor、到期 rev25",
            "owner": "supervisor",
            "revisit": "rev25（重写段检测并接回 C-18 的真实历史断言）"
          },
          {
            "id": "DEC-28",
            "gap": "rev24 作为历史合同与 DRW-0002 改写后的现行属主不一致：T01/T02 同时声明 ledger_store（E_OWNER_DUPLICATE）、T07 的 writes 认领已归 DRW-0002/T06 的 docs/DSH-BRIDGE.md（E_SCOPE_DECL_INVALID）",
            "options": "①改本图声明 ②交给 0002 承接 ③记债",
            "decision": "①+②：T02 不再声明 ledger_store，recover 的实现权威归 ledger_recover 模块（T02 自己），ledger_store 的唯一属主回到 T01；T07 删除 docs/DSH-BRIDGE.md 的 writes，该文档归 DRW-0002/T06，本任务只改代码；新增的两路径用例并入已归 T03 的 `tests/test_revision_rewritten.py`，不新增无主文件（原 `_paths` 文件已删除）。本图保留的模块与入口是历史合同引用，不重新授予写权；后续修改按 DRW-0002 当前属主派工。DRW-0002 的 DEC-01/DEC-13 对 rev24 的旧移交描述与本稿的差异登记 G-45（owner=supervisor，到期 0002 rev16）。",
            "owner": "supervisor",
            "revisit": "M2 若再拆 ledger 模块时重看；G-45 由 0002 rev16 对齐"
          }
        ],
        "decision_refs": [
          "DEC-23",
          "DEC-24",
          "DEC-25",
          "DEC-26",
          "DEC-27",
          "DEC-28"
        ],
        "authority_of": [],
        "idempotency": {
          "key": [
            "seq"
          ],
          "unique": [
            "seq"
          ],
          "transaction": "写盘步骤只碰 tests/fixtures/replay（幂等、可重复执行），不碰 ledger/ 的真账本"
        },
        "error_taxonomy": [
          "input",
          "conflict",
          "not_found"
        ]
      }
    }
  ],
  "forbidden": [
    ".git/**",
    "prd/**",
    "drawings/**"
  ],
  "confirmation": {
    "by": "operator",
    "at": "2026-10-27T00:02:00+08:00",
    "drawing_hash": "feabbf4e7f0fe3b264a080d0a48aced570f1bb48f0fec521e36e6a910eaca0c3",
    "capability_ref": "DRW-0001@rev24#feabbf4e7f0fe3b264a080d0a48aced570f1bb48f0fec521e36e6a910eaca0c3"
  }
}
```
