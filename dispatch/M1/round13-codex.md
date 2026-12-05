P0=0 / P1=0 / P2=6

本次未修改文件、未提交、未写账本。已实际执行只读 audit、账本全量校验、摘要重算及内存负例；完整 closure 复跑与会创建临时文件的测试未执行。

1. **101 条确实清零，但处置方式需要准确表述。**

   用当前同一套判据重算历史 rev25 与当前 rev27，结果分别为 **101 / 0**，五类数量吻合。

   | 判据 | 重算 | 实际处置 |
   |---|---:|---|
   | `E_DELIVERABLE_NO_REQ` | 70→0 | 原 46 个交付物中，42 个补回指、**4 个**登记 infrastructure；24 条任务回指缺口中，23 条补齐，1 条通过移除误挂的 REQ-06 消除。另新增 T03/D-05。 |
   | `E_AC_NOT_EXECUTED` | 10→0 | 补对应命令步骤并纳入证据；rev27 再补四条明确测试命令。 |
   | `E_ENTRY_CROSS_AUTHORITY` | 9→0 | **6 个入口产生的 9 条 finding**，通过有序 `resolution_by` 解决。 |
   | `E_E2E_MISMATCH` | 6→0 | EP-01/02/03 规范化签名；EP-05/06 使用具体调用；EP-09 将声明改成 `check`。 |
   | `E_WIRING_UNWALKED` | 6→0 | W-01/03/06/11/12/22 均能匹配创建者或下游步骤。 |

   未发现摘掉 AC 或删除交付物来隐藏 finding。不能说“70 条全部靠补真实回指”，也不能把签名可匹配等同于运行时每条分支都已执行。证据：[原始审计](<仓库根>/dispatch/M1/audit/DRW-0001.before.json:1)、[复查审计](<仓库根>/dispatch/M1/audit/DRW-0001.after.json:1)、[四类 infrastructure 声明起点](<仓库根>/drawings/DRW-0001.md:972)、[T03 infrastructure 与新增交付物](<仓库根>/drawings/DRW-0001.md:2499)、[新增步骤](<仓库根>/drawings/DRW-0001.md:1257)。

2. **没有靠删 AC、删交付物、放宽判据或修改旧测试期望通过。**

   逐对象比较结果：

   - `scope.ac_refs` 的 11 条、七个任务各自的 `ac_refs` 全部不变。
   - 交付物按 T01/T02/T04/T05/T06/T07/T03 为：`18/3/5/7/3/6/4 → 18/3/5/7/3/6/5`；原有交付物字段内容未改，只增加追溯字段。
   - REQ traces：T01 删除 REQ-06；T04、T06 各增加 REQ-01；T03 增加 REQ-51。
   - 原有全部 `step.run` 的命令和退出码不变。PRD 工作区未改，重钉 rev16→17 后涉及的 AC `verify` 也相同。
   - 对 HEAD `232f769` 做字节比较，`drawing_selfproof.py`、`entry_authority.py`、`drawing_checks.py`、`drawing_codes.py` 均未改；测试差异只有新增两条历史快照用例。

   注意 EP-06 的 **入口 e2e** 从 unittest 成功路径改为真实 CLI 的不可达端口负例，期望由 0 改为 2；这是证据形态变化，不能隐去，但没有修改旧夹具断言。证据：[历史 scope](<仓库根>/drawings/archive/DRW-0001.rev25.md:174)、[当前 scope](<仓库根>/drawings/DRW-0001.md:184)、[EP-06](<仓库根>/drawings/DRW-0001.md:432)、[`_covers`](<仓库根>/src/codist/drawing_selfproof.py:322)、[交付物与 AC 判据](<仓库根>/src/codist/drawing_selfproof.py:505)、[e2e/wiring 判据](<仓库根>/src/codist/drawing_selfproof.py:1491)。

3. **创建者语义在现有“按符号归属”的合同下成立；不能扩大解释 e2e 的证明范围。**

   九个入口的 `created_by` 全部保持原值，没有把执行收据的 T03 改成创建者。EP-01/02/03 增加 T02，EP-04/08/09 增加 T01，声明的是静态可达符号的外部属主。

   EP-09 改成 `check` 后，`confirm` **仍有声明和测试**：T06 的 `authority_of` 保留 `milestones#main`，交付物明确描述 confirm 拒绝出口，W-19/W-22 的负例仍指向 `tests.test_cli_exit`，测试包含拒绝时不改写、不新建计划文件。证据：[入口声明](<仓库根>/drawings/DRW-0001.md:350)、[T06 交付物](<仓库根>/drawings/DRW-0001.md:2100)、[authority](<仓库根>/drawings/DRW-0001.md:2227)、[W-19](<仓库根>/drawings/DRW-0001.md:748)、[confirm 测试](<仓库根>/tests/test_cli_exit.py:104)。

   我用内存 mock 实测 `check` 返回 0、`Ledger` 调用次数为 0。因此 **EP-09 的 check e2e 不证明 confirm 写路径，也不证明 W-19 的账本读取分支**；该部分依赖另外保留的测试收据。这与源码提前返回一致：[milestones.py:291](<仓库根>/src/codist/milestones.py:291)。

4. **M1 投影、证据清单与 seq 148 一致；现有 `event_digest_matches:true` 有可复核依据。**

   从当前图纸和 PRD 重建证据输入，再使用投影中保存的执行结果重算，得到：

   `c0b1c0c4cb525e013cebb024504f7a942c6f4e7367d5ec52e15db7f0982b5965`

   与投影及 seq 148 payload 完全相同。账本全量校验通过；前 143 行与 HEAD **逐字节相同**，包括旧 seq 75。

   独立计数为 **32 REQ、41 AC、166 条任务证据**。41 条 AC 分为 28 command、10 manual、1 file、**2 deferred**；AC-02、AC-61 不能算已验证。证据：[投影摘要](<仓库根>/docs/closure/M1.json:2444)、[seq 148](<仓库根>/ledger/current.jsonl:148)、[旧 seq 75](<仓库根>/ledger/current.jsonl:75)、[延期 AC-02](<仓库根>/docs/closure/M1.json:2065)、[延期 AC-61](<仓库根>/docs/closure/M1.json:2286)、[现有 check 输出](<仓库根>/.tmp-r13-m1-after.json:25)。

   **完整 closure check 未执行**：它会运行包含临时文件、锁文件及写操作的证据命令；上述结论是输入、保存收据、摘要与事件的一致性复核，不冒充本次全部重新执行。

5. **REQ-06 移除属于单图纠偏，没有缩减 M1 的里程碑范围。**

   单图 `scope.req_refs` 确实从 11 缩到 10，T01 同步移除 REQ-06；但确认计划原本就将 REQ-06 分配给 M3，且本轮计划未改。重新计算 M1 范围仍为 32 条，直接调用 L0 判据结果为 `[]`。

   这消除了错误认领，**并未实现 REQ-06**；其实现义务仍留在 M3。证据：[计划归属](<仓库根>/docs/plan.milestones.json:67)、[范围处置](<仓库根>/dispatch/DRW-0001/rev26/scope-change.md:19)、[L0 判据](<仓库根>/src/codist/closure_model.py:159)。

6. **历史快照没有放宽引用真实性校验。**

   rev25 快照与 HEAD 中旧主文件正文一致，其机器块 hash 对上 seq 88；rev25/26/27 JSON 字节 hash 也分别对上注册事件。

   快照必须满足目标 revision、drawing ID 和注册 `drawing_hash`，才能提供 schema 与声明序 wiring；JSON 产物另核 `json_hash`。证据：[快照读取](<仓库根>/src/codist/drawing.py:449)、[真实性校验](<仓库根>/src/codist/drawing.py:478)、[可信契约装载](<仓库根>/src/codist/drawing.py:539)、[注册事件](<仓库根>/ledger/current.jsonl:88)。

   两条新增用例分别锁住契约恢复和篡改后不提供契约。**原用例未执行**，因为它们会创建、移动、写入临时文件；我另做了不落盘的内存负例：模拟快照缺失、篡改、错 revision，DRW-0002 均产生 2 条、DRW-0003 均产生 1 条 `E_ENTRY_REF_RESOLUTION`。正常状态实际 audit 两图均为 **0**。证据：[正例](<仓库根>/tests/test_entrypoint_reference.py:862)、[篡改负例](<仓库根>/tests/test_entrypoint_reference.py:886)。

7. **本轮未发现未处置 P0/P1；记录型及维护欠账计 P2 六项。**

   M2 追加 seq **149** 合理：逐项比较旧、新投影，唯一变化是 `DRW-0004/T05/C-05` 的输出摘要；直接只读调用派生与渲染函数、按绝对根目录归一化，当前输出的两个 hash 都匹配新收据。新增总数恰为 **6**，override 恰为 **2**。证据：[变化的收据](<仓库根>/docs/closure/M2.json:344)、[新摘要](<仓库根>/docs/closure/M2.json:1183)、[seq 149](<仓库根>/ledger/current.jsonl:149)。

   六项 P2：

   - **claims 条款级未完成**：owner=supervisor，M3 开工前。[TODO:12](<仓库根>/docs/TODO.md:12)
   - **CLI 家族边界未定**：owner=operator，下一张相关 `@5` 图注册前；现有码只检查同签名。[TODO:13](<仓库根>/docs/TODO.md:13)
   - **两张引用图仍钉 rev25**：引用有效，但升级维护仍待办；owner=supervisor，两图下次升版。[TODO:14](<仓库根>/docs/TODO.md:14)
   - **T03 历史收据整理**：当前新增 D-05 已有复跑记录，不是缺失当前证据；余项按已登记的历史整理欠账计，owner=supervisor，下次升版。[TODO:15](<仓库根>/docs/TODO.md:15)、[现有收据](<仓库根>/dispatch/DRW-0001/T03/receipt.md:21)
   - **部分 expected 未逐条绑定 run**：owner=supervisor，下次 `@5` 图升版。[TODO:16](<仓库根>/docs/TODO.md:16)
   - **报告回填与事实表述未同步**：rev26 注册结果仍“待回填”；新报告在本复审结束前已预写“无 P0/P1”，而复审表仍待填；“46 个补回指”“24 条全靠回指消失”的说法也需按第 1 问修正。此项未见独立 owner/到期登记，下一步应由本轮记录维护者据实际复审结果同步。[评审:54](<仓库根>/reviews/DRW-0001.rev26.md:54)、[报告:9](<仓库根>/dispatch/M1/round-2026-11-05a-report.md:9)、[报告:27](<仓库根>/dispatch/M1/round-2026-11-05a-report.md:27)、[报告:66](<仓库根>/dispatch/M1/round-2026-11-05a-report.md:66)

**未处置的 P0/P1：无。**