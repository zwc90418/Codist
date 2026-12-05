`propose(fix-only)`：T04 已完成 C-01 真红，停在 C-02。请督导确认允许 `review_schema` 保留领域层的纯 `@2` 校验，由 `review_report` 复用它并负责报告绑定、派生视图和 `--blast`。

- **C-01 → 退出 1。** `py -X utf8 -m unittest tests.test_review_report.ReviewReport.test_single_json_source_of_truth` 调用了真实 CLI；断言失败为 `2 != 0`，首码是 `E_FIELD_MISSING`，原因是现有 CLI 仍要求 `--type`。C-02 至 C-07 未验收。
- **搬迁阻塞。** `review_schema` 是 `domain`，`review_report` 是 `service`；现行架构校验器把 `review_schema → review_report` 判为越层。按派工稿把前者改成向后者转发，会违反该规则。未搬迁，`review_schema.py` 净增 0 行；现状 `arch check` 退出 0。
- **回归命令需更正。** `tests.test_review_schema` 和 `tests.test_review_checks` 在当前工作树和 `HEAD` 中均不存在，指定命令退出 1。建议改用已实跑通过的 `tests.test_m6_review.ReviewReport`、`tests.test_m6_review.ReviewInput`、`tests.test_m6_review.ReviewGates`（20 项）。
- **AC-23/24/25 与自评审。** 未重建夹具；rev34 原字节回放基线仍为 `pass`，不算 AC-24 验收；未生成 AC-25 双跑哈希。仅新增红测 `tests/test_review_report.py:23`，未写 Git、账本或 `report.md`，未发起自评审。

STATUS: propose