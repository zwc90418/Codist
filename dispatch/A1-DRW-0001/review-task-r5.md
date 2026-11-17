# DRW-0001 rev29 评审（r5 收口，只读）

只读：可以读文件、可以跑只读单命令；不要跑测试套件；不要改任何文件。

## 只判一件事

r4（`dispatch/A1-DRW-0001/codex-r4.md`）唯一的 P2 是：评审记录 `materials` 里
`dispatch/A1-DRW-0001/review-task-r1.md` 的哈希 `020a81e8…` 与现场 `040c8ef8…` 不一致。

现在的处置：**记录已按当前字节重算全部 `materials`**（11 条，含 `drawings/DRW-0001.rev29.json`、
`review-task-r4.md`、`codex-r4.md`），请核对**每一个** materials 哈希是否都与现场一致。

## 请按督导口径判

- 注册前全量套件因未注册而红是预期，不以此判 fail。
- r4 已确认六条 findings 全部成立；F-08、R4-P3-1（T03 X-03/X-06 绑错，rev31 恢复）、
  引用视图工具缺口、ARCH 矛盾都是已登记的 owner/due 项，**不要重开成新 finding**。
- 本轮只判：materials 是否全部对齐；若还有别的 P0/P1/P2 且能在**不改冻结块/不改别的图/不改 src**
  的前提下修，请指出并给具体改法。

## 输出格式

```
结论: pass | pass-with-notes | fail
P0: ...（没有写「无」）
P1: ...
P2: ...
P3/notes: ...
```
