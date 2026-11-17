# DRW-0011 rev2 自评审（r2，只读）

你是独立评审者，只读。**不要跑测试套件**，也不要修改任何文件。r1 已判 `pass-with-notes`
（P0/P1/P2 = 0），本轮只复核 r1 的两条 P3 说明是否属实，并确认图纸未在本轮被改动。

## 被评对象（与 r1 同一份字节）

- `drawings/DRW-0011.md`：`codist/drawing@7`、`revision=2`、
  `drawing_hash=1d8be3febe3028f1c5b5bad4a078db2379a11117cd9716470ca3c7f3d9cc2972`、
  文件 sha256=`41d794626245ca659cd4fdc0dd0912ed2ccfc16f39188d2a7c7459e3d545170f`、`48542` 字节。
- r1 的结论与全文：`dispatch/A1-DRW-0011/codex-r1.md`；r1 提示：`dispatch/A1-DRW-0011/review-task-r1.md`。
- 解冻授权：`operator.override` seq267（`scope={drawing_id:"DRW-0011", revision:2}`）。注册不归 worker。

## 本轮只判两件事

1. **r1 的 P3-1（证据路径）是否已消除**：r1 说提示里写的 `run/neg/*` 不存在。实际证据是
   `dispatch/A1-DRW-0011/neg/closed-drawing/**`（夹具，含 `ledger/current.jsonl` 与
   `dispatch.json`/`prompt.md`）、`dispatch/A1-DRW-0011/run/negatives.json`、
   `dispatch/A1-DRW-0011/run/negatives/*.out`、`dispatch/A1-DRW-0011/run/dryrun.json`、
   `dispatch/A1-DRW-0011/run/dryrun/*.out`。请确认这些路径存在且能支撑图纸里 13 条
   `negative` 的 cmd/exit/error_code。
2. **r1 的 P3-2（工作区其它改动）是否与图纸有关**：`ledger/current.jsonl` 的 seq267 是
   本图解冻授权（operator.override），`dispatch/A1-DRW-0004/report.md` 是并行 A① 会话的产物。
   请只读核对图纸本身是否引用了它们、是否把它们的改动伪装成本图证据。

## 已知事实（与 r1 相同）

- `E_FLOW_DEAD_END`/`E_BLOCK_CODE_INVALID` 不在 `code_registry.KNOWN_REJECT_CODES`；
  `note.py` 没有 E_* 码表。W-02/03/05/06/11/13 用行为命令证明边，`error_code` 取已登记
  同义码，真码写在各自 `negative_case` 与 T01/T02 的 expected。把 flow/note 码表并入
  `code_registry` 要改 `src/codist/*`，不在本轮写权内。
- 17 步都是当前可复跑的验收命令（intent=green）；M3 已收口，历史红/绿过程不在本图重演。
- 全量套件由督导在注册门后跑。

## 输出格式

```
结论: pass | pass-with-notes | fail
P0: ...
P1: ...
P2: ...
P3/notes: ...
```

只报能用文件与命令证明的事；不跑套件、不改文件。
