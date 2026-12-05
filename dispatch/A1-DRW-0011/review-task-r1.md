# DRW-0011 rev2 自评审（r1，只读）

你是独立评审者，只读。**不要跑测试套件**（`py -m unittest discover -s tests -t .` 会跑很久并写临时副本），
也不要修改任何文件。只读下面列出的文件与命令输出，按四问给结论。

## 被评对象

- `drawings/DRW-0011.md`：`codist/drawing@7`、`revision=2`、
  `drawing_hash=1d8be3febe3028f1c5b5bad4a078db2379a11117cd9716470ca3c7f3d9cc2972`、
  文件 sha256=`41d794626245ca659cd4fdc0dd0912ed2ccfc16f39188d2a7c7459e3d545170f`、`48542` 字节。
- 上一版是 rev1（`@6`，`reviews/DRW-0011.rev1.review.json` 判 fail：P1×2 / P2×3，findings F-01…F-05）。
- 解冻授权：`operator.override` 账本 seq267，
  `operator@2026-11-18T02:50+08:00:A1-continue-DRW-0011#milestone-override`，
  `scope={drawing_id:"DRW-0011", revision:2}`。注册不归本 worker。
- 上游 pin：PRD `PRD-0001` rev33 `133accf1…c29a5`；ARCH `ARCH-0001` rev19 `9377c816…cef2d`。

## 评审四问（逐条给结论 + 证据）

1. **5 条 findings 是否真修**（不是改措辞绕门）：
   - F-01：13 条 wiring 的 `negative` 逐条有 `error_code`，内部边写成行为负例
     （死路/闭集外码/已收口再派工/重复 note/闭集外 max_bytes）；`negative_case` 写清
     「断开哪条边 → 哪个拒绝码」；W-08/W-09 复用同一命令时标了 `shared-by-design` 并给理由。
   - F-02：T02 是否有真实的闭集外码 CLI 反例步骤（C-03），并同时进 `expected` 与
     `done_when.evidence`。
   - F-03：T04 的 `must_not` 是否把「worker post 不进督导本轮 poll 队列」与
     「督导 poll 5 秒内独立接手」拆成两条可区分约束，AC-15 的人工断言是否同口径。
   - F-04：`layers.service.may_depend_on` 是否只留 `domain`、`must_not_depend_on` 是否含
     `io`，13 条边有无 service→io。
   - F-05：`原子 rename` 是否全部改成与实现一致的 `os.link`（D-01/D-03/X-01/
     concurrency/module responsibility）。
2. **`@7` 迁移是否只动该动的**：17 步的 `do`/`intent`/`expect`、8 个交付物的
   `produces`/`infrastructure`、2 个既有夹具的覆盖、13 条 wiring `error_code`、
   PRD/ARCH 重钉。有没有删交付物/断言/AC/步骤/wiring 边、改判定口径或无关文件？
3. **证据能否复跑**：`dispatch/DRW-0011/dry-run.md` 的 `## rev2 干跑`（17 步逐条
   cmd/exit/输出摘要 + 13 条 wiring 负例实测 + G-1…G-8 逐条处置）；
   `dispatch/A1-DRW-0011/run/dryrun.json`、`run/dryrun/*.out`、`run/negatives.json`、
   `run/negatives/*.out`、`run/neg/*`。命令与退出码是否与图纸里的 C-xx 对得上？
   W-08/W-09 的夹具是否真的只留一条 `drawing.closed`、成对事件数为 0？
4. **有没有顺手改别的**：本 worker 只写过 `drawings/DRW-0011.md`、
   `dispatch/DRW-0011/dry-run.md`、`dispatch/A1-DRW-0011/**`、
   `reviews/DRW-0011.rev2.review.json`（后者在评审后落盘）。`src/`、`prd/`、`arch/`、
   `ledger/`、其它图纸、债务 JSON、`docs/PROGRESS.md` 一律未改。请只读核对。

## 已知事实（不要当 finding，除非你证明它写错了）

- **flow/note 的拒绝码没有进 `code_registry.KNOWN_REJECT_CODES`**：
  `E_FLOW_DEAD_END`/`E_BLOCK_CODE_INVALID` 在 `src/codist/flow_model.py` 里真实存在，
  但 `code_registry` 只并 drawing/prd/ledger/closure 等码表；`note.py` 只有
  `NoteError(kind)` 分类面、没有任何 E_* 码。@7 的 `negative.error_code` 只能写已登记码，
  所以 W-02/03/05/06/11/13 的行为命令断言真码、`error_code` 取已登记同义码
  （`E_USAGE`/`E_ID_DUPLICATE`/`E_FIELD_OUT_OF_RANGE`），每条 `negative_case` 写明真码与
  命令实际拒绝文本。把 flow/note 码表并入 `code_registry` 要改 `src/codist/*`，
  **不在本轮写权内**；这是登记项，不是本图纸能单方面补的。
- **M3 已收口、实现已存在**：17 步都是当前可复跑的验收命令（intent=green），
  没有把历史红灯伪装成现在的红灯；红/绿过程见 rev1 的施工收据，不在本图重演。
- 全量套件由督导在注册门后跑；本 worker 的自检输出在 `dispatch/A1-DRW-0011/run/`。

## 输出格式

```
结论: pass | pass-with-notes | fail
P0: ...（没有写「无」）
P1: ...
P2: ...
P3/notes: ...
```

每条 finding 写：**位置（文件:行 或 JSON 指针）、问题、为什么是问题、具体改法**。
不要泛泛而谈；只报你能用手上的文件/命令证明的事。评审者不跑套件、不改文件。
