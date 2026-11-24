drawing_hash: 1640c8b1bd3d86f691ca8e1165b349c223bfb054fb81df2137651dc1032a3247
# 干跑结论：有缺口
## 缺口清单
1. [P1] T02 的验收依赖后棒：T02 要求真实 `run` 产三栏并由真实 `check` 接收，而正式 JSON 写出归 T04，T04 又等 T02；当时的 `run` 只做 `reuse/probe`，没有三栏作答的调用口。
2. [P1] 清单的生产者与首次绑定时点没接上：`begin_code_review` 用首次提交的 artifact 绑定评审请求，只改 `run` 与放行重验不能保证首次提交/请求/`--task`/`--artifact` 指向同一份清单。
3. [P1] CLI 接收与代码放行可能形成两套判定：`submit.accept_code` 直接走 `_report`/`_release_basis`，不经过 `review_record_gate` 或 `review check`。
4. [P1] AC-23 当时跑不通且夹具交接不可复核：两个 `RV-0007` 路径都不存在，`check` 只收 `--type`。
5. [P1] T03 的 `X-01`/`D-01` 与既有 `review_checks.py` 的职责重叠，ARCH 五条护城河没有独立判据落点。
6. [P1] `review_lenses` 的 domain 交付物声明消费 service 的 `code_bundle#CodeBundle`：层方向违法。
7. [P1] AC-24 可以只登记码表就测绿，却没保住 17 码的 block 语义（未知码之外还要验阻断语义与可执行 fix）。
8. [P2] `W-01`/`W-04`/`W-06` 与 `T01/C-03` 的"旧清单不动"表述冲突；`W-05` 与 `authority_of` 指向 `teaching_cards#TeachingCards` 但 `D-01` 未声明 `produces`。
## 处置
| 编号 | 处置 |
|---|---|
| 1 | 已闭环：T02 交付 `review_lenses` 的三栏结构化作答与一次 `execute`（提交 `c8e5558`），T04 交付正式 `@2` JSON 写出与 `check` 接收（提交 `34af6eb`）；由 `tests.test_review_lenses`（6 例）与 `tests.test_review_report`（7 例）实跑。 |
| 2 | 已闭环：T01 引入 `code_bundle` 清单与 `review run`/`accept_code` 共用的束内字节重验（`e9e0d1f`），T04 让 `submit.accept_code` 与 `review check` 共用同一条报告验证链。 |
| 3 | 已闭环：`review_record_gate` 与正式 JSON 同链（T03 `ec9a6b7`、T04 `34af6eb`）；`tests.test_submit_review_report` 14 例覆盖提交点前后与放行对照。 |
| 4 | 已闭环：AC-23 正例落成 `reviews/RV-0007.json`（束 694 字节），夹具随 `dispatch/DRW-9997/T01/**` 入库；`check reviews/RV-0007 --blast` 不带 `--type` 退出 0。 |
| 5 | 已闭环：T03 新建 `arch_rubric`（五条护城河纯判据 + 历史回放），`review_rubric` 净减 33 行；`tests.test_arch_rubric` 6 例。 |
| 6 | 已闭环：假消费边删除，`code_bundle#CodeBundle` 改挂 `EP-02.consumes`；F04 上线后 `deliverables.consumes` 也查层方向，rev2 快照零 `E_LAYER_VIOLATION`。 |
| 7 | 已闭环：17 个 block 码保留阻断语义与可执行 `fix`，闭集外码一律 `E_REVIEW_CODE_UNKNOWN`（T04 `34af6eb`，`tests.test_review_report` 覆盖）。 |
| 8 | 已闭环：`W-01`/`W-04`/`W-06` 与 `C-03` 的表述已对齐"旧清单不动、只改受审字节"；`teaching_cards` 的 `produces` 与 `authority_of` 在 `D-01` 里已声明，`W-05` 与之同符号。 |
## 我确认没问题的点（原干跑摘要）
- 10 条 AC、26 个验收命令与 PRD 逐字一致，退出码均为 0，各有唯一正确的 `expected.run` 绑定。
- `depends_on` 无环；T03/T05 对 T01 只作排程依赖。
- 17/12 个码名与 `reqdiscuss/codist/REVIEW.draft.md` §5 逐项相同；47 份 `@2` JSON 中剔除图纸点名的两份后为 45 份历史回放。
