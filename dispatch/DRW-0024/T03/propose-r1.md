**`propose(repair)` — `DRW-0024/T03` 停在 `AC-184/c1` 的历史豁免边界，未开工。**

- **前置通过**：`codist.next` 指向 rev1 的 T03；T01/T02 均已验收。`arch check` 退出 `0`，`review_rubric.py` 和 `review_checks.py` 余量分别为 `0`、`+6`。
- **阻塞证据**：两种只读方式复核，图纸注册时是 **45 + 2** 份 `@2` 报告，当前为 **49** 份。新增项中，`reviews/ARCH-0001.rev30.review.json:1` 在 T03 激活前已注册，且没有 `rubric.lenses.arch`，不在 rev1 的回放范围内。现有注册门只接收解析后的报告，未传入可信报告路径和原字节摘要。见 `drawings/DRW-0024.md:39`、`src/codist/review_record_gate.py:158`。
- **请督导裁定**：保留原 45 份静态清单，明确 rev30 是否另列为历史例外，并指定检查入口与注册门共用的可信 `path + sha256` 来源。不能用缺栏或报告自填时间认定历史。
- **C-01…C-06 均未执行**，未搬迁代码、未生成哈希清单、未跑反例或自评审。未修改任何文件；`dispatch/DRW-0024/T03/report.md:1` 保持原样，因为派工同时将 `dispatch/**` 列为禁写，本回执仅在此提交。

STATUS: propose