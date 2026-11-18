# C3B：复评 DRW-0014 rev2（独立只读评审，adversarial）

你是独立评审者，走 codex 通道，**只读**。仓库根 `F:\codist`。不跑测试套件、不写任何文件（除了你的输出），
不用 Git 写命令（`git show`/`git diff` 只读可以）。

## 背景

`DRW-0014` rev2（`codist/drawing@7`，M4）已注册（账本 **seq274**，`drawing_hash=fa9746bd…`）。
它的评审记录 `reviews/DRW-0014.rev2.review.json` 只有**一轮**、`codex-r1.md` 全文 48 字节
（`conclusion: pass / 0 findings`）。这是 A① 十二张里评审最薄的一张，现在要**复评**：
按同一份判据重新审一遍，看它是否真的够格 `pass`。

## 评审对象

| 对象 | 位置 |
|---|---|
| 图纸（rev2，已注册） | `drawings/DRW-0014.md`（`sha256=55e29785…`，124242 B） |
| 上一版（用于 diff 判「有没有删/弱化」） | `dispatch/A1-DRW-0014/DRW-0014.rev1.md`（rev1 快照，95180 B） |
| 补审 findings（rev1 的 4 条） | `reviews/DRW-0014.rev1.review.json` |
| 现有 thin 记录 | `reviews/DRW-0014.rev2.review.json`、`dispatch/A1-DRW-0014/codex-r1.md` |
| 施工回执 | `dispatch/A1-DRW-0014/receipt.md`、`report.md`、`run/` |
| 干跑 | `dispatch/DRW-0014/dry-run.md` |
| 上游 | `prd/PRD-0001.md`（rev33）、`arch/ARCH-0001.md`（rev19）、账本 `ledger/current.jsonl` |
| 相关源码 | `src/codist/{drawing,declarations,ownership,ledger_core,closure,dispatch,drawing_artifact}.py` |

## 要判什么（逐条给结论，不要只说「没发现问题」）

1. **4 条补审 findings 是否真修**（逐条）：
   - F1「回滚缺影响面记录的拒绝判据没有兑现」：现在是不是有**可判的**判据？在哪一步/哪条断言上？
   - F2「四类制品矩阵只覆盖两类」：现在覆盖的是哪几类？「三档×四通道×两个 hold」是否真的覆盖了
     原 finding 指出的那两类缺失？
   - F3「派工与收口的接线方向不符实际调用」：W-25/W-26、EP-14/EP-15 与**真实代码里的调用方向**对不对得上？
     拿 `src/codist/dispatch.py`、`src/codist/closure.py` 的入口与被调函数核对。
   - F4「固定版本断言绑定了随工作区变化的正文」：现在绑的是不是不可变对象（arch 快照 / 账本事件），
     而不是工作区文件正文？
2. **`ledger#main` 双属主**：T08 的声明是否真移除、T07 是否是真实现方？
   `DRW-0001` T01 与 `DRW-0014` T07 现在还会不会撞（`E_OWNER_DUPLICATE`）？给出你的独立核验方式。
3. **有没有删/弱化**：拿 rev1 快照与 rev2 逐任务对照——命令、断言、交付物、`must_not`、`scope`、
   `traces` 有没有被删或变弱（@7 迁移本身允许补三件套与索引，不允许删判据）。
4. **@7 迁移质量**：44 个步骤是否每个都有 `do`/`intent`/`expect` 且红灯步骤的 `expect` 点名断言；
   41 条 wiring 的 `negative.error_code` 是不是**真实登记**的码（对照 `src/codist/code_registry.py`）；
   12 组 `W_WIRING_NEGATIVE_REUSED` 的复用是否都给了 `shared-by-design` 或可区分输入。
5. **绑定性**：`confirmation.drawing_hash` 与重算值、`confirmation.at` 与干跑记录 mtime 的先后、
   `pins` 与账本 seq 是否一致。
6. **新问题**：任何 P0/P1/P2。

## 输出

写到 `dispatch/C3B/review-r1.md`，格式：

```
CONCLUSION: pass | pass-with-notes | fail
FINDINGS: N
| severity | id | path:line | 证据 | 为什么 | 怎么修 |
（每条 finding 一行；没有就写 FINDINGS: 0）
NOTES:
- 非阻断说明（比如「某处是按顺序声明、无法造消费关系，可接受」）
```

严重度口径：P0 = 会让已注册内容错/不可复现；P1 = 判据假绿/假红或与真实调用不符；
P2 = 描述漂移、证据映射错位、可维护性问题；P3 = 文字与编号类瑕疵。
**「我没发现」不是结论**：每条判据都要写出你核了什么、怎么核的。

## 禁止

- 不改任何文件（除 `dispatch/C3B/**`）、不写 Git、不跑 `unittest`/`pytest`（会挂）、
  不运行 `codist` 的写盘子命令（`--stage full`、`register`、`confirm`、`plan --write` 一律禁止；
  `check --stage list`、`review check`、`ledger verify --full` 这类只读可以跑）。
- 不用 `--dangerously-bypass-approvals-and-sandbox`。

## 怎么跑

评审由督导发起（你自己的 worker 环境起不了嵌套 codex）。你按上面 prompt 直接作答即可。
