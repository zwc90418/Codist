# 评审任务：DRW-0017 / M5B R2（第 5 轮，只验 RV-15）

独立评审（codex `gpt-6-astra`, reasoning high）。只读，只写
`reviews/DRW-0017.rev1.review.r5.json` 与 `reviews/DRW-0017.rev1.review.r5.md`。
不要改代码/测试/图纸/账本/文档/receipt。

前情：r4 结论 fail，0 p0 / 1 p1 / 0 p2，只剩 RV-15。r1–r4 的 RV-03…RV-14 都已 fixed，
不再重开。修复说明见收据 `dispatch/M5B/R2/T01/receipt.md` 的 §2.7（第 4 轮处置），
本轮修复指令来自督导交接口径：ref 先规范化，拒绝绝对路径/盘符/任何 `..` 段，
解析后必须真实位于 `tests/` 下且（存在时）是文件。

## 只验这一条（给 fixed / not_fixed / partially_fixed + 复现）

**RV-15**（`kind=test` 的 ref 归宿校验）

1. `tests/../src/codist/demo.py`、`tests/./../src/codist/demo.py` 这类带父目录段的 ref，
   即使文件真实存在、`created` 只覆盖 `tests/test_demo.py`，也必须
   `E_DELIVERABLE_INDEX`，path 指到 `/tasks/<i>/deliverables/<j>/produces/<k>/ref`。
2. 必须同时验证**真实** `drawing.check_file(stage='full')` 与直接
   `check_deliverable_index(version=7)`，两者结论一致。
3. 保留的正例不能被误伤：created 覆盖尚不存在的 `tests/` 文件 → 通过；
   文件存在且方法存在 → 通过；dotted `tests.test_demo` → 通过。
4. 绝对路径 / 盘符 ref 同样必须拒（若构造方便，附一条反例）。

## 顺带确认（不重开旧账）

- `py -m unittest` 全量 0 失败（本轮应为 2469 条）；`py -m unittest tests.test_m5b_checks`
  为 49 条；`drawing check --stage full drawings/DRW-0017.md` 0 block；
  `arch check arch/ARCH-0001.md` 0 block。
- 本轮只加了两条 RV-15 拒例与一个测试 helper，没有删用例、没有放宽断言、没有新豁免。
- 若发现新的 p0/p1，照常开新 finding；没有就明确写“未发现新 p0/p1”。

## 输出

`r5.json` 形状同 r4（`previous` = r4，`dispositions` 含 RV-15），`artifact.hash` 仍
`fb9ca2444421746df4b1ebfe6677b6779ffac50aee652dd12acbcd83dcf6af9c`。
`conclusion`：p0/p1 为 0 才 pass；p2 必须给 owner 与到期。
`r5.md` 结论先行。若通过，在 md 末尾写一句“可进入 M5B 收口”。

## 注意

- 不要在评审 JSON/MD 里写反斜杠转义串（会被 portability 扫描器误判成 UNC）。
  引用路径一律用普通斜杠。
- 不要新增跑 `git` 写命令；不要 commit。
