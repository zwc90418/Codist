# 评审任务：codist 施工交付整体审查（只读）

你在评审 `F:\codist` 仓库（Windows）。**只读**：不得修改任何文件、不得执行会写盘的命令、不得联网、不得 `git commit`。

## 背景

- 这是一个"施工链工具"仓库：需求 → PRD → 图纸（施工合同，机器块在 markdown 的 `codist-drawing` 围栏里）→ 派工 → 施工 → 评审。
- 当前合同：`drawings/DRW-0002.md` **rev14**（已注册，账本 `ledger/current.jsonl` seq 60），钉 `prd/PRD-0001.md` **rev11**。
- 已交付三个任务，收据分别在 `dispatch/DRW-0002/T0{1,2,3}/receipt.md`，合同原文在图纸文件里（每个任务的 `deliverables` / `expected` / `steps` / `done_when`）。
  - **T01** 声明闭集、schema 升位与注册口（`declarations.py`、`drawing.py`、`drawing_schema.py`、`drawing_codes.py`、`docs/DRAWING-CODES.md`）
  - **T02** 属主派生与仓库级 OWNERS（`ownership.py`、`scope_drift.py`、`OWNERS.json`）
  - **T03** 裁决留痕：五段记录（`decision.py`）
- 基线提交 `1a93ac3`；用 `git diff 1a93ac3 HEAD --stat` 看范围，`git log --oneline 1a93ac3..HEAD` 看提交。
- 环境：`PYTHONPATH=src`，`python` = `E:\python\python.exe`。全量测试 `python -m unittest discover -s tests -t .`。

## 你的任务

判这三段施工是否满足合同与 PRD，找出**能被复核**的缺陷。逐条给结论，不要泛泛而谈。

1. **AC-77 / AC-78 / AC-79 的实现是否真的成立**：看 `src/codist/declarations.py`、`ownership.py`、`decision.py`、`drawing.py` 与 PRD 里三条 AC 的原文（`prd/PRD-0001.md` 的 `acceptance[]`）。
2. **注册门禁有没有绕过路径**：已注册 = 有效账本链里同 `(drawing_id, revision)` 且 `drawing_hash` 匹配的 `drawing.validated` 事件；`drawings/REGISTRY.json` 只是索引；首次注册要求 `@2` + 六项检查器齐全；`--require-checks` 不看注册表。请自己构造/推演绕过：改 registry、换 revision、同 rev 改内容、hash 冲突、空 registry、只有事件没有 registry、hash 前缀碰撞。
3. **静默降级**：测试里有没有 `skipTest`、`if not X: return`、条件分支，会让负例在将来（例如六项检查器齐了以后）不再执行？有没有自证式断言（断言的是实现里同一个常量或同一个函数）？`tests/test_check_registry.py` 用 `sys.modules` 桩，桩是否掩盖了真实行为？
4. **属主派生**：`ownership.py` 六条规则的顺序与最长前缀、双声明 `E_OWNER_DUPLICATE`、`forced` 是否真的删干净（`scope_drift.py` 里不许再有按文件指名的后门）、`scope_drift.py` 从 539 行拆到 272 行后**行为是否等价**（有没有顺手丢掉的判定）。
5. **文档与码表**：`docs/DRAWING-CODES.md` 里每个码是否真的会被发出（有没有死码）、有没有缺 `fix`、归属任务是否写对；码表规模是否从常量派生而不是写字面量。
6. **已知偏差，请判是否可接受**：`ownership.py` 779 行 > 图纸声明的 `ceilings.file_lines: 400`；`drawing.py` 被 T02 改了 2 行（`_commit` 尾部调用 `write_owners` 物化）；`tests/test_check_registry.py` 被跨任务改动过。
7. **会不会把 T04–T10 带沟里**：接口、签名、`stage` 语义（`list` vs `full`）、产物物化时机、检查器注册链——哪些设计会在下一个任务里立刻爆。

## 输出格式

- 分级：**p1（必须改，否则不能收）** / **p2（应收前改或挂账）** / **p3（建议）**。
- 每条给：`文件:行` + 一句问题 + **能跑的命令或最小反例**（能证伪）+ 建议改法。
- 最后一行给结论：`能收`，或 `不能收` 加 p1 清单。
- 只写你能指到行或指到命令的东西；不要"整体良好"这类判断。
