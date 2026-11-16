本目录证据说明（R1-RETRO）：
- 00-mixed-baseline-unittest.out：02:20 启动的全量套件，运行中 review_debt.py 被本轮编辑、docs/PROGRESS.md 也被重生成，属于混合现场，**不作为验收依据**；仅保留。
- 09-post-change-full.out：代码与派生文件定稿后的干净全量套件（3004 tests / 1 failure，唯一失败是既有 run/*.json 触发的 portability 检查，见 report.md §6）。
- 05-hash-proof.txt：督导修正 REVIEW-DEBT 两条 hash 之前的现场。
- 07/08：在 %TEMP% 副本里只改那两条 hash 后的模拟结果（check exit 0、3 条 superseded）。
