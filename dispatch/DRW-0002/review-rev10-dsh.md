**不能派**：rev10 仍把唯一一次 `@1` 自举的豁免固定写成 `revision=9`（本块是 rev10，confirmation 是 `DRW-0002@rev10#8b70…`），并在边界保留 `pending_checks`/`--require-checks` 旧写法；派工后 T01 的默认门禁与自举收据会按两套规则实现，必须先前滚为 rev11。

机械基线已复核：评审对象固定为 rev10/seq 56；重算 `8b70…` 与 confirmation、frozen json sha256 `eb694c…` 一致；`drawing check` / `--stage list` 0，`plan --check` 0，`prd check` 0（24 warn），`sources check --prd` 0，`drawing check 0001` 0，`ledger verify --full` 0；M1 32/32 REQ、40/41 AC（缺 AC-29）；`milestones propose --prd` 退 2；`.tmp-secret.txt` 不在工作树；六个旧红测试现均退 0；工作树干净。

rev8 的 11 条：**8 条修对**（①属主口径、②移交表+链自检、③删 resolution_by、⑤@2 隔离、⑥T10 机器块顺序/generated、⑦七个目录尾斜杠、⑧writes 措辞、⑨AC-02/61 ac_deferred）；**3 条残留**（④自举 p1、⑩T08 baseline 正文 p2、⑪计数 p2）。另见新增问题 #3/#5/#6/#7/#8/#9。

| # | severity | 位置 | 现象 | 依据 | 建议修法 |
|---|---|---|---|---|---|
| 1 | p1 | [DRW-0002.md:2122](drawings/DRW-0002.md:2122)、[:483](drawings/DRW-0002.md:483)、[:1321](drawings/DRW-0002.md:1321)、[:1273](drawings/DRW-0002.md:1273) | DEC-03 把唯一豁免写成 `drawing_id=DRW-0002 且 revision=9 且 capability_ref=DRW-0002@rev<本块 revision>#<drawing_hash>`；本块 `revision=10`、confirmation 是 `...@rev10#8b70…`。D-03/X-09 写的是“本块 revision”。边界 483 又写缺检查器记 `pending_checks`、`--require-checks` 才是强断言，和 D-03/DEC-14“默认缺一项即 E_CHECK_MISSING”相反。C-05 明说“不触发首次注册门禁”，X-09 只有反例 → 自举正例仍无收据。 | block `revision=10` + confirmation；D-03 [:1205](drawings/DRW-0002.md:1205)；DEC-14 [:2210](drawings/DRW-0002.md:2210)；X-09 [:1273](drawings/DRW-0002.md:1273)；`drawing check` pass | DEC-03 改成 10/“本块 revision”；删 483 的旧写法；`test_check_registry` 加正例（本块+capability_ref 放行）+反例（别的图拒），C-05 只作重复校验收据。 |
| 2 | p2 | [DRW-0002.md:115](drawings/DRW-0002.md:115) vs [:1553](drawings/DRW-0002.md:1553)、[:2130](drawings/DRW-0002.md:2130)；[:136](drawings/DRW-0002.md:136) vs [:1977](drawings/DRW-0002.md:1977) | T02 D-02 仍写 OWNERS 27 条（17 入口测试 + 9 文档 + PROGRESS），机器块/DEC-04 是 30 条（20 + 9 + 1）；T03 仍写“本图 12 条记录”，实际 22 条。 | 机器块 :1553/:2130、:1977；脚本计数 owners=30、decisions=22 | 27→30、17→20、12→22；从集合派生，不手写。 |
| 3 | p2 | [DRW-0002.md:108-109](drawings/DRW-0002.md:108)、[:129-130](drawings/DRW-0002.md:129)、[:222](drawings/DRW-0002.md:222)、[:239-240](drawings/DRW-0002.md:239)、[:265-267](drawings/DRW-0002.md:265) | 正文任务摘要与机器块不一致：T01 evidence C-01…C-09（机器 11）、X 预期 X-01…X-07（机器 X-01…X-09）；T02 C-01…C-07（机器 8）、缺 X-07；T07 C-01…C-05（机器 6）；T08 C-01…C-05（机器 6）、缺 X-05；T10 C-01…C-15（机器 17），还留一段 C-01…C-08 的旧步骤。 | 机器块 :1384-1396、:1698-1708、:3070-3078、:3278-3286、:3783-3802 | 按机器块重生成摘要，或删掉正文重复的 C/X 编号，只保留说明。 |
| 4 | p2 | [DRW-0002.md:233-240](drawings/DRW-0002.md:233) | T08 正文 C 表只有 5 条，C-02 仍是 `sources check`，没有 rev10 新增的 `sources baseline --write`；机器块 6 条（C-02 baseline --write、C-03 check），正文 X 预期也停在 X-01…X-04（机器 X-01…X-05）。 | 机器 steps :3224-3276；expected :3186-3214 | 补 C-02，正文 C/X 对齐 6 条/5 条。 |
| 5 | p2 | [DRW-0002.md:2331-2338](drawings/DRW-0002.md:2331)、[:1591](drawings/DRW-0002.md:1591)、[:2554](drawings/DRW-0002.md:2554)、[:2999](drawings/DRW-0002.md:2999) | T04 X-02 用 C-03 `test_drawing_contract` 证明字段认领/intent/prerequisite，但 D-04 把三个反例放在 `test_contract_checklist`（C-01）；T01 C-08 的 action 又让 `test_drawing_contract` 覆盖“字段认领”，与 AC-58 只归 T04 traces 冲突。T04 X-03 用 C-04 断言“全量 discover 0 失败”，C-04 只跑两个测试模块，且 fail 明说“C-04 用全量 discover 代替”是失败。同类：T02 X-03 只 run C-03 却断言 undeclared（C-04）；T05 X-04 只 run C-05 却断言 early（C-04）/0003（C-06）；T07 X-03 只 run C-03 却断言 baseline（C-04）。 | T04 D-02/D-04 :2303-2318；C :2353-2381；T01 C-08 :1348；T04 fail :164 | 字段认领只留 T04 C-01；删 T01 C-08 的“字段认领”或改成引用；X-03 改 run C-01/C-04 并删 discover 断言；成对 X 的 run 指向两条 C 或加组合收据。 |
| 6 | p2 | [DRW-0002.md:358](drawings/DRW-0002.md:358)、[:1547](drawings/DRW-0002.md:1547)、[:2202](drawings/DRW-0002.md:2202) | 规则①/D-01/DEC-13 写“两图都声明同一模块报 E_OWNER_DUPLICATE”，但当前 0001 rev23 与 0002 rev10 都声明 `drawing/prd/ledger/ledger_core/dsh_bridge/scope_drift` 6 个模块；DEC-01 的移交表应先判，但文字没写“有移交条目时不报 DUPLICATE”。T02 C-07/C-08 却要 0002 胜出并退 0。 | `DRW-0001.rev23.json` modules 11 与 0002 18，交集 6；X-06 :1609 | 明确“先按 DEC-01 移交表；无移交条目且两图声明才 DUPLICATE”；C-08 用当前两张注册图跑正例。 |
| 7 | p2 | [DRW-0002.md:1448](drawings/DRW-0002.md:1448)、[:2901](drawings/DRW-0002.md:2901)、[:3327](drawings/DRW-0002.md:3327) vs [:1553](drawings/DRW-0002.md:1553) | 三份新文档（`docs/DRAWING-CODES.md`、`docs/PORTABILITY-EXEMPTIONS.json`、`docs/anchors.baseline.json`）只在 `created`，不在 OWNERS 30 条；AC-78 要求入口级测试与文档进 OWNERS，规则③也把文档属主落在 OWNERS；创建后任何改写会落规则⑥ E_OWNER_UNKNOWN。 | AC-78 [PRD-0001.md:1645](prd/PRD-0001.md:1645)；rule ③ :360；D-02 :1553 | 以创建任务为属主补进 OWNERS（30→33），或明确 `created` 授予持续写权并补正反例。 |
| 8 | p2 | [DRW-0002.md:3670](drawings/DRW-0002.md:3670)、[:2727](drawings/DRW-0002.md:2727) | T06 C-03 / T10 C-05 的 `doctor --json` 期望 0，但 T06 D-01 明说缺依赖/凭据退 2；环境前提只写 PYTHONPATH，没写 DSH_HOME 凭据，L1 换机复跑会红。 | T06 D-01 :2727；T10 C-05 :3670；环境前提 :488 | 把凭据列为 C-03/C-05 的环境前提，或改用离线夹具；L1 记跳过条件。 |
| 9 | p3 | [DRW-0002.md:2542](drawings/DRW-0002.md:2542)、[:2250](drawings/DRW-0002.md:2250)/[:2252](drawings/DRW-0002.md:2252) vs [:406](drawings/DRW-0002.md:406)、[:267](drawings/DRW-0002.md:267)/[:3625](drawings/DRW-0002.md:3625)、[:1249](drawings/DRW-0002.md:1249) | 残留版本/编号字面：T05 X-02“因 rev10 失效”应为 rev11；DEC-19 正文说改 AC 走 PRD rev11，摘要表说 rev12（rev11 已不改 AC-30/62）；T10 fail/must_not 仍把干净环境写成 C-14/C-13（实际 C-16）；T01 X-05 说“rev8 字节未被改动”，对象是当前 rev10。 | PRD rev11；T10 C-16 :3769；T01 X-05 :1249 | 统一 rev11/rev12、C-16、rev10。 |

## 001 / M1：仍然不能 close

0002 完工 + 001 rev24 只是必要条件：

- **rev24 自身**：`DRW-0001.md:171` 仍钉 rev8；`confirmation.at` 05:40 晚于账本 seq 40 的 05:25:14；必须重钉 rev11、`@2`、真实时刻，注册后 `plan --write`。
- **L0**：0001 scope 仍有 REQ-06（M3，`:179`）且缺 AC-29（`:187-198`）；当前两图 32/32 REQ、40/41 AC。AC-29 必须由 rev24 补进 scope/traces/任务，并修 `milestones propose --prd`（实测退 2）。
- **L1**：0001 有 6 条 `expect_exit=1` 的 evidence（`:1001`/`:1296`/`:1474`/`:1692`/`:1863`/`:2040`），对应测试现均退 0，L1 复跑必红；AC-05 的 `capability.denied` 只有事件类型与能力表（`ledger_core.py:81,95`），全仓无写入点；`dispatch/M1/manual.jsonl` 不存在；AC-02/AC-61 的 `docs/closure/M1.json` 也不存在（PRD rev11 的合法路径，需督导写）；rev23 的 5 条 p1（forced 见 `DRW-0001.md:1945/:2474`、C-17/C-18 见 `:2390/:2399`、b786728 见 issue-inventory:16）仍待 rev24；12 条干净副本测试（DEC-22）与轮换收据也未清。
- **L2**：`EVENT_TYPES` 31 类、无 `milestone.closed`（`ledger_core.py:49-85`）；REQ-56 在 M2，只有 DRW-0003 能写收口事件；DEC-10 只让 0003 在 M1 收口前注册/开工，**不产生事件**。所以 `milestone.closed` 仍是硬依赖，M1 不能由 0002+rev24 正式 close（operator.override 不是正式 closed）。

## 设计风险

- **跨图符号重叠：必须改**（见 #6）。`authority_of` 不授予写权这一层已修对；剩下的是当前两图 6 模块双声明与 DEC-01 优先级没写死。
- **`@1` 自举：必须改**（见 #1）。DEC-03 的 rev9 字面 + 无正例收据，是唯一的 p1。
- **码表扩容：可接受**。PRD rev11 的 AC-35 已改为“规模由代码常量决定”，T01 D-04 预登记终态码，未再写死 48。
- **18 模块 > 15：可接受有期限例外**。DEC-07 有 owner、到期 2026-11-06、capability_ref 与理由；按并集 23 登记，不能声称满足 15。
- **`.tmp-secret.txt`：删除可接受，轮换未完成**。文件不在工作树，但 operator 轮换收据仍缺，是 M1 收口阻塞条件（DEC-05）。
- **AC-65：方案可接受，未验收**。T10 C-16 是真复跑；但 `doctor` 的 C-03/C-05 依赖本机凭据（见 #8），干净副本的 12 条测试也不在 AC-65 判据里。

## 如果只能改三处

1. **自举门**（#1）：DEC-03 的 `revision=9` 改成 10/“本块 revision”，删 483 的 `pending_checks` 旧写法，给 `test_check_registry` 加本块正例与别的图反例；C-05 只作重复校验。
2. **属主模型**（#6+#7）：规则①/D-01/DEC-13 写明“DEC-01 移交表优先，只有无移交条目且两图声明才 DUPLICATE”；把三份新文档以创建任务为属主补进 OWNERS（30→33）或明确 `created` 授予持续写权。
3. **正文/机器块一次同步**（#2/#3/#4/#5/#9）：按机器块重生成 T01/T02/T07/T08/T10 的 evidence/X；补 T08 的 `sources baseline --write` C-02；把 T04 X-02 改 run C-01、X-03 删 discover 断言；27→30、12→22；清掉 rev10/rev11、C-14/C-13、rev8 的残留字面。

全程只读，未改仓库任何文件。
