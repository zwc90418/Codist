P0: 0  P1: 0  P2: 4  P3: 1

P0、P1：无。

- [P2] [drawings/DRW-0019.md:125](F:/codist/drawings/DRW-0019.md:125) — **负例码语义仍未修复，新增 W-16 也错配。** 权威码表中，`E_TRACE_UNKNOWN` 指未知 REQ/AC，`E_REVIEW_DEBT_SHAPE` 指债务形状错误，`E_CONFIRMATION_STALE` 指图纸确认摘要过期；正文重新解释不能改变这些合同。W-16 又把报告过期绑定到 `E_CONFIRMATION_STALE`，而现有 `plan.py:78` 返回 `E_PROGRESS_STALE`。§4 也没有处置表声称的码语义表。— 按领域合同正式登记缺码、绑定真实返回码，并要求负例断言具体码。

- [P2] [drawings/DRW-0019.md:766](F:/codist/drawings/DRW-0019.md:766) — **人工记录仍同时被允许创建和禁止写入。** `created` 已包含 `dispatch/M6/manual.jsonl`，但 `forbidden` 仍禁止整个 `dispatch/**`。“证据豁免”不成立：`ownership.py:782` 对声明检查禁区，`:970` 对文件优先检查禁区，没有证据类别例外。— 在机器合同中消除冲突，精确声明可写证据路径，不能只靠正文解释。

- [P2] [drawings/DRW-0019.md:129](F:/codist/drawings/DRW-0019.md:129) — **收口接缝仍未闭合，并与 DRW-0016 冲突。** 本文称 `review_checks#gates` 不判清零，但 DRW-0016 的 W-32、D-10 明确要求它拒绝未清 P2。本图 T01/D-06（第 986 行）也没有所声称的 runner 接缝合同，T01 机器块相较 rev1 完全未改。假 closure runner 无法证明真实入口消费该判定。— 协调两图的唯一调用链、共享债务输入和实施责任，补调用真实 `closure.run_cases`、仅替换下游执行器的接缝证据。

- [P2] [drawings/DRW-0019.md:1909](F:/codist/drawings/DRW-0019.md:1909) — **新增 skill 修改声明不可执行。** 两条 `modified` 只有 `path/reason`，缺 `lines/fields`，且 `OWNERS.json` 未将这两个文件归给 T03。按 `ownership.py:838–843`，会产生 `E_SCOPE_DECL_INVALID`。D-12 虽补齐实体交付责任，既有两片仍无有效修改权限。— 补合法属主登记及精确修改范围，或使用符合既有权限合同的声明。

- [P3] [drawings/DRW-0019.md:71](F:/codist/drawings/DRW-0019.md:71) — **“red 逐字执行 PRD case 命令”仍不准确。** T02 只有 C-01、C-03 两条 red，分别对应 AC-27/c1、AC-28/c1；其余六条通过 green 类级命令覆盖。§6 的处置仍重复这一误述。— 明确写成“两条原样 red、八条 case 由类级 green 覆盖，收口逐方法留证”。

r1 逐条结论：

| 原 finding | 复审结果 |
|---|---|
| 负例码语义 | 未关闭 |
| AC-42 过期拒绝 | BOM 与合法编码过期两条反例已齐；真实码仍未闭合 |
| 人工记录创建范围 | 已补 created，禁写冲突未关闭 |
| 五片 skill 交付物 | D-12、六份路径已补；新增修改权限问题 |
| 收口接缝 | 未关闭 |
| case“逐字”措辞 | 未关闭 |
| 两条 green 的 EP 引用 | 已关闭，分别为 EP-14、EP-15 |

计数核对一致：**16 条 wiring、27 个步骤（7/5/15）、12 条 AC、8 个 case**。12 条 AC 均有任务及对应步骤认领；8 个 case 均被本任务步骤点名。`block.json` 与正文机器块除 `confirmation` 外一致。

对比 rev1/rev2 注册快照，未发现删除 AC、case 或旧步骤，未将 manual 改为 machine，未削弱原机器判据；新增问题及正文合同冲突如上。

全程只读，未运行测试套件、case 或修改文件。