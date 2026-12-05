# 干跑：DRW-0024（M8b 图纸候选）独立只读评审

你是**独立只读干跑者**。仓库 `F:\codist`。你不写任何文件、不改 Git、不跑测试套件、不注册图纸。
唯一任务：读**将要签的这一版**候选图纸，找出会导致施工返工的实质缺口。

## 候选

- 图纸：`drawings/DRW-0024.md`（散文 + 尾部 ```codist-drawing 机器块）。
- 机器块：`dispatch/M8/M8B/drawing-block.json`（与 md 内块一致）。
- 出图前检查：`dispatch/M8/M8B/PRE-TODO.md`。

## 参照（只读）

- `drawings/DRW-0023.md`（M8a，已完工）：本仓图纸的散文与机器块口径。
- `prd/PRD-0001.md` 机器块：`REQ-12/13/14/16/17/158/159/166` 与 `AC-18/19/20/21/23/24/25/184/185/192` 原文
  （含每条 AC 的 `verify` 命令；**AC 命令是硬契约**）。
- `arch/ARCH-0001.md` 机器块 rev29：`review_lenses` / `arch_rubric` / `review_report` / `code_bundle` / `teaching_cards`。
- `src/codist/review*.py`、`src/codist/scaffold.py`、`src/codist/denylist`（若存在）等**既有**实现：
  判断图里的"新建模块"是否与既有能力重复、是否真能接上。
- `docs/DISPATCH-TEMPLATE.md`、`docs/WORKER.md`（worker 合同）。
- `reqdiscuss/codist/REVIEW.draft.md` §5（17 个校验码、12 个 finding 码闭集）。

## 要产出的判断（逐条列，带"文件:行/字段"定位）

1. **AC 命令逐条对表**：图里每条 `steps[].run.cmd` 是否与 AC 的 `verify.cmd` **逐字相同**（10 条 AC、约 20 条 case）；
   有没有 AC case 没被任何 `expected[]` 绑定、或绑错步。
2. **交付物与符号**：`deliverables[].produces/consumes`、`declarations.authority_of`、`wiring[].to`、`entrypoints[]`
   是否自洽；有没有被拆成两处真相或指向不存在的符号。
3. **可施工性**：T01–T05 的依赖顺序、`prerequisite`、每个任务是否真的能在不允许改 `reviews/**` 的前提下
   让 AC-23 那条命令跑通（注意 `reviews/RV-0007` 是督导要造的静态夹具）。
4. **AC 判据的可证伪性**：`expected[].assert` 是不是"能红也能绿"的断言，还是恒真散文；
   有没有把 AC 原文里"必须识别恒真断言/缺证据 P1 不接收/45 份历史报告回放不变"这类**否定式义务**漏掉。
5. **已有实现冲突**：`review_report` / `review_lenses` / `arch_rubric` 与既有 `review.py` / `review_checks.py` /
   `review_rubric.py` / `review_schema.py` 的边界是否清楚，会不会出现第二份评审真值。
6. **规模与层**：模块层归属（domain/service）对不对；文件行数上限（900）与任务粒度是否合理。

## 输出格式（直接写进最终消息；我会落盘到 dispatch/DRW-0024/dry-run.md）

```
> 对象：`drawings/DRW-0024.md` rev<你看到的 revision>，`drawing_hash = <前 8 位>…`
# 干跑结论：<通过 / 有缺口>
## P1（必须改）
1. [文件:字段] 问题 → 建议
## P2（建议改）
## 我确认没问题的点（简短）
```

只写你**真的读过并核对过**的结论；不确定就写"未核"。不要凑条数，也不要放过"AC 命令跑不通"这类硬伤。
