督导复核（三件事，按顺序做完再收口）：

1. **r6 没落盘**：`review-task-r6.md` 写了，但 `codex-r6.md` 不存在——最终态还没过评审。
   按你的 r6 题目重跑一次，把结果写进 `dispatch/M6-fix/N1N2N3/codex-r6.md`。

2. **9 条红灯要收口（这是本轮的真实缺口，不许留给下一轮）**：你 §5 的诊断我认，但它们不是
   "别人的问题"，是当前 HEAD 的事实。做完下面四条，全量必须 **0 失败**：
   - `py -m codist.plan --write`（`docs/PROGRESS.md` 是派生文件，允许你跑；跑完 `plan --check` 必须 0）。
   - `reviews/REVIEW-DEBT.json` 补 DRW-0019（rev3、hash 取 `drawings/REGISTRY.json` 的值、
     `status: "placeholder"`、`owner: "supervisor"`、`due: "M6 收口前"`、reason 写
     "DRW-0019 自评审 3 轮，无独立正式评审（占位）"）。只加这一条，别动其它 21 条；
     `py -m codist.review_debt check` 必须 exit 0。
   - `tests/test_next_stage.py` 里"下一个是 DRW-0016/T01"的硬编码：改成**从已注册事实派生**
     （plan/registry/next 的输出），不要只把字面量换成 DRW-0019/T01——换字面量下一次注册又会红。
   - `tests/test_arch_unblock.py` 用当前 ARCH 重算 PRD rev30 候选集导致与历史记录不等：
     改成按**该记录当时的 ARCH 快照**重算，或把该记录的期望值固定为记录值并在注释里写清
     "历史记录不随上游升版重算"。不许放宽断言语义（比如把比较改成子集）。

3. **收口口径**：全量 `py -m unittest discover -s tests -t .` 必须 0 失败（预计 2559+ 条）；
   r6 若只剩"静态判据无法保证运行时执行"这类**已知边界**，写进 report 的残留项即可，不再加判据。
   如果 r6 又指出可静态修复的硬伤，修完再复审一轮（r7），直到只剩已知边界或 0/0/0。

报告更新在 `dispatch/M6-fix/N1N2N3/report.md`（追加"漂移收口"一节 + 最终 r6 计数），
不要覆盖已有内容。仍然是：不碰 prd/arch/drawings（DRW-0019 图本身）、不改 @7 版本号、不 Git。
