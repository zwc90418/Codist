**P0=0 / P1=4 / P2=1。存在 4 项未处置 P1，暂不建议合并 proposed。**

1. **[P1] [claims.proposed.json:8391](<仓库根>/dispatch/M3/A2/claims.proposed.json:8391)** 历史说明被认领为需求。`FLOW.draft#02#c06` 的“上一代 | 也叫 BLOCKED（错）…”仍是 `prd→REQ-06`、`basis=clause`，没有独立产品要求。→ 改为 `out_of_scope`，说明历史对照用途；复查混合表格中的历史行，不能只识别整张历史表。

2. **[P1] [claims.proposed.json:8678](<仓库根>/dispatch/M3/A2/claims.proposed.json:8678)** 已被取代的规则仍作为有效条款。`FLOW.draft#06#c06` 写“K 轮不收敛自动插 repair，不 block”，与现行 REQ-39“到顶报 `BLOCK_AMEND_BUDGET` 并阻塞”冲突；`FLOW.draft#15#c03` 的“每个状态至少一条动作”也未体现 REQ-06 对两个终态的豁除。→ 标明被哪个裁决取代并重判，不能无说明地保留 `prd`。

3. **[P1] [claims.proposed.json:8325](<仓库根>/dispatch/M3/A2/claims.proposed.json:8325)** target 仍有章节级映射残留。`FLOW.draft#01#c01` 定义 blocked，应对应 REQ-07，却指向施工串联的 REQ-06；`DRAWING.draft#09#c20` 的命令、路径可移植规则应对应 REQ-05，却指向交付物的 REQ-23。→ 按条款语义重新映射；target 存在与 `basis=clause` 均不能证明映射正确。

4. **[P1] [claims.proposed.json:1169](<仓库根>/dispatch/M3/A2/claims.proposed.json:1169)** 整节过滤仍排除了真实要求。`rule-injection#05#c04`“没注入或没确认不得开工”已进入 REQ-29，却因“背景/过程记录”降为 out；`closure#15#c06` 明确规定锚点基线、降级拒绝和 `retired[]`，却沿用整节“影响清单，不是需求”。→ 分别逐条核对 REQ-29/60；若按重复排除，应指出具体承接条款，不能把规范要求解释成背景。

5. **[P2] [criteria.md:33](<仓库根>/dispatch/M3/A2/criteria.md:33)** 物理行内多句共享判定，续行也可能重复切出条款。按本轮约定作为已知限制，不阻断；保留现有 owner、到期安排。

其余重点核验结果：

- 三类条款均有切分路径；1129 个 id 与正式文件完全一致。行号变化不改 id，前一节增删条款不影响后一节；同节插入会顺移后续编号。
- 五个标题 fallback 的正文确实承载对应需求，作为本轮显式例外可接受。`body_digest` 按文档形态校验，改 `kind` 无法绕过；续行、未切段落和代码块漂移也会被摘要检查拒绝，且不计入 REQ 认领。
- 内存反例确认：缺失、undecided、空/不存在/多 target、各种 `targets` 形状、空 reason、merged、waived、锚点豁免均被拒；`to_prd` 不认领 REQ。`text/kind` 不一致会报错；`basis` 仅是自述。
- 重算得到 **702 prd / 427 out，90/90 REQ 有未漂移认领**；258 次 verdict 变化、142 次降级、53 次提升（49+4）、19 次改 target 均真实。生成器只读执行 `build()` 与 proposed 一致，但上述反例说明语义回填尚未完成。
- 指定重点：decisions 六条映射及 c02 元规则、repair/scope-drift 的问题分析判定可接受；`REQUIREMENTS#11#c10→REQ-05` 有正文依据，启动器冲突已注明；c15 被后续部署裁决取代合理。REQ-72 主来源 `m2-executability#11#c01` 已认领。
- 未发现受保护目录改动、旧测试修改或锚点/REQ/AC 删除。正式 claims 仍为旧 `@1`、1129 条，claims/coverage 与 HEAD 内容一致；评审前后 Git 状态一致。

复跑使用已安装的 Python **3.12.9**，设置 `PYTHONPATH`、禁用字节码；本环境 `py` 启动器不可用。

| 命令范围 | 实际结果 |
|---|---|
| proposed strict、非 strict；正式 claims；sources | 全部 exit 0 |
| 目标测试完整运行 | `Ran 47`，`FAILED (errors=2)`：临时目录不可写 |
| 无需临时目录的三个目标测试类 | `Ran 45 / OK` |
| 全量测试 | `Ran 1309`，`FAILED (failures=5, errors=596)`，大量受临时目录及锁文件权限限制 |

测试包含具体错误码、摘要漂移和 strict/非 strict 差异断言，并非只看 exit 0；但本次**不能确认完整测试集 OK**。上述 4 项 P1 是回填语义阻断，与沙箱导致的测试失败分开处理。