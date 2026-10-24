# DRW-0001 rev24 独立干跑（只读）

> 摘录 codex 最终答复；日志全文在仓库外 `codist-dryrun/rev24-dryrun-codex.log`。

**结论：rev24 候选稿暂不能签。** 哈希与版本引用一致，六项编辑都能找到；但旧执行条款没有同步清理，部分 DEC 只是登记了缺口，尚未形成可复核判据。

以下“候选”均指 [DRW-0001.rev24.md](F:/codist-dryrun/DRW-0001.rev24.md)，仓库 rev23 仅用于差异对照。未运行 `drawing check`，未修改文件、联网或提交。

**1．自身一致性**

解析成功，无解析 findings。结果如下：

- `revision = 24`。
- 去掉 `confirmation`，按 `codist.drawing_schema.drawing_hash` 复算得到：
  `cbae5518ec0816823b6d17aa6d105fee5dc2d7f253a16da09ef6a1a2651f68a8`
- 与 `confirmation.drawing_hash` 完全一致。
- `capability_ref` 为 `DRW-0001@rev24#` 加上述完整哈希，三者一致。
- 顶层 `prd` 与七个任务的 `traces.prd` 完全一致，均为 rev11、哈希 `975fdf07…8776e`；也与实际 PRD 复算结果一致。

**机器块内**没有 `"rev": 8`、旧哈希 `38f4e15c…` 或 `@rev23`。但不能据此说旧口径已清零：

- `prd_registered(PRD-0001,8)` 仍在候选第 **805、1600、1813、1956** 行。
- T03 X-07 第 **2227** 行仍断言“当前 PRD rev8、6 个里程碑、55 条需求”。
- 正文第 **54、161** 行仍出现旧 PRD 哈希。

**2．六处改动的自洽性**

| 改动 | 核对结果 |
|---|---|
| ① 删除两处 `forced` | T06、T03 的声明键确已删除；但正文和 T05 D-07 仍要求使用它，未自洽。 |
| ② `traces.prd` 全钉 rev11 | 七处全部完成；旧前置条件、正文和 X-07 未同步。 |
| ③ scope、T03 加 AC-29 | 第198、2466行均已加入；其所属 REQ-20 未加入相应 `req_refs`。 |
| ④ C-18 改跑契约分类测试 | 第2394行已改；X-09 仍要求它证明“T03 不碰别人文件”，命令与断言错配。 |
| ⑤ 新增 C-19、C-20 | 命令存在，均已进入 T03 `done_when.evidence`；没有新增对应 `expected[]`。 |
| ⑥ DEC-23…26 四条五段记录 | `gap/options/decision/owner/revisit` 齐全，四个 `decision_refs` 均能指到记录；内容落实程度不足。 |

此外，候选还将 schema 从 `codist/drawing@1` 升到了 `@2`；当前闭集明确不接受 `forced`，因此 D-07 的旧指令会直接误导实现者。

**3．命令与可判性**

使用 `E:\python\python.exe`（Python 3.12.9），设置 `PYTHONPATH=src`，并禁用字节码写入：

- **C-19**：模块存在，实际命令退出 **1**，`Ran 4 tests`、`errors=4`。四个用例均在创建临时目录时失败，提示 `No usable temporary directory`；本次只读沙箱不允许其夹具写入。**这不证明业务实现失败，也不能记为测试通过。** 静态读取可见它确实断言了拒绝异常、恰一条 `capability.denied`、角色信息和敏感值不泄露。
- **C-20**：实际退出 **0**，打印 `PRD PRD-0001 rev11：61 条需求`。源码的 `propose` 分支只打印后返回，未进入写盘路径。
- T03 第2435、2436行已将 C-19/C-20 纳入 `done_when.evidence`。
- **仍不可充分判定**：C-20 本身只提供退出码，没有“不写 plan”的断言收据。现有 [test_milestones_propose_prd.py:42](F:/codist/tests/test_milestones_propose_prd.py:42) 有前后快照断言，却未被候选的 C 直接调用。
- `expected[]` 明确残留旧口径：T03 **X-07、X-09**，以及 T05 **X-05** 的 HEAD 判定。

**4．rev23 五项阻断对照**

按两份评审 §1 的五项裁定归并：

| 项目 | rev24 改到了哪里 | 尚未落实 |
|---|---|---|
| ① 自判派生分类 | C-18 终于调用 `test_contract_author` | 分类器仍取 `contracts[-1]`，没有证明“至多一条、先于任务提交”；C-17 仍读手写五行清单，无 T03。未解决。 |
| ② `plan` 加锁 | 本候选无相关修改 | 原实现已有锁；收据仍是 mock，`test_plan_segments` 仍无真实持锁用例。收据缺口未补。 |
| ③ 声明收紧 | 删除两处 `forced`；DEC-23 引入 OWNERS 说明 | 两个 OWNERS 条目确实存在；但 T05 仍要求 `forced`、HEAD 与旧围栏语义。**DEC-26 声称移除判据，实际没移除。** |
| ④ 重号即拒 | DEC-24 记录两条拒绝路径 | 隔离 registry/账本路径的测试推到 rev25；`test_revision_rewritten` 仍未接入 C。**只是登记，未完成证明。** |
| ⑤ 每条 C 有可复跑收据 | C-17/C-18 已分开，新增两条 C | C-18 与 X-09 错配；收紧、重号测试仍缺直接 C；其他旧收据错配未改。部分完成。 |

DEC-25 记录了注册后代码前进的事实，但“当前 HEAD 可重现”未绑定固定 SHA 或具体回执；它不能替代同一源码版本的完整收据。

**5．缺口清单**

以下建议均针对候选稿修订，不表示本次已实施。

**p1：会误导实现或验收**

- [候选:1644](F:/codist-dryrun/DRW-0001.rev24.md:1644)：D-07 仍要求新增已被 `@2` 禁止的 `forced`；删除该指令，并同步正文第48、155行到 OWNERS 口径。
- [候选:2504](F:/codist-dryrun/DRW-0001.rev24.md:2504)：DEC-26 声称移走判据，但 T05 D-07、X-05、authority 仍在；实际删改这些条款，并明确承接图的任务与收据。
- [候选:2227](F:/codist-dryrun/DRW-0001.rev24.md:2227)：X-07 仍验 rev8/55条需求；按 rev11 更新断言，并逐项对齐四处 rev8 前置条件和正文“依据”。
- [候选:2239](F:/codist-dryrun/DRW-0001.rev24.md:2239)：X-09 的“不碰别人文件”不由新 C-18 证明；给该性质独立收据，再为契约分类写对应断言。
- [候选:2394](F:/codist-dryrun/DRW-0001.rev24.md:2394)：C-18 所调用的分类器仍未落实唯一性和顺序，见 [test_contract_author.py:109](F:/codist/tests/test_contract_author.py:109)；补齐规则及反例断言，再保留此验收入口。
- [候选:2488](F:/codist-dryrun/DRW-0001.rev24.md:2488)：DEC-24 没有兑现两条路径可独立观察；加入隔离两路径、排除 stale confirmation 干扰的测试，并接入 C/evidence。
- [候选:970](F:/codist-dryrun/DRW-0001.rev24.md:970)：X-09 声称“真实持锁”，对应测试仍 mock；增加真实持锁的子进程收据。
- [候选:964](F:/codist-dryrun/DRW-0001.rev24.md:964)：能力表断言仍绑定 `test_ledger_codes`；让 C-14 调用真正覆盖映射闭集的 `test_capability_table`。
- [候选:976](F:/codist-dryrun/DRW-0001.rev24.md:976)：仍宣称跑过 rotate、命中第7行，而对应测试没有运行 rotate；补真实操作收据，或收窄断言到实际检查内容。
- [候选:2400](F:/codist-dryrun/DRW-0001.rev24.md:2400)：新增 C 只有步骤和 evidence，缺对应性质断言；补 C-19 的留痕断言与 C-20 的打印/不写盘断言，并将快照测试接入验收。

**p2：追溯或边界未写全**

- [候选:2452](F:/codist-dryrun/DRW-0001.rev24.md:2452)：T03 承担 AC-05 却未追溯 REQ-03/AC-05，AC-29 也未回指 REQ-20；补齐任务及 scope 的相应引用。
- [候选:2496](F:/codist-dryrun/DRW-0001.rev24.md:2496)：`当前 HEAD` 会移动，且后续强制顺序只有 DEC 文字；绑定固定源码 SHA、完整回执路径与顺序检查入口。
- [候选:2488](F:/codist-dryrun/DRW-0001.rev24.md:2488)：提到 DEC-03，但本图没有该记录；补全它所属的图、版本和定位。

**p3：措辞**

- [候选:86](F:/codist-dryrun/DRW-0001.rev24.md:86)：正文仍说收口“13步”，实际已18步；更新数量或删掉易过期的计数。

干跑结束
tokens used
123,693
**结论：rev24 候选稿暂不能签。** 哈希与版本引用一致，六项编辑都能找到；但旧执行条款没有同步清理，部分 DEC 只是登记了缺口，尚未形成可复核判据。

以下“候选”均指 [DRW-0001.rev24.md](F:/codist-dryrun/DRW-0001.rev24.md)，仓库 rev23 仅用于差异对照。未运行 `drawing check`，未修改文件、联网或提交。

**1．自身一致性**

解析成功，无解析 findings。结果如下：

- `revision = 24`。
- 去掉 `confirmation`，按 `codist.drawing_schema.drawing_hash` 复算得到：
  `cbae5518ec0816823b6d17aa6d105fee5dc2d7f253a16da09ef6a1a2651f68a8`
- 与 `confirmation.drawing_hash` 完全一致。
- `capability_ref` 为 `DRW-0001@rev24#` 加上述完整哈希，三者一致。
- 顶层 `prd` 与七个任务的 `traces.prd` 完全一致，均为 rev11、哈希 `975fdf07…8776e`；也与实际 PRD 复算结果一致。

**机器块内**没有 `"rev": 8`、旧哈希 `38f4e15c…` 或 `@rev23`。但不能据此说旧口径已清零：

- `prd_registered(PRD-0001,8)` 仍在候选第 **805、1600、1813、1956** 行。
- T03 X-07 第 **2227** 行仍断言“当前 PRD rev8、6 个里程碑、55 条需求”。
- 正文第 **54、161** 行仍出现旧 PRD 哈希。

**2．六处改动的自洽性**

| 改动 | 核对结果 |
|---|---|
| ① 删除两处 `forced` | T06、T03 的声明键确已删除；但正文和 T05 D-07 仍要求使用它，未自洽。 |
| ② `traces.prd` 全钉 rev11 | 七处全部完成；旧前置条件、正文和 X-07 未同步。 |
| ③ scope、T03 加 AC-29 | 第198、2466行均已加入；其所属 REQ-20 未加入相应 `req_refs`。 |
| ④ C-18 改跑契约分类测试 | 第2394行已改；X-09 仍要求它证明“T03 不碰别人文件”，命令与断言错配。 |
| ⑤ 新增 C-19、C-20 | 命令存在，均已进入 T03 `done_when.evidence`；没有新增对应 `expected[]`。 |
| ⑥ DEC-23…26 四条五段记录 | `gap/options/decision/owner/revisit` 齐全，四个 `decision_refs` 均能指到记录；内容落实程度不足。 |

此外，候选还将 schema 从 `codist/drawing@1` 升到了 `@2`；当前闭集明确不接受 `forced`，因此 D-07 的旧指令会直接误导实现者。

**3．命令与可判性**

使用 `E:\python\python.exe`（Python 3.12.9），设置 `PYTHONPATH=src`，并禁用字节码写入：

- **C-19**：模块存在，实际命令退出 **1**，`Ran 4 tests`、`errors=4`。四个用例均在创建临时目录时失败，提示 `No usable temporary directory`；本次只读沙箱不允许其夹具写入。**这不证明业务实现失败，也不能记为测试通过。** 静态读取可见它确实断言了拒绝异常、恰一条 `capability.denied`、角色信息和敏感值不泄露。
- **C-20**：实际退出 **0**，打印 `PRD PRD-0001 rev11：61 条需求`。源码的 `propose` 分支只打印后返回，未进入写盘路径。
- T03 第2435、2436行已将 C-19/C-20 纳入 `done_when.evidence`。
- **仍不可充分判定**：C-20 本身只提供退出码，没有“不写 plan”的断言收据。现有 [test_milestones_propose_prd.py:42](F:/codist/tests/test_milestones_propose_prd.py:42) 有前后快照断言，却未被候选的 C 直接调用。
- `expected[]` 明确残留旧口径：T03 **X-07、X-09**，以及 T05 **X-05** 的 HEAD 判定。

**4．rev23 五项阻断对照**

按两份评审 §1 的五项裁定归并：

| 项目 | rev24 改到了哪里 | 尚未落实 |
|---|---|---|
| ① 自判派生分类 | C-18 终于调用 `test_contract_author` | 分类器仍取 `contracts[-1]`，没有证明“至多一条、先于任务提交”；C-17 仍读手写五行清单，无 T03。未解决。 |
| ② `plan` 加锁 | 本候选无相关修改 | 原实现已有锁；收据仍是 mock，`test_plan_segments` 仍无真实持锁用例。收据缺口未补。 |
| ③ 声明收紧 | 删除两处 `forced`；DEC-23 引入 OWNERS 说明 | 两个 OWNERS 条目确实存在；但 T05 仍要求 `forced`、HEAD 与旧围栏语义。**DEC-26 声称移除判据，实际没移除。** |
| ④ 重号即拒 | DEC-24 记录两条拒绝路径 | 隔离 registry/账本路径的测试推到 rev25；`test_revision_rewritten` 仍未接入 C。**只是登记，未完成证明。** |
| ⑤ 每条 C 有可复跑收据 | C-17/C-18 已分开，新增两条 C | C-18 与 X-09 错配；收紧、重号测试仍缺直接 C；其他旧收据错配未改。部分完成。 |

DEC-25 记录了注册后代码前进的事实，但“当前 HEAD 可重现”未绑定固定 SHA 或具体回执；它不能替代同一源码版本的完整收据。

**5．缺口清单**

以下建议均针对候选稿修订，不表示本次已实施。

**p1：会误导实现或验收**

- [候选:1644](F:/codist-dryrun/DRW-0001.rev24.md:1644)：D-07 仍要求新增已被 `@2` 禁止的 `forced`；删除该指令，并同步正文第48、155行到 OWNERS 口径。
- [候选:2504](F:/codist-dryrun/DRW-0001.rev24.md:2504)：DEC-26 声称移走判据，但 T05 D-07、X-05、authority 仍在；实际删改这些条款，并明确承接图的任务与收据。
- [候选:2227](F:/codist-dryrun/DRW-0001.rev24.md:2227)：X-07 仍验 rev8/55条需求；按 rev11 更新断言，并逐项对齐四处 rev8 前置条件和正文“依据”。
- [候选:2239](F:/codist-dryrun/DRW-0001.rev24.md:2239)：X-09 的“不碰别人文件”不由新 C-18 证明；给该性质独立收据，再为契约分类写对应断言。
- [候选:2394](F:/codist-dryrun/DRW-0001.rev24.md:2394)：C-18 所调用的分类器仍未落实唯一性和顺序，见 [test_contract_author.py:109](F:/codist/tests/test_contract_author.py:109)；补齐规则及反例断言，再保留此验收入口。
- [候选:2488](F:/codist-dryrun/DRW-0001.rev24.md:2488)：DEC-24 没有兑现两条路径可独立观察；加入隔离两路径、排除 stale confirmation 干扰的测试，并接入 C/evidence。
- [候选:970](F:/codist-dryrun/DRW-0001.rev24.md:970)：X-09 声称“真实持锁”，对应测试仍 mock；增加真实持锁的子进程收据。
- [候选:964](F:/codist-dryrun/DRW-0001.rev24.md:964)：能力表断言仍绑定 `test_ledger_codes`；让 C-14 调用真正覆盖映射闭集的 `test_capability_table`。
- [候选:976](F:/codist-dryrun/DRW-0001.rev24.md:976)：仍宣称跑过 rotate、命中第7行，而对应测试没有运行 rotate；补真实操作收据，或收窄断言到实际检查内容。
- [候选:2400](F:/codist-dryrun/DRW-0001.rev24.md:2400)：新增 C 只有步骤和 evidence，缺对应性质断言；补 C-19 的留痕断言与 C-20 的打印/不写盘断言，并将快照测试接入验收。

**p2：追溯或边界未写全**

- [候选:2452](F:/codist-dryrun/DRW-0001.rev24.md:2452)：T03 承担 AC-05 却未追溯 REQ-03/AC-05，AC-29 也未回指 REQ-20；补齐任务及 scope 的相应引用。
- [候选:2496](F:/codist-dryrun/DRW-0001.rev24.md:2496)：`当前 HEAD` 会移动，且后续强制顺序只有 DEC 文字；绑定固定源码 SHA、完整回执路径与顺序检查入口。
- [候选:2488](F:/codist-dryrun/DRW-0001.rev24.md:2488)：提到 DEC-03，但本图没有该记录；补全它所属的图、版本和定位。

**p3：措辞**

- [候选:86](F:/codist-dryrun/DRW-0001.rev24.md:86)：正文仍说收口“13步”，实际已18步；更新数量或删掉易过期的计数。

干跑结束
