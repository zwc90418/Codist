# DRW-0008 rev5 增量复评（P1/P2 修订后）

你上一轮（`dispatch/A2-DRW-0008/review-r4.md`）给的是 P1=1 / P2=1，结论"不可以注册"。督导向 worker 下发了
`dispatch/A2-DRW-0008/prompt-r4.md` 并要求补齐。现在做**增量复评**：只判这两条是否关闭、修订有没有引入新问题。

只读；不许改文件、不许注册、不许跑全量套件。

## 要核的三处

1. **P1（缺收据）**：`drawings/DRW-0008.md` 的 T01 `done_when.receipts["C-02"]` 与 T03
   `done_when.receipts["C-01"]` 现在都指向 `dispatch/A2-DRW-0008/run/11-r3-register.out:1`；
   该行末段是否逐字等于 `python -m unittest tests.test_arch_register`；该文件末行是否为 `[exit 0; expected 0]`，
   且确实跑的是整模块（11 项）而不是单方法。两条 `done_when.fail` 里那句"尚未产生收据"是否已删除。
2. **P2（shape 措辞）**：T05/D-01 的 `shape` 是否已把上下文注入标成 `G-3 / M3` **目标**、并写明本稿未实现、
   不能单读交付物判定注入已验。
3. **连带项**：干跑记录 rev5 段的 `drawing_hash` 前缀是否等于按当前图纸字节重算的前 8 位
   （`reviews` 记录会绑定当前 `sha256`；旧前缀 `86a7dfcd` 不应再残留）；`--stage list` 现在是否只报
   `E_PLACEHOLDER_MISSING` 一条（这一条由督导用评审记录关闭，不是缺陷）。

另外抽查：这两处改动有没有顺带改掉别的 task 的 receipts、或把 `done_when.evidence` 的条目删掉。

## 结论格式

首行：`**P0：n；P1：n；P2：n。{可以/不可以}注册为 DRW-0008 rev5。**`
然后一张小表（项 / 结论 / 实测证据），最后一行写"最小修复面：无"或具体项。
给一个可复现命令（含退出码）证明 `--stage list` 只剩占位那条。
