`propose(repair)`：T04 专项已跑通，但正式发布和放行链还未接齐，不能验收。独立评审已落盘：**0 P0 / 7 P1 / 4 P2**，见 `dispatch/DRW-0024/T04/review-r1.json:1`。按规矩停手，未填写 `report.md`，未写 Git 或账本。

**卡点与申请**
- `review run` 仍把 Markdown 写进 `reviews/`；`submit.accept_code` 仍绕过新码表和作答、前报重验。请授权修改 `src/codist/submit.py:160` 及对应离线测试，把正式 JSON 发布、校验和放行接到同一条链上。
- 请授权修正 `tests/test_review_lenses.py:108` 的闭集外测试码，并把 `tests/fixtures/arch-history-45.json:58` 所钉的旧 `RV-0007` 原字节另存为回放夹具。保留旧判定，不回滚 AC-23 的非空正例。

**已核实证据**
- C-01 真红：退出 `1`，真实 CLI 首码 `E_FIELD_MISSING`（缺 `--type`）。C-02 至 C-07 均退出 `0`；裁定二指定的 85 项回归全绿。
- AC-23：`py -X utf8 -m codist.review check reviews/RV-0007 --blast` 不带 `--type`，输出 `review check: type=code root=. records=ok`。同一束移除 break 覆盖后退出 `2`，首码 `E_REVIEW_BLAST_UNREPORTED`。
- AC-24：代码闭集外码被拒；非代码沿用原规则；rev34 原文件与 `HEAD` 逐字节一致，`P2-JOINT-AC` 原判仍为 `pass`。
- AC-25：正例两次 stdout SHA-256 均为 `849be324e40a2ae6fabdd7f072433c9029e1c5ae289ee075144e8c08f89d7a00`；负例双跑输出也逐字节一致，且未生成产物。
- 束、作答及前报重验移入 `src/codist/review_report.py:73`。`review_schema.py` 一行未改（976 行）；`review.py` 2100 行，`review_report.py` 181 行，`codes.py` 净增 30 行。`arch check` 退出 `0`，无 `E_ARCH_RATCHET*`。

STATUS: propose