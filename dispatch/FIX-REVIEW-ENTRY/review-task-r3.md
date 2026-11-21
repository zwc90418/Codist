你是 FIX-REVIEW-ENTRY r3 的独立只读复审。只读、不改文件、不写账本、不跑测试；
输出由 `codex -o` 保存。

## 只复审 r2 的 P2

r2 判 P2：`run/06-dry-run-r2.out`、`run/07-bare-codex-r2.out` 含用户目录/工作区绝对路径，
不应入库。已做：
- `run/03`、`06`、`07` 的绝对路径替换为 `<repo>` / `<codex.cmd>` / `<python312>` / `<user>`；
- 新增 `dispatch/FIX-REVIEW-ENTRY/SANITIZED.md` 说明替换表；
- `receipt-r2.md` 第 2 条改为脱敏后的 `<codex.cmd>`，并注明原始输出未入库。

## 对象

`dispatch/FIX-REVIEW-ENTRY/run/03-dry-run.out`、`06-dry-run-r2.out`、`07-bare-codex-r2.out`、
`SANITIZED.md`、`receipt-r2.md`；`scripts/review_sandbox.py` 与 `tests/test_review_sandbox.py`
不应再改。

## 必须回答

1. 三份日志是否已无 `C:\` / `F:\` / `E:\` 本机绝对路径；替换是否只影响路径文本，
   没有改 argv 顺序、退出码或 `[WinError 2]` 事实。
2. `06` 是否仍是合法 JSON、14 项、首项 `<codex.cmd>`、末项 `-`；`07` 是否仍保留
   `FileNotFoundError: [WinError 2]`。
3. `SANITIZED.md` 的替换表与三份日志是否一致；`receipt-r2.md` 是否不再声称日志里有
   “绝对路径”。
4. 是否还有 P0/P1/P2；P3 可只记录。
5. 明确说明没有跑测试、没有改文件。
6. 最后一句：是否建议督导提交。
