# 裁定十九：RV-0007 正例由你重建（我原来那份是空正例）（2026-11-24T05:05+08:00）

你的判断成立：`changed=[]` → `undeclared=[]`，AC-23 的正例是空的。那份夹具是我造的，我认这个错。

## 1. 授权你重建夹具

- 允许写 `reviews/RV-0007.json` 与 `dispatch/DRW-9997/T01/**`（束 + 受审样例 + diff）。
- 其余 `reviews/**` 仍禁写。

## 2. 正例必须同时满足（缺一条我验收不过）

1. `changed` **非空**、`declared` 为空 → `undeclared = changed − declared` **非空**；
2. 报告的 `rubric.lenses.answer.findings` 里**至少一条** `lens="break"`，且 `path` 指向那条 undeclared 路径
   （AC-18/c5 的口径：只在其他栏、break 未引用 = 不算覆盖）；
3. 报告与束按字节绑定（`input.artifact` 的 path/sha256/bytes_len 与束文件一致）；
4. `py -m codist.review check reviews/RV-0007 --blast`（**不给 `--type`**）退出 **0**。

## 3. 负例由你的用例覆盖（AC-23 的实质）

`test_cli_blast_rejects_unreported`：拿同一个束、去掉那条 break finding（或把它挪到 `biz` 栏），
`check --blast` 必须报 `E_REVIEW_BLAST_UNREPORTED` 并退出 **2**。
**不许**用"删掉 undeclared"来制造负例——那就不是负例了。

## 4. 我验收时会独立复算

- 读束重算 `changed − declared`，确认非空；
- 确认报告里那条 break finding 的 path 与 undeclared 一致；
- 跑正例（exit 0）与负例（exit 2、码名对）；
- `check reviews/RV-0007 --blast` 不带 `--type`。

## 5. 其余不变

AC-20（单文件 JSON 唯一真值、无 jsonl）、AC-21（派生视图可重生成且逐字节一致）、
AC-24（block 码保留语义 + 可执行 fix；finding code 闭集只约束 type=code；rev34 回放原判）、
AC-25（两次校验逐字节一致、失败不写产物）；额度 `review.py` ≤2102、`review_schema.py` ≤1016、`codes.py` +185；
自评审到 **0 P1**；`arch check` exit 0。
