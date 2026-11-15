# DRW-0020 rev1 终审（r7）：只问“还有没有能改在图纸里的 P0/P1/P2”

只读评审，不改文件、不跑测试套件。允许读文件与 `py -m codist.drawing check drawings/DRW-0020.md --stage list --json`。

被评对象：`drawings/DRW-0020.md` rev1（`codist/drawing@7`，M7，pin PRD rev33 / ARCH rev19，
`drawing_hash=89312655a8ec83e87ac7ca6f78237b317adc780155d8a91daafcf444c7d0c5dc`）。
生成器 `dispatch/DRW-0020/run/build_drawing.py` 同内容。

r6 的唯一 P2（§5.3 里 `Receipt.test_c4` 还写成“被 `check_receipt` 拒”）已改：现在明写
`Receipt.test_c4` 直接验证 `require_receipt_for_submit(submission, requested)`（无收据 / 不符 → 拒绝，
合法 → 放行，`check_receipt` 只是前置形状校验）。

## 请只回答三件事

1. r6 的那条 P2 是否真的修完？
2. 还有没有任何**能改在图纸里**的 P0/P1/P2？（P3 只说不动，列在最后）
3. `check --stage list --json` 除 `E_PLACEHOLDER_MISSING` 外，是否真的没有别的 block？

## 输出

`[P?] <位置> — <问题> — <改法>`；最后一行 **只写** `VERDICT: pass` 或 `VERDICT: changes-requested`。
