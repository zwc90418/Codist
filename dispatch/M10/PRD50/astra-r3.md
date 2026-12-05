VERDICT: fail  
COUNTS: P0=0 P1=3 P2=2 P3=0

FINDINGS:
- [P1] `prd/PRD-0001.md:2306`，`REQ-187.statement/source_refs` | 新切点写清了，但唯一来源仍认领旧切点，已确认计划也没有承接新切点的 M10A 任务。 | `prd/PRD-0001.md:2309` 只指向 `#06`；`reqdiscuss/codist/2026-11-29-m10-release.md:170` 和 `reqdiscuss/codist/claims.json:12265` 仍将“本 REQ 与配套 ARCH 注册成功”判给 `REQ-187`。`docs/plan.milestones.json:253` 把它分给 M10B；`docs/MILESTONES.draft.md:483` 的 M10A 清单没有它。**操作员、需求执笔者**须追加决定并回指，保留旧锚点；**督导、计划及图纸执笔者**须明确 M10A 哪个任务、以哪条注册事实触发切换。不能用 seq 1299 或 1302 代替。
- [P1] `prd/PRD-0001.md:4969`，`AC-167.c7–c11.verify` | 五个非 M10 验收目标在现树找不到；其中 c11 不只是方法改名，现有判据与 PRD 相反。 | `tests/test_worker_contract.py:2531` 的 `Lifecycle` 没有 c7–c10 指定的四个方法；`:2600` 的短名 `test_c7` 验的是另一件事。`prd/PRD-0001.md:4989` 要跨派发接收同任务最近前报，`src/codist/review_lenses.py:227` 却要求同一派发，`tests/test_review_lenses.py:689` 也把不同派发列为拒绝例。**督导派工、worker 合同与评审实现负责人**修复；不能拿旧收据或相似方法名代证。
- [P1] `prd/PRD-0001.md:5353`，`AC-178.c1–c3.verify` | 三条命令都指向不存在的 `tests.test_worker_contract.Dispatch` 测试类，不能证明新、旧派发生命周期兼容。 | 后两条在 `prd/PRD-0001.md:5358`、`prd/PRD-0001.md:5363`；现树事件测试类是 `tests/test_worker_contract.py:881` 的 `Events`。`src/codist/prd_consistency.py:265` 只查模块文件，不查类或方法，因此这三条不会增加那 87 条 warning。**需求执笔者与派发生命周期负责人**须逐例对齐真实断言，不宜只替换类名。
- [P2] `prd/PRD-0001.md:136`，`REQ-02` 对 `REQ-201` | “payload 内零时间戳，唯一例外是 `prd.registered.payload.confirmed_at`”与授权事件必填 `expires_at` 字面冲突。 | `prd/PRD-0001.md:2460` 要求到期字段；`src/codist/ledger_core.py:519` 要求它是带时区时间，`ledger/current.jsonl:1300` 就有实例。授权四键本身写对了。**需求执笔者**应区分事件发生时间与授权到期事实。
- [P2] `prd/PRD-0001.md:383`，`REQ-20` 对 `REQ-187` | 旧条款把里程碑 ID 限为“M 加数字”，新条款却直接以 `M10A` 为生效条件。 | `src/codist/milestones.py:53` 的实际语法允许一个大写字母后缀，已确认计划也使用该后缀。**需求执笔者**应修正文法描述，不应改已注册计划的 ID。

COVERAGE: **已逐条核过 `PRD-0001` rev50 全部 201 REQ / 227 AC，不是增量评审。** ID 连续、无重复；REQ→AC 均有目标，每条 AC 均被认领。逐个解析了 314 个 `source_refs`，均能落到本包实际讨论小节，每条 REQ 至少有一个 `prd` 判定回指。99 条 `cases` 型 AC 的 444 个判据编号与 `cases[].id` 按序相符；`AC-216.c5` 末尾的 `c3` 是交叉引用，不是第六例。**需求、验收、锚点 ID 无悬空，不等于命令无悬空**：上列两组共 8 个旧测试目标是反例。

- **原 2：条文已改，端到端未关。** `prd/PRD-0001.md:2306`、`prd/PRD-0001.md:6392` 明确：M10A 实现任务落地并注册后才切换；此前按 `REQ-100`，不要求非法 `supersedes` 字段。`AC-213.c6` 的首图门现在就生效：注册前须有同版独立 `review@2`，绑定正文 SHA-256、字节数，覆盖全部 REQ/AC；占位和增量报告均不算。未关的是第一条 P1 所列来源与任务归属。
- **原 3：关闭。** `prd/PRD-0001.md:2460`、`prd/PRD-0001.md:6793` 正确区分现状与交付：现行四必填 `object/reason/expires_at/authorization`，`object` 恰为 `kind/id/revision`；`scope` 是拟增的可选键。`grant.revoked.grant_id` 只能取被撤 `grant.recorded.seq` 的十进制字符串；同授权串也只撤这一份。
- **原 5：PRD 侧关闭。** `prd/PRD-0001.md:2339`、`prd/PRD-0001.md:6494` 统一事件码为 `BLOCK_NO_ROUTE`；读记录的显式 `block_code_table`，不从任务推断。`@1` 恰八码，只有 `@2` 接受第九码；小写 `test_block_no_route` 是方法名，不是事件码。
- **原 7：按“首图注册前”关闭。** `prd/PRD-0001.md:2427`、`prd/PRD-0001.md:6726` 与 Git 实际路径一致：`511a7d14` 有 M9 收口与回放材料，`11ced7f9` 改账本，`87e85b7c` 改 `src/` 与 `tests/`，`542d4bb3` 有派工、报告与收据。不是四批 M10 注册，也不能说早于**起草**：首图候选已在更早的 `9564fd39`。
- **原 8：关闭。** `prd/PRD-0001.md:2262`、`prd/PRD-0001.md:6226` 要求授权前在本包追加讨论小节，把新锚点或明确复用的本包锚点判给本次 REQ 并写入 `source_refs`。`c6` 只给有理由、REQ/AC 均标退役且保留回指的 `prd → retired` 同级例外；不全局抬高 `retired`，不放宽 `src/codist/sources.py:128` 的降级拒绝。
- **P2 原 9：关闭。** `prd/PRD-0001.md:2273`、`prd/PRD-0001.md:6265` 恢复默认额度 **400 × 50% = 200 行**，不以文件当前行数为基数；新模块只许挂既有层并记 `arch.module.provisional`，借临时映射增层或换层必须拒绝。

**版本与哈希：** rev49/rev50 注册快照中，195 REQ、221 AC 的条目字节相同；六组只改 `statement/criterion`，所有 `source_refs`、case 命令、ID 和预期退出码均未改。上列 8 个旧目标不是 rev50 改坏的。rev50 正文机器块与注册快照一致；完整 Markdown 原始字节的 SHA-256 为 `667271fd04d6dc08f1124010582079db6eabb898c7e8fe795b7e30b44ff7242e`，`bytes_len=352250`。去掉 `confirmation` 的机器块 `prd_hash=80932ec424990efd426b1860854da3ccac3380281c031cf5b57d75b5412b920f`；REQ+AC 投影 `digest=ca4333227899820e08052e870c432aa820c19f7edfa38ab495be42c95e9cf61b`。三者不可互换。`prd/PRD-0001.md:6994` 的确认先于注册；账本顺序为重签 1298 → PRD 注册 1299 → ARCH rev51 注册 1301 → plan rev34 确认 1302，后两版的 pin 和摘要吻合。

**warning 与放行：** 87 条均对应尚未交付的 `tests.test_m10_*` 命令，是计划内 PRD warning，不是 87 份通过证据（`dispatch/M10/PRD50/report.md:26`、`src/codist/codes.py:84`）。本报告的**范围足以支撑全版失败记录，不足以签发首图放行记录**；缺的不是 coverage，而是 P1 关闭证据。请勿据此生成 passing `review.json`。

**首图侧另有两项阻断，不重复计入 PRD 计数：** ① **图纸执笔者**交付 rev2 并重钉上游：`drawings/DRW-0048.md:17` 仍为 rev1，钉 PRD rev48、ARCH rev49；须补 T01 授权形状及跨图验收边界、T02 关图形状与收口消费者、T03 码表写集与 `W-05` 正负例、T04 真实派工入口。② **督导组织独立只读干跑**：`dispatch/DRW-0048/dry-run.md:1` 绑定旧图哈希，时间为 2026-11-29 22:00 +08:00，早于 plan rev34 确认的 23:15:51.532 +08:00。最终候选确定后须重新干跑、逐项处置，以新 `drawing_hash` 和不晚于注册的真实时间出具收据，不能只换哈希。全程未运行测试或门禁，未修改文件。