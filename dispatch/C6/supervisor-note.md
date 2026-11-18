# 督导注记（C6）：为什么把 `arch/ARCH-0001.md` 还原了

C6 worker 在 `arch/ARCH-0001.md` 里改了 `gaps[G-ARCH-LAYER-SCAN]` 的措辞（「已接线，存量违反见
`arch/layers-allowlist.json`」）。**这一步越界了**，理由不是文字好坏，而是契约：

- `ARCH-0001` rev20 已于账本 **seq283** 注册，`arch/ARCH-0001.rev20.md` 是那次注册的**不可变快照**；
  `arch/ARCH-0001.md` 是工作稿，它的机器块内容哈希必须等于注册事件的 `arch_hash`。
- 一改工作稿的机器块，`drawing_arch_pin` 对「钉 rev20 的图纸」就会算出 `E_ARCH_PIN_HASH`（正文被改过），
  `test_m6_review.ReviewInput.test_c4` 这类「当前正文 == 已注册内容哈希」的断言也会红。

处置（督导执行）：

1. `arch/ARCH-0001.md` 已按 `arch/ARCH-0001.rev20.md` **逐字节还原**；
   `python -m codist.arch check arch/ARCH-0001.md` = 0，`tests.test_m6_review.ReviewInput.test_c4` OK。
2. C6 的**门与基线**（`src/codist/arch_layers.py` 的 `check_imports` / `scan_imports`、
   `arch/layers-allowlist.json` 49 条、`arch_register.py` 接线、4 个新码）与 ARCH 正文无关，功能有效；
   本轮提交只含这些。
3. `G-ARCH-LAYER-SCAN` 的措辞更新（从「只拦自报」改成「已接线 + 49 条存量基线」）随 **ARCH rev21** 一起做：
   PRD rev34 重钉本来就要出 rev21，届时不只改这一条，还要把「层扫描门 + 基线文件」写进正文与
   `gaps` 的收敛口径。已记入 `docs/TODO.md`。
