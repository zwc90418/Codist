## 结论（≤5 行）

**推荐不改代码：保留现有 impact r1，为同一 `(PRD rev51, ARCH rev52)` 按当前账本头追加 r2，重新评估新注册的 `DRW-0048`。** 这是扩大快照，不是缩小影响面。  
我在内存中走了 `impact_cone record`、`check --pair` 和生产 `dispatch.impact_gate`：补齐新增二阶答辩的模拟 r2 放行 `DRW-0048/T01`，不传 `block`、不用 grant；旧图 `DRW-0022/T04` 仍返回两个拒绝码。  
**不要先改第 1342 行，也不要先派 36 张 align。** 前者会改变曾被明确保留的 v2 快照语义；后者即使全部受理，按现有模块声明也清不掉 `ledger_shapes`。  
这是只读调查：未写文件、Git 或账本，未跑整套测试。`dispatch/M10/investigation-impact-r1.md` 仍为 0 字节。下文即报告正文；模拟答辩和模拟授权均不能用于正式登记。

## Q1 是不是 bug

**现场确有“已注册头部钉子没有被生产派工使用”的问题；但不是 `impact@2` 全部失去 `pinned_at_head`，也不是 v2 落地时漏改了一个版本常量。** 区别在于派工使用的是哪份钉子。

| 核对项 | 判定与证据 |
|---|---|
| 引入时间 | `git log -S 'pinned_docs[drawing_id]'` 与 `git blame` 均指向 `1bd233c9`，**2026-11-24 11:55:20 +08:00**。v2 锥已于 11 月 22 日的 `2f0fba72` 落地，对齐流同日由 `9052ecba` 接入。F03 后续裁定明确授权无候选块的 **v1** 派工使用注册钉子，并明确禁止改变 **v2 锥快照语义**。见 `dispatch/M8/REPAIR-01/F03/ruling-1.md:5`、`src/codist/arch_impact.py:1340`。 |
| 为什么 r1 挡住 0048 | r1 的锚是 seq **1306**；0048 首次注册是 **1308**，rev3 是 **1316**，任务和图激活是 **1317、1318**。生产入口传完整任务标识和整图模块，不传 `block`；v2 的 `pinned_docs` 只装锥中图纸在 `cone.inputs` 指定版本的可信正文。0048 在该快照中根本不存在。它声明 **9 个模块**，其中 **6 个**与 pending 相交，不是整图只声明 6 个。见 `arch/impacts/PRD-0001.rev51__ARCH-0001.rev52.json:396`、`src/codist/dispatch.py:425`、`src/codist/dispatch.py:485`、`src/codist/arch_impact.py:1287`、`src/codist/impact_points.py:359`。 |
| 哪条语义是明文 | REQ-98 要求 minor 局部处置；REQ-155 / AC-181 要求 complete 时精准冻结相交目标、新图可认领变化 REQ、对待对齐图的跨图依赖仍拒。F03 另有“四项同头不再要求重复重钉”的明文，但其无候选块的钉子来源及后续窄授权不能省略。**没有读到“v2 任一新图只要最新注册版钉头，就一律无视快照和待对齐依赖放行 build”的注册要求。** 见 `prd/PRD-0001.md:1307`、`prd/PRD-0001.md:1949`、`prd/PRD-0001.md:5454`、`reqdiscuss/codist/2026-11-21-m7b-impact-alignment.md:24`、`dispatch/M8/REPAIR-01/F03/prompt.md:33`。 |
| 测试覆盖 | `tests/test_alignment_flow.py:866` 验了显式块／钉子的领域分支；`:926` 的公开派工测试确实不传块，但夹具是 **v1**。缺的是“**v2 r1 → 锚后新图 → 同 pair r2 → 不传块的生产派工**”这一整条接缝。已有测试单独覆盖新图加入 r2，以及 r1、r2 按各自锚点回放，见 `tests/test_impact_cone.py:1299`、`tests/test_impact_cone.py:1316`。 |

现场的两个错误都是真的：手传已核验 rev3，完整 `point_verdict` 返回 `hold=[]`；生产形状不传块则返回两码。前一个结果能定位差异，**不能证明手传块是已授权修法**。实际唤醒证据：`run/supervisor/wake_packet.json:1`。

## Q2 历史样本

用已验证账本的 **`seq < 请求 seq`** 前缀、请求自己的 `at`、当时注册版本的模块和生产格式 `DRW-xxxx/Txx` 重跑 `point_verdict("dispatch_request", …)`；未传 `block`、未传 `reason`、未设 `drawing_closed`。两对均只有一份对应 impact 记录，记录时间早于请求。

| seq / target | 当时生效记录 | 实际放行分支 |
|---|---|---|
| **916** · `DRW-0030/T01`，`kind=build` | **43/47**，v2 r1，minor；PRD 注册 seq **700**，ARCH 与锥锚 **705**；目标 rev2 注册 **453** | pending 有 **1 图、2 任务、1 模块**，不是空锥。目标图、任务、4 个声明模块均不相交。`pol=[] → minor impact`，`hold=[]`、`grant=None`。③ 虽可用，但这里没有走③：v2 在 `pol` 为空处已返回。 |
| **1277** · `DRW-0047/T05`，`stage=build`、`kind=fix-only` | **47/48**，v2 r1，minor；PRD **1134**，ARCH 与锥锚 **1138**；目标 rev6 注册 **1274** | pending 为 **0 图、0 任务、0 模块**。同样返回 `gate={"kind":"impact","impact":"minor"}`、`grant=None`；不是 align、关图或授权。 |

证据：`ledger/current.jsonl:916`、`ledger/current.jsonl:1277`、`arch/impacts/PRD-0001.rev43__ARCH-0001.rev47.json:245`、`arch/impacts/PRD-0001.rev47__ARCH-0001.rev48.json:311`、`src/codist/impact_points.py:371`、`src/codist/impact_points.py:381`。**v2 下此前确有常规 build 成功；M10A 的新情况是锚后图引用了仍 pending 的模块。**

## Q3 解锁路径

| 路径 | 可行 | 代价 | 风险 | 依据 |
|---|---|---|---|---|
| **(d′) 同 pair 追加不收窄的 r2** | **可行，首选；已回放生产入口** | 一份新增二阶答辩、复核原答辩、一个新记录；不改图、不重新激活 | 须真实判断 0048 的契约影响；不能把“机器接受”冒充“无破坏已签署” | `src/codist/impact_cone.py:263`、`:281`；`tests/test_impact_cone.py:1299` |
| (a) v2 也取最新注册块 | 可开发，**不是本次前置** | 新政策裁决、实现、正反例、独立评审 | 直接放宽 `== SCHEMA` 会把最新正文写入也供 `pending()` 使用的历史快照表；调用方无条件传块则可能掩盖锥内旧图尚欠的对齐。两者都比现场需要的变化大 | `src/codist/arch_impact.py:1295`、`:1344`；`src/codist/impact_points.py:371`；`src/codist/alignment.py:227` |
| (b) 36 图逐张 align | 是真正的旧图收敛手段；**不是本目标的必要条件，也不保证解锁** | 至少 36 份实质修订、对应任务派工与受理；首阶须覆盖 REQ/AC，二阶按相关任务覆盖，受理须晚于实质变更 | 独立枚举 36 张图的锥钉版本和最新版本，70 个锥模块有 **14 个**不在这些图的任一模块声明中，含 `ledger_shapes`。若只加 align 任务而不改变模块声明，即使 36 图全受理，这 14 项仍可残留 | `src/codist/alignment.py:192`、`:205`、`:213`；`arch/impacts/PRD-0001.rev51__ARCH-0001.rev52.json:471` |
| (c) `impact-grant@1` | **不能单独解锁** | 即使取得精确到 `DRW-0048/T01` 的有效授权，也只消本例的 `E_IMPACT_HOLD` | `pol` 与 grant 无关，`E_ALIGNMENT_REQUIRED` 仍返回。按唤醒包的确切时刻重放，④栏对其他有效授权显示可用，但本任务匹配结果是 `None`；不能把栏目可用当作目标获准 | `src/codist/impact_points.py:145`、`:175`、`:381`；`tests/test_alignment_flow.py:1159` |
| (d) 手工删减 `affected` 或锥成员 | **不合法，也不能可靠解锁** | 真实输入纠错可以产生新 revision；没有纠错依据就不能缩面 | 官方入口按一阶与 ARCH diff 产生 `affected`，按钉死输入重算两阶集合；即使只删 `affected.modules`，独立的 pending 判据仍在。操作员批准也不能替代机器重算 | `src/codist/impact_cone.py:129`、`:139`、`:165`、`:275` |

**为什么 d′ 能过：** 按 seq **1318** 重新计算，pair、minor、`affected`、ARCH diff、一阶集合全部不变；二阶集合唯一变化是 **新增 `DRW-0048`**，其快照钉到 rev3。该图有真实接线指向受影响模块，例如 `drawing#close_drawing`，并非为解锁硬塞进锥。答辩由 113 项变 114 项；只沿用旧答辩时，实际得到 `E_IMPACT_CONE_UNANSWERED`。见 `drawings/DRW-0048.md:262`、`src/codist/impact_points.py:245`、`:317`。

在**仅内存、带模拟授权和答辩**的 r2 下，`record` 无 `--write` 退出 0，`check --pair` 无 findings，生产 `dispatch.impact_gate` 不传块放行；pending 反而从 **36 图变为 37 图**，仍是 **70 模块**。同一回放中旧目标仍被两码拦住。**变的是可以核验 0048 自身的快照，不是全局 hold 被清除了。**

## Q4 归属与注册

**本次解锁不需要新增 repair 任务。** 最小正式写集是新增的答辩／复核证据，以及工具生成的 `arch/impacts/PRD-0001.rev51__ARCH-0001.rev52.r2.json`；不动 r1，不手写账本，不改 `DRW-0048`。

1. 由督导复核 0048 rev3 对一阶变化的实际契约影响，把新增二阶答辩与原 `contract_break`、`scope_drift`、`silent_degrade` 整理为 `$defenses` 指向的 JSON。若发现确实需要先对齐，停在这里，不能为了绿灯填 `no_break`。`$cap` 必须是**覆盖本次 r2 判定**的真实授权；r1 有自己的引用，未查到它当然覆盖 r2 的证据。见 `arch/impacts/PRD-0001.rev51__ARCH-0001.rev52.json:38`、`src/codist/impact_points.py:101`。
2. 在操作员的可写环境先预览。以下 `$defenses`、`$cap` 是上一步准备好的值；`py` 指项目 Python 3.12。`record` 接受 `--prd-rev/--arch-rev`，**不是** `record --pair`。

```powershell
$env:PYTHONPATH = 'src'
$recordArgs = @('-B','-X','utf8','-m','codist.impact_cone','record',
  '--prd-rev','51','--arch-rev','52','--level','minor','--milestones','M1,M10B,M7',
  '--decided-by','supervisor','--capability-ref',$cap,'--defenses',$defenses,
  '--summary','纳入锚后注册的 DRW-0048 rev3，复核二阶契约影响',
  '--rationale','保持原影响面，按已验证账本头重算','--at',(Get-Date -Format o),'--json')
py @recordArgs
```

3. **只有预览退出 0，且差集仍与上文一致**，才执行 `py @recordArgs --write`。随后执行 `py -B -X utf8 -m codist.impact_cone check --pair PRD-0001.rev51__ARCH-0001.rev52 --json`，要求退出 0、输出 `[]`。再单独验**生产入口**，不以纯函数或派工试错代替验收：

```powershell
py -B -X utf8 -c "from datetime import datetime; from types import SimpleNamespace; from codist.dispatch import impact_gate; impact_gate('.',SimpleNamespace(target='DRW-0048/T01'),now=datetime.now().astimezone().isoformat()); print('impact gate: PASS')"
```

若写前账本头变化、答辩不全或结果不是预期差集，停止并重新预览。通过后才由督导按仓规启动受管 `scripts/supervisor_watch.py`；不需要重写 seq **1317、1318**，也不保证其他独立门一定放行。

**若另立长期代码修复：**

- **归属。** `arch_impact.py` 的登记移交链是 **`DRW-0022/T03 → T04`，最终 T04**；`tests/test_alignment_flow.py` 也落 T04。依据 `drawings/DRW-0022.md:62`、`:1525`、`:1531`、`:2989`，注册头 rev2 为 seq **309**，M7B 收口 **310**。若改 `dispatch.py`，移交归 **`DRW-0021/T03`**，见 `drawings/DRW-0021.md:805`；注册头 rev2 为 seq **251**，M7 收口 **296**。两图均在 `drawings/REGISTRY.json:1`。到 seq **1318** 未找到两图的 `task.accepted`；全账最近一条是 **1286，0047/T05**，不能当作这两图的受理凭据。
- **登记归属不等于拿到写权。** 实测有效 `handover_map` 给出上述归属；但在全仓注册块上直接查 `owner_of`，两个生产文件均报 `E_OWNER_DUPLICATE`，因为候选扫描先遇到历史图内多任务声明。故不能只凭“最后交给 T04”就派工，须让候选任务的实际写集门通过。见 `src/codist/ownership.py:169`、`:586`、`:615`。
- **不允许 `--reason align` 夹带 repair。** `has_new_align_work` 明确拒绝新增非 align 任务。反过来，“只要图在锥内，repair 注册一定失败”也不准确：钉头候选先消自身冲突，再查外部依赖和锥内条款变化。只读试算，重钉头的 0022 候选通过了这一层 policy；但用**完整图纸机器块**检查，其新 revision 仍被已收口的 M7B 冻结，而且当前 r1 下它的普通任务派工仍被挡。见 `src/codist/alignment.py:68`、`:243`、`:251`、`src/codist/drawing.py:274`、`:780`。
- **若批准改语义，最小代码写集**建议 `src/codist/arch_impact.py`、`tests/test_alignment_flow.py`。只为已核验、锚后首次注册、钉当前头且无待对齐跨图依赖的目标提供独立派工钉子；**不要覆盖** `pending()` 的历史 `pinned_docs`。若需改变已发布 REQ/AC，先走需求讨论与注册，不能用修 bug 名义替代。
- **注册命令与停止条件。** 走原图，先取得覆盖 0022 新 revision 的操作员授权，再由督导执行 `py -X utf8 -m codist.drawing amend <0022-rev3候选> --of 2 --reason repair --json`；只能新增 scope 内的 `repair` / `fix-only`。**注册成功也不等于可以自举派工**。另一选择是只包含实际修复模块的专图：先使来源图的真实 handover 和能力引用合规，再 `py -X utf8 -m codist.drawing check <新图> --stage list`，签署、评审后才 `--stage full`。移交没有独立免检通道：来源 amend、承接图注册、收口与依赖门仍适用，承接图注册后移交才生效。未见已批准的新图、移交或解冻凭据，不能声称这条施工链现在已绿。见 `src/codist/drawing_schema.py:947`、`src/codist/drawing.py:1276`、`:1340`、`src/codist/ownership.py:94`、`:169`。
- **回归验收。** 补真实 `dispatch.impact_gate(root, spec, now=…)` 测试，入口不传块：至少覆盖 r1 锚后新图、r2 已收录同图、旧钉／不可核验钉、待对齐跨图依赖、坏 v2 不放行，并断言旧图的 pending 不变。验收命令：`py -X utf8 -m unittest tests.test_alignment_flow tests.test_impact_cone tests.test_arch_impact_gate`，再 `py -X utf8 -m codist.arch check arch/ARCH-0001.md`。这些是未来施工验收命令，本次未运行。

## Q5 决定清单

1. **督导：**保留 r1、0048 rev3 和已有激活；不重派试错，不手改 `affected`，不发单任务 grant。
2. **督导：**按真实账本头生成 r2 预览，逐项复核唯一新增二阶图 `DRW-0048`；实质答辩不支持放行就停止。
3. **必须操作员批准：**若无明确覆盖 r2 的既有授权，补发限定本次判定的 `capability_ref`。缩面、豁免 align、改 v2 钉子语义或解冻历史里程碑均是不同决定，不能搭车批准。
4. **督导：**取得授权且预览一致后追加 r2，以 `check --pair` 和**不传块的生产派工门**双验；全部通过才恢复受管督导。
5. **督导：**将“锚后新图缺少可执行的解锁提示”和“无图声明的模块可能阻止 pending 清零”分开登记；均不作为本次 M10A 派工前置。