# 评审任务（第 3 轮）：codist 施工交付整体审查（只读）

你在评审 `F:\codist` 仓库（Windows）。**只读**：不得修改任何文件、不得执行写盘命令、不得联网、不得 `git commit`。

## 背景

- 施工链工具仓库：需求 → PRD → 图纸（机器块在 markdown 的 `codist-drawing` 围栏里）→ 派工 → 施工 → 评审。
- 合同：`drawings/DRW-0002.md` **rev14**（已注册，`ledger/current.jsonl` seq 60），钉 `prd/PRD-0001.md` **rev11**。
- 已交付：T01（声明闭集/注册口）、T02（属主派生/OWNERS）、T03（裁决五段记录）、T-R1（上一轮整体审查的 6 条修正）、**T04（字段认领与注册前八问）**。
- 收据：`dispatch/DRW-0002/T0{1,2,3,4}/receipt.md`、`dispatch/DRW-0002/T-R1/receipt.md`；上一轮评审见我留下的 `dispatch/DRW-0002/review-round2-codex.md`（**先读它**，别重复已修的问题）。
- 基线 `48fce1a`（上一轮评审时的 HEAD）。范围：`git diff 48fce1a HEAD --stat`、`git log --oneline 48fce1a..HEAD`。
- 环境：`PYTHONPATH=src`，`python` = `E:\python\python.exe`；全量测试 `python -m unittest discover -s tests -t .`。

## 你的任务

1. **T04 是否真的满足 AC-80 / AC-58 / AC-65**：`src/codist/checklist.py` 的八问（属主/错误码/顺序/幂等/锁/配置/确定性/证据）是否**每问都要求指到 REQ/AC 或 DEC**（不是"非空即可"）；`E_CHECKLIST_MISSING` / `E_CHECKLIST_DANGLING` / `E_FIELD_NO_REQUIREMENT` / `E_PREREQUISITE_UNKNOWN` 的触发面是否与合同一致。
2. **八问的覆盖面是不是空的**：合同 rev14 里只有 T04 这一条任务带 `declarations.checklist`，其余 9 条没有，`drawing.check` 若"只有声明了才判"，那「注册前按固定八问回答」在别的图上就是空转。请判这是合同缺陷还是实现缺陷，并给出最小修法。
3. **`intent` / `prerequisite` 闭集**：`red` 必须带 `expect` 是否真判；`prerequisite` 的参数是否按对象 id 校验（`prd_registered(PRD-0001,11)` 这类），闭集外是否 `E_PREREQUISITE_UNKNOWN`；`@1` 旧图是否被误判红。
4. **`dispatch/M1/manual.jsonl`**：12 条是否齐、字段是否齐（`ac_id/owner/due/by/at/evidence/status`）、是否只建形状没有替督导填判定；缺字段/`due` 过期是否真能拒。
5. **回归**：`checklist.check(block, findings, root)` 的三参签名是否与 `drawing.py` 的调用一致；`drawing check` 两图是否仍 pass；`--stage list` 是否仍不写盘；上一轮 6 条修正有没有被这轮改动碰坏。
6. **静默降级**：新增测试里有没有 `skipTest`、`if not X: return`、自证式断言（断言实现里的同一个常量）、或只在 `@2` 上跑而在 `@1` 上永远不跑的分支。

## 输出

- 分级 **p1 / p2 / p3**；每条给 `文件:行` + 一句问题 + 能跑的命令或最小反例 + 建议改法。
- 最后一行：`能收` 或 `不能收` + p1 清单。
- 只写你能指到行/指到命令的东西。
