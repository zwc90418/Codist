# 独立调查：DRW-0058/T03 的 AC-228/c1 能否在其写集内收口

只读设计调查（`gpt-6.2-astra`，high，只读，不跑测试、不写文件）。先读：`dispatch/DRW-0058/T03/astra-r1.md`、`astra-r2.md`、`drawings/DRW-0058.md` 的 T03 段与机器块、`prd/PRD-0001.md` 的 REQ-202/AC-228、`src/codist/cross_dispatch_prior.py`、`submit.py`、`dispatch.py`、`review_lenses.py`（前报消费处）、`supervisor_wake.py`（受理落账路径）。

## 已知事实

- T03 写集：`cross_dispatch_prior.py`、`dispatch.py`、`submit.py`、`tests/test_m10_cross_dispatch.py`；图纸明确把 `review.py` CLI 的 `--prior-review` 接线顺延给“同里程碑后续接线图”，并禁止碰 `review*.py`/`supervisor_*.py`。
- 但 T03 的 AC-228/c1 要求：新派发**可用**同任务最近一份已落盘报告作 delta 前报，工具判定最近报告且不改报告内容。
- R2 复核指出：① 绑定文件可由有写权限者事后补造；常驻督导真实启动路径根本不调用持久化选择器；② “已进账/已有报告不得补写”在并发下不成立（快照后入账仍可写、双写者覆盖、同进程临时名冲突）；③ `accept_code` 返回后到 `task.accepted` 落账前，前报仍可被替换或新轮次插入；两个真实落账入口（`supervisor_wake`、`supervisor`）都不消费复核结果。
- R1/R2 还留 3 条 P2：无 `drawing.validated` 的兼容路径上适用契约受工作树影响；失败派发（timeout/非零退出）仍可贡献前报；ID 长度上限与正式派发规则不一致。

## 必须回答

1. **AC-228/c1 是否能在 T03 现有写集内被真正证明？** 若不能，缺的最小接线是什么（`review.py` 消费前报？`supervisor_wake`/`supervisor` 落账边界消费绑定？两者都要？），分别落在哪个文件、是否与并行图（DRW-0056 的 `review*.py`、DRW-0059 的 `supervisor_*.py`）冲突。
2. **给出两条可选路径并比较副作用**：
   - A：扩 T03 写集/加依赖任务，把消费端接线纳入 T03，AC-228/c1 本轮真正关闭；
   - B：T03 只交付“选择器 + 连续性 + 受理边界绑定”，把 c1 的端到端证明移到新增任务（如 T05，依赖 0056/0059 落地后接线），并在图纸里明确 AC-228/c1 的归属与验收证据。
   说明哪条符合“不收窄范围、不豁免 P2、四禁区”，哪条会导致 M10B 收口时 AC-228 无证据。
3. **绑定不可伪造/原子性**的最小正确做法（在 A 或 B 下）：绑定应写在哪里才算“派发输入”（例如纳入 `prompt_sha256` 钉住的运行输入、或 `dispatch.requested` 的 payload 是否允许扩字段而不改事件形状）、如何在账本临界区内登记、发布用什么原子操作、报告发布与受理如何共享版本检查。
4. **落账竞态**：`accept_code` 与 `supervisor_wake`/`supervisor` 追加事件之间，最小改动是什么（把预期前报/轮次带入两个追加入口并在锁内复核？报告发布也进同一锁？），落在哪些文件。
5. **3 条 P2 的最小修法**：注册图纸 pin 解析（而非工作树）决定适用契约；失败派发的前报资格统一“提交成功谓词”；ID 校验复用正式规则。
6. **结论形式**：推荐 A 或 B；给出可执行的验收判据（哪些测试、哪些真实入口）、需要 amend 图纸的精确内容（若需要）、以及 T03 当前代码可保留/必须改的部分。

## 输出

`verdict: A | B | other`，然后逐条回答；不要写完整代码，给函数级最小改动点与风险。
