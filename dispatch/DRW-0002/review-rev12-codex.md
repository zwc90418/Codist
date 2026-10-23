**能派：rev12 已修正“仅凭 registry 绕过首次注册门禁”的 p1；剩余两项 p2 和一项 p3 须在对应任务验收前关闭。**

评审入口固定为 **DRW-0002 rev12／账本 seq 58**，hash 为 `db28693bf30895096566501c4699e699cb41615829f4bbdf982ffc62ce8f1472`。重算 hash、confirmation、冻结 JSON、注册事件均一致。全程只读，工作树无改动。

| # | severity(p1/p2/p3) | 位置 file:line | 现象 | 依据 | 建议修法 |
|---|---|---|---|---|---|
| 1 | p2 | [DRW-0002.md:1562](/F:/codist/drawings/DRW-0002.md:1562)、[366](/F:/codist/drawings/DRW-0002.md:366) | 重复属主分支虽然补上了，却排在“本图 modules 声明”之后。按“命中即止”执行，双声明会先命中②，无法到达⑦。 | 同图 [X-01:1594](/F:/codist/drawings/DRW-0002.md:1594) 明确要求无移交的双声明报 `E_OWNER_DUPLICATE`。 | 在模块属主返回前检查重复：移交优先；无移交则检查候选数量；唯一才返回。 |
| 2 | p2 | [DRW-0002.md:3408](/F:/codist/drawings/DRW-0002.md:3408)、[3271](/F:/codist/drawings/DRW-0002.md:3271) | 基线负例方向与证据绑定仍有缺口：夹具写“基线里少一条锚点”，但 W-17 要证明“当前记录少了基线中的锚点”；X-02 又把拒绝重建、保留旧字节、幂等等断言全部绑定到一次成功的真实 `baseline --write`。 | [W-17:1112](/F:/codist/drawings/DRW-0002.md:1112)；[C-02:3313](/F:/codist/drawings/DRW-0002.md:3313)。基线 `{A}`、当前 `{A,B}` 是合法追加，不能证明锚点删除被拒。 | 负例改成“基线包含、当前缺失”；把重建拒绝、旧字节保留和重复执行断言绑定到 C-01 的隔离测试，C-02 只证明真实文件成功落盘。 |
| 3 | p3 | [DRW-0002.md:1264](/F:/codist/drawings/DRW-0002.md:1264)、[1336](/F:/codist/drawings/DRW-0002.md:1336)、[3725](/F:/codist/drawings/DRW-0002.md:3725) | 当前命令读取 rev12，说明仍称重复校验 rev11；隔离复验的不变性断言也仍比较 rev11 文件。 | 实际机器块 `revision=12`，命令目标是当前 `DRW-0002.md`。 | 从受测块取得 revision/hash，比较本次 rev12 的源文件和冻结产物；另测历史兼容时再明确指定 rev11。 |

以上是**合同与收据设计问题**；没有把尚未交付的新实现描述成已经实测失败。

rev11→rev12 的主要处置成立：注册事实已限定为**有效账本链中同图号、revision、hash 的 `drawing.validated`**，registry 仅作索引；`--require-checks` 已在 DEC-14 明确为不看注册表的强断言。基线更新也已要求先校验旧基线，doctor、T05 字面命令、T10 X→C 引用均已修正。最终 hash 的独立干跑确认见 [dry-run.md:222](/F:/codist/dispatch/DRW-0002/dry-run.md:222)。

覆盖与结构核对结果：

- 两图 scope 覆盖 M1 **32/32 REQ**；任务认领覆盖 **40/41 AC**，缺的仍是已登记移交的 **AC-29**。
- 0002 的 **24 REQ／30 AC** 与任务 traces 并集完全一致，没有混入 M2/M3；0001 仍含 M3 的 **REQ-06**，rev24 应移出。
- **75 条 C／55 条 X**：C 均有唯一命令、整数 `expect_exit`，evidence 与 X 引用无悬空；18 个模块和全部 authority 引用均被 wiring 覆盖。
- OWNERS **33 条**，路径无重复；声明键均在拟定闭集中，当前没有既有路径误报 `created`。写权来源已统一为 **`path_prefix`＋本图 `modules` 声明**。
- `drawing check --stage list`、`ledger verify --full`、`prd check`、`sources check --prd`、`milestones check` 均退出 **0**；现有校验器的 full **内存校验**返回 `[]`。这些结果不代替新机制的施工验收。

**0002 完工＋001 rev24 重钉 rev11、修掉 inventory 汇总五条 p1，仍不能直接认定 001 close。** rev24 还须逐项兑现：

1. **移除六条先红 evidence。** T01/T02/T04/T05/T06/T07 都仍把同一测试同时要求退出 1 和 0；例如 [DRW-0001.md:1001](/F:/codist/drawings/DRW-0001.md:1001)。终态复跑无法同时满足。
2. **落实 AC-29、AC-05、AC-07。** AC-29 进入 scope/traces/任务，修通 `propose --prd`——本轮实跑仍退 **2**；完成 `capability.denied` 留痕和 AC-05/07 人工判定。DEC-11/18 的移交成立，尚未完成交付。
3. **落实六模块移交及文档写权。** 删除六模块声明，按表调整入口和 wiring；对齐旧 T07 的 `docs/DSH-BRIDGE.md` 写声明与新 OWNERS 属主。
4. **关闭原评审未被“五项汇总”涵盖的缺口。** 包括三个新测试进入 D/C/evidence、能力表收据指向、真实持锁子进程证据、重号检查两条来源的隔离证明、直读账本白名单，以及 `_SCOPE_ROOT` 跨根污染。原文见 [reviewer-1.md:135](/F:/codist/dispatch/DRW-0001/review-rev23/reviewer-1.md:135)、[reviewer-2.md:217](/F:/codist/dispatch/DRW-0001/review-rev23/reviewer-2.md:217)。
5. **兑现 DEC-22，更新最终收据。** 修清十二条干净副本失败；使用 `@2` 和真实签署时间；最终注册、状态变化后重生成进度并复跑，不能沿用旧回执。

**M1 的 L0/L1/L2 还差：**

- **L0：**rev24 真正认领 AC-29；督导收口时写 AC-02→M5、AC-61→M3 的 `ac_deferred[]`。这两项符合 rev11 授权，不是新缺陷。
- **L1：**两图 evidence 和 AC verify 当场复跑；十二条 manual AC 中，两条合法延后保持未验证，其余十条补判定。目前 `manual.jsonl`、`docs/closure/M1.json` 均不存在；轮换收据也仍缺。
- **L2：****DRW-0003／`milestone.closed` 仍是 M1 正式收口的硬依赖。** DEC-10 只解除启动循环，还须实现收口、生成并复核 `evidence_digest`。单张 001 的派生 close 则不以该事件为必要条件，见 [closure.md:57](/F:/codist/reqdiscuss/codist/2026-10-23-closure.md:57)。

六项设计风险的判定：

- **跨图符号重叠：可接受。** 符号引用不再授予写权；落实移交，并修 finding 1 的检查顺序。
- **自举：可接受。** rev12 已取消固定 `(DRW-0002, rev9, hash)` 豁免，改认有效账本中的历史注册事实；实际 rev1…rev12 均有事件。未来无事件的新版本仍须 `@2`＋六项。
- **码表扩容：可接受。** rev11 以代码常量为权威；施工验收须逐码核对 fix 与收据。
- **18 模块超过 15：可接受有期限例外。** DEC-07 已登记 owner、日期、授权引用和理由，按并集 23 核验。
- **`.tmp-secret.txt`：删除处置可接受。** 文件确已不存在；轮换收据仍按 DEC-05 阻塞 M1 收口。
- **AC-65：方案可接受，尚未验收。** 仓库外 venv、清空 `PYTHONPATH`、核对安装副本导入均已落入合同；十二条干净副本失败继续由 rev24 兑现。

**如果只能改三处：**

1. **T02 属主判定顺序：**先消解移交和重复，再返回唯一属主。
2. **T08 基线收据：**修正负例方向，把拒绝重建、字节保留、幂等绑定到隔离测试。
3. **本次对象绑定：**清除 rev11 残留，让复验与不变性检查明确覆盖 rev12 的 hash 和文件。
