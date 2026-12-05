# DRW-0013 T07 独立 PRD 评审绑定收据

- **性质**：T07 交付物 D-04 的落点；独立 PRD 评审的**绑定收据**，与候选图纸的 codex 复审（`dispatch/M3/B1c*/codex*.md`）分开存放。
- **被评审对象**：`PRD-0001` **rev17**，`prd_hash = fbf195483a3acf31a07f2e26c83204926a7fa480eea503932d7ba02649b1c447`。
- **本轮图纸 pin**：`PRD-0001` **rev33**，`prd_hash = 133accf162259510c299b9aa6e9f53af3bc6e1b913310a0cb1197e83be9c29a5`；`ARCH-0001` rev19。
- **独立评审原始记录**：`reviews/PRD-0001.rev17.review.json`（`codist/prd-review@1`，136845 字节，sha256 `22ebc2d0d442e4217be151d616189bd6fda7016fe2e12ec7a3ecc56b9172b020`）；人类可读投影 `reviews/PRD-0001.rev17.review.md`。
- **评审者与独立性**：`reviewer = {by: "codex", read_prd: false, read_first_extraction: false}`；记录声明 `blind_extraction.independence_declared = true`。这是 REQ-81 要求的“未读 PRD、未读首次抽取”的独立复核声明。

## 1 绑定关系与适用范围

1. 独立评审记录绑定的是 **rev17** 的字节（`artifact{kind:"prd", id:"PRD-0001", rev:17, hash:fbf19548…}`），不是 rev33。
2. 本轮图纸 pin 是 rev33；rev17→rev33 的机器块在 requirements/acceptance 上有增长（90 REQ / 109 AC → 152 REQ / 178 AC，rev18+ 补的是 M4/M5 需求）。**本图 scope 的 8 REQ / 8 AC 在 rev17 与 rev33 上逐字相同**（`dispatch/A1-DRW-0013/tools/check_scope_prd.py` 实跑：8/8 REQ、8/8 AC 全为 `same`；输出见 `dispatch/A1-DRW-0013/run/prd-scope-equality.out`）。
3. 因此本收据只声称：**本图 scope 内的 8 条 REQ/8 条 AC** 的独立评审结论适用于 rev33；rev18+ 新增、且不在本图 scope 的 REQ 不由本收据声称已评审。没有把 rev17 的 90 REQ 结论冒充 rev33 的 152 REQ 结论。

## 2 四段逐条结论（转录自 `reviews/PRD-0001.rev17.review.json`）

### 2.1 原子性（`atomicity.candidates`，共 86 条，全部 `split`）

| REQ | 结论 | 机器信号 |
|---|---|---|
| REQ-63 | split | compound_sentence |
| REQ-66 | split | compound_sentence |
| REQ-68 | split | compound_sentence |
| REQ-78 | split | compound_sentence |
| REQ-79 | split | compound_sentence |
| REQ-80 | split | compound_sentence |
| REQ-81 | split | compound_sentence |
| REQ-89 | split | compound_sentence |

结论逐条带 owner/due 与正文义务；本收据只转录结论，不改写语义判断。

### 2.2 架构承载（`architecture.verdicts`，共 90 条，每条 `rules[]` 非空）

| REQ | 结论 | rules |
|---|---|---|
| REQ-63 | fit | R6, R16 |
| REQ-66 | fit | R3, R4 |
| REQ-68 | fit | R3, R4 |
| REQ-78 | fit | R3, R4 |
| REQ-79 | fit | R6, R1 |
| REQ-80 | fit | R7, R13 |
| REQ-81 | fit | R3, R4 |
| REQ-89 | fit | R18, R10 |

### 2.3 中间能力（`capabilities`，共 3 条，均 `infrastructure`）

| 能力 | 归宿 | producer | owner / reason |
|---|---|---|---|
| `codist.dispatch` | infrastructure | `DRW-0011/T03` | supervisor / 由已注册图纸 DRW-0011 的 produces[] 登记 |
| `codist.flow_model` | infrastructure | `DRW-0011/T01` | supervisor / 同上 |
| `codist.note` | infrastructure | `DRW-0011/T04` | supervisor / 同上 |

生产者由已注册图纸的 `produces[]` 派生，不是拿记录自己的 `capabilities[]` 自证。

### 2.4 独立抽取（`blind_extraction`）

- `at = 2026-11-03T00:00:00Z`（早于 rev17 注册；本图按“该 PRD 版本已被已注册图钉住”核对历史覆盖）。
- `independence_declared = true`；`reviewer.read_prd = false`、`reviewer.read_first_extraction = false`。
- `diff` 两条，处置均不在待定闭集之外：
  - `codist/2026-11-01-m2-executability#07`：`misread` → `fixed`（把“有差距也退 0”按 REQ-68 改成 0 报告 / 2 输入坏 / 3 用法）。
  - `codist/2026-11-02-prd-validation#09`：`missed` → `merged`（第二次抽取漏了独立抽取复核，复核后并入 REQ-81/AC-100）。
- `extractions{first, second}` 与 `diff` 方向一致；差异复算由 `codist.prd_duplicates.extraction_diff` 负责，报告里 `review.extraction_diff` 可见。

## 3 结论与计数口径

- 四段结论齐全，记录形状通过：`py -m unittest tests.test_review_record` 的 `ReviewRecordShapeTest` 在真实根 + 真实记录上 0 finding（M3 收据 §3；本轮复核命令见 `dispatch/DRW-0013/T07/receipt.md` §3）。
- **P0/P1/P2 计数**：`codist/prd-review@1` 记录不携带 `findings`/`P0..P3` 字段，本收据不伪造计数；可复核的结论是上表四段与原始 JSON。候选图纸的 P0/P1/P2 复审在 `dispatch/M3/B1c-fix/`，与本文件的对象不同。
- **X-07 的独立 PRD 评审项**：由本文件 + `reviews/PRD-0001.rev17.review.json` 满足；本文件不替代图纸自身的 `drawing check`、`review check` 或全量测试。

## 4 只读与边界

- 本文件只转录与绑定，不改 PRD、不改评审记录、不写账本。
- 记录哈希由 `sha256(reviews/PRD-0001.rev17.review.json)` 重算；若原始记录被改，本收据的哈希对不上，绑定失效。
