# DRW-0024 第二次干跑处置（督导，2026-11-23T22:45+08:00）

> 干跑原文：`dispatch/DRW-0024/dry-run.md`（rev1，hash `12f63043…`）。结论：仍有 5 条 P1、3 条 P2。
> 前一轮 7 条 P1 已按 `dry-run-disposition.md` 修完；这一轮的 5 条是更深一层的**接线真相**。继续改，不注册。

| # | 干跑意见 | 处置（rev1 第三稿） |
|---|---|---|
| P1-1 | AC-23 夹具没成为前置 | 图纸不编码夹具（是运行物）；我在 `T04.prerequisite` 写一条可读前置：`fixture(reviews/RV-0007, reviews/RV-0007.bundle.json)`；散文 §5 写明"夹具未就绪不派 T04"，并在派 T04 前把两份夹具提交入库、核验正例确非空 `undeclared` 且被 break finding 覆盖 |
| P1-2 | AC-23 关键负例没有可执行绑定 | T04 增一步 `C-07`（green，退出 `2`）：临时根里保持其余字段有效、只移除覆盖越界路径的 finding → 真实 `check --blast` 非零且首码 `E_REVIEW_BLAST_UNREPORTED`；`X-03` 的 assert 同时要求"正例 C-04 退出 0 + 负例 C-07 退出 2 且报该码"（一条 case 一个 expected 不变，断言里写全两侧） |
| P1-3 | T01 没接真实验收路径（`submit.accept_code`） | T01 的 `modified` 增加 `src/codist/submit.py`：让 `run --type code` 与 `accept_code` 共用**同一处**束内字节重验（同一函数、同一哈希口径），`X-01` 断言"保持清单不变、只改受审代码或任务证据 → 两条路径都判 stale" |
| P1-4 | T02 三透镜没闭合到报告发布与放行 | 明确**切换点归 T04**：T04 是唯一把"正式 @2 JSON 报告"写出来的棒；T02 只产出结构化作答与判定函数，由 `review.run` 调用。`X-01` 增加"真实 `review run` 链路拒绝'引用合法 rule 但仅凭低概率假设要求加抽象层'的报告"，不是只在题面里写禁止 |
| P1-5 | T03 生产接线缺失 | T03 的 `modified` 增加 `src/codist/review_rubric.py`（接 macro/micro 题面）与 `src/codist/review_checks.py`（注册门用它判缺证据 P1）；`X-01` 增加"新 ARCH 报告省略 `lenses.arch` 必须有拒收反例"；历史回放除原字节哈希外，**钉旧校验器判定**（不能拿报告自填 `conclusion` 代替） |
| P2-1 | T01 说 T03 消费 `code_facts`，T03 说不需要 | 删掉 T01 `order_reason` 里的这句话；T03 只保留"排程依赖"表述；T02 对 bundle 的消费写到生产交付物上 |
| P2-2 | 派发前骨架不该等评审报告取 mode/stage | 骨架的 `mode` 取机器判定、`stage` 取既有派发路由；删掉不一致的 `not_consumed`；`AC-192/c2` 的红要覆盖"同一门禁修两次仍未解 / 触及越权即停手 propose"缺失 |
| P2-3 | 行数预算 | `review.py` 实测 2044/基线 2052、`review_model.py` 与 `review_schema.py` 已贴基线：T01/T02/T04 各自写清"净行数预算"（允许等量替换，新增行数需先腾出），不把存量基线当增长许可；新文件仍按 400 |

**红线不变**：AC 命令逐字不改；20 条 case 各一 expected；不新增第二份评审真值；不动 `reviews/**`（我造夹具）；不把判定写成恒真。
