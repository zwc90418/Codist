结论：**r1 三项 P2 的原问题已关闭；新增 1 项 P2（干跑 hash 更新错段）、1 项 P3。**仅做静态复核，未运行测试、未修改文件。

P0：无。

P1：无。

**P2-1：干跑记录绑定错版本，破坏了 r1 第 14 项。**  
[dry-run.md:3](/F:/codist/dispatch/DRW-0016/dry-run.md:3) 把 **rev3** 的历史 hash 改成当前候选 `17433b5f…`，而 [rev4 段:40](/F:/codist/dispatch/DRW-0016/dry-run.md:40) 仍绑定旧候选 `e1961339…`。因此“干跑绑定已更新到当前候选”的陈述不成立。  
最小修法：恢复 rev3 的 `32c4859231b8cef36dd0f9d5b84ca9a0a5a426afcd4c177589b0b623546d3447`；将 rev4 段的短 hash、完整 hash 更新为 `17433b5f…` 对应值。当前 [更新脚本:5](/F:/codist/dispatch/DRW-0016/rev4/x_fix_dryrun3.py:5) 只取首次匹配，正是错段原因。

P3：[§5:105](/F:/codist/drawings/DRW-0016.md:105) 的“`drawing check` 只做文件级覆盖”范围过宽；[校验器:1193](/F:/codist/src/codist/drawing_checks.py:1193) 仍检查显式方法目标。最小修法：限定为“对这里的类级目标，只做文件级覆盖”。

三项原 P2 的关闭依据：

- **权限冲突已关闭。**[T07:2624](/F:/codist/drawings/DRW-0016.md:2624) 恰好五条 `must_not`，明确区分评审者只写报告、worker 只申请、督导经 `codist.review` 按同一能力表落账；与 [REQ-127:1601](/F:/codist/prd/PRD-0001.md:1601) 一致，没有禁止督导授权写账。
- **W-08 已关闭。**[负例:608](/F:/codist/drawings/DRW-0016.md:608) 已恢复收据语义，与 `CasesExecution` 的[退出码不符及失败收据断言:1334](/F:/codist/tests/test_audit_fixes.py:1334) 对应。`to` 与 [T01 authority_of:1389](/F:/codist/drawings/DRW-0016.md:1389) 相同；[D-02/D-03:1273](/F:/codist/drawings/DRW-0016.md:1273) 共享判据一致，无声明悬空。command/manual 五形态由 [C-05:1205](/F:/codist/drawings/DRW-0016.md:1205) 承担。
- **边界披露缺失已关闭。**[§5:105](/F:/codist/drawings/DRW-0016.md:105) 明确“不证明类存在／c5、c6 已执行”，符合 [`method is None`:1162](/F:/codist/src/codist/drawing_checks.py:1162) 分支；[干跑第 11 项:56](/F:/codist/dispatch/DRW-0016/dry-run.md:56) 已改为收据随后据实记录，没有冒称已证明。

14 项中，其余落点未见回退：12 个 pin/prerequisite、23 条 scope、T01 AC-141、D-08 不使用 `created`、删除 C-01／增加 C-05、T02 c1…c6、T08 同一输入快照限定及 DRW-0019 去向均保留。

`amend` 静态推理：未发现三项修复新增的明确拒绝项。上述 hash 错段也不会被现有[干跑门禁:355](/F:/codist/src/codist/drawing_relations.py:355) 捕获——它接受全文出现 revision **或** hash 前缀。裸 `amend` 仍有 r1 已知的时钟阻塞：[_full_findings:1267](/F:/codist/src/codist/drawing.py:1267) 未传 `now`，存在授权文件时会触发 [E_IMPACT_GRANT_SHAPE:945](/F:/codist/src/codist/arch_impact.py:945)。须按既有方案注入真实当前时钟；本轮不据此宣称 full/strict 已通过。