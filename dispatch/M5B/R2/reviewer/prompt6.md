# 评审任务：DRW-0017 / M5B R2（第 6 轮，验 RV-16 与回归）

独立评审（codex `gpt-6-astra`, reasoning high）。只读，只写
`reviews/DRW-0017.rev1.review.r6.json` 与 `reviews/DRW-0017.rev1.review.r6.md`。
不要改代码/测试/图纸/账本/文档/receipt。

前情：r5 结论 fail，0 p0 / 1 p1 / 0 p2。RV-15（父目录段绕过）已 fixed；新增 RV-16
（目录链接指向 `src/`、末端文件尚不存在且被 created 覆盖时被放行）。r1–r5 的
RV-03…RV-15 均已 fixed，不再重开。修复见收据 `dispatch/M5B/R2/T01/receipt.md` §2.8。

## 必验：RV-16

1. 构造 `tests/alias` 目录链接/junction 指向 `src/codist`，ref=`tests/alias/test_future.py`
   （目标不存在），`created` 覆盖该 ref。真实 `drawing.check_file(stage='full')` 与直接
   `check_deliverable_index(version=7)` 都必须 `E_DELIVERABLE_INDEX`，path 指到
   `/tasks/<i>/deliverables/<j>/produces/<k>/ref`。
2. 同一链接下目标文件真实存在时，也必须拒（解析后不在 tests/）。
3. 正例不能被误伤：普通 `tests/` 下 created 覆盖尚不存在文件 → 通过；真实文件+真实方法
   → 通过；dotted `tests.test_demo` → 通过。
4. 若你发现**同一归宿校验边界**还有可复现的新绕过（例如符号链接文件、`tests` 大小写、
   尾随点/空格等 Windows 规范化差异），照常开新 finding（p0/p1/p2，p2 给 owner/到期）；
   没有就明确写“未发现新的归宿绕过”。

## 回归确认（不重开旧账）

- 全量 `py -m unittest` 应为 2470 条、OK、exit 0；`py -m unittest tests.test_m5b_checks`
  为 50 条。
- `py -m codist.drawing check --stage full drawings/DRW-0017.md` 0 block；
  `py -m codist.arch check arch/ARCH-0001.md` 0 block。
- 本轮只新增一条 RV-16 测试与一个 helper 的 import（os/subprocess），没有删用例、
  没有放宽断言、没有新增 portability 豁免。`docs/PORTABILITY-EXEMPTIONS.json` 字节不变。

## 输出

`r6.json` 形状同 r5（`previous` = r5，`dispositions` 含 RV-16），`artifact.hash` 仍
`fb9ca2444421746df4b1ebfe6677b6779ffac50aee652dd12acbcd83dcf6af9c`。
`conclusion`：p0/p1 为 0 才 pass；p2 必须给 owner 与到期。
`r6.md` 结论先行。若通过，在 md 末尾写一句“可进入 M5B 收口”。

## 注意

- 不要在评审 JSON/MD 里写反斜杠转义串（会被 portability 扫描器误判成 UNC）。
  引用路径一律用普通斜杠。
- 不要新增跑 `git` 写命令；不要 commit。
