# M5B R2：DRW-0017 注册记录

## 结论

`DRW-0017` rev1 已注册：**seq 217**，`drawing_hash = fb9ca244…`，`prd_hash = be5724e2…`（rev29），
ARCH pin `ARCH-0001` rev15 / `7493a4db…`。`drawing check --stage list` 与 `--stage full` 均 0 finding。

## 注册前改的判定（两处，均非图纸内容）

| 位置 | 改动 | 理由 |
|---|---|---|
| `src/codist/ledger_core.py` | `drawing.validated.milestone` 允许字母后缀：`M[0-9]{1,2}[A-Z]?` | 账本 shape 校验仍只认 `M1/M12`，`M5B` 在注册时被 `E_SEGMENT_TAMPERED` 拒；与 R1 的里程碑 id 规则对齐 |
| `docs/PROGRESS.md` | `plan --write` 重生成 | DRW-0017 注册改变派生进度，`plan --check` 报 `E_PROGRESS_STALE` |

## 干跑

`dispatch/DRW-0017/dry-run.md`：三轮，20 → 2 → 0 findings。没有预填成功 seq。

## 本图的关键设计

- **生效点**：七条规则只对 `@7` 新图；ARCH 组件规则只对未注册的新 ARCH 版本。探针已证明
  回溯会让 15 张图全部失效。
- **不新增模块**：改动落在 `drawing_checks` / `drawing_schema` / `declarations` /
  `arch_schema` / `drawing_codes`，属主经 `handover[]` 交到 DRW-0017/T01。
- **35 条 case** 的类级命令由 `unittest` 类目标覆盖（父包含子），不靠字符串相似。

## 仍需盯的风险

- 本图自身是 `@6`，不受自己要实现的 `@7` 规则约束；`Legacy` 用例（C-08）是“不回扫”的
  可复跑断言。
- 评审记录目前是占位（`reviews/DRW-0017.rev1.placeholder.json`），施工后由 codex 评审补实。
