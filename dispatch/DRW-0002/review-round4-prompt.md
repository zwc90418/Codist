# 评审任务（第 4 轮）：codist 施工交付整体审查（只读）

你在评审 `F:\codist` 仓库（Windows）。**只读**：不得修改任何文件、不得执行写盘命令、不得联网、不得 `git commit`。

## 背景

- 施工链工具仓库：需求 → PRD → 图纸（机器块在 markdown 的 `codist-drawing` 围栏里）→ 派工 → 施工 → 评审。
- 合同：`drawings/DRW-0002.md` **rev14**（已注册，`ledger/current.jsonl` seq 60），钉 `prd/PRD-0001.md` **rev11**。
- 已交付：T01（声明闭集/注册口）、T02（属主派生/OWNERS）、T03（裁决五段记录）、T04（字段认领与注册前八问）、**T05（PRD 升版不追溯与失效求交）**、**T05-R1（两条阻断项的修轮）**。
- 收据：`dispatch/DRW-0002/T05/receipt.md`（含 §11 R1）、`dispatch/DRW-0002/T05/proposal-1.md`、`proposal-2.md`、`dispatch/DRW-0002/T05/ruling-r1.md`（督导裁决，含显式跨任务授权）。
- 上一轮评审：`dispatch/DRW-0002/review-round3-codex.md`（**先读它**，别重复已修的问题；它判的 p1 里 4 条实现缺陷已在 T04-R2 修完，3 条合同/需求级缺口挂 rev15）。
- 基线 `48fce1a`（第 3 轮评审时的 HEAD）。本轮范围：`git diff 48fce1a HEAD --stat`、`git log --oneline 48fce1a..HEAD`（重点是 `6de013a`、`132ea84`、`d745336`、`287bfe9`、`6a0959b`）。
- 环境：`PYTHONPATH=src`，`python` = `E:\python\python.exe`；全量测试 `python -m unittest discover -s tests -t .`（现应 638 OK / 0 skip）。

## 你的任务

1. **AC-54 / REQ-37 的语义是否真落地**：`src/codist/prd_revision.py` 的 `changed_refs` / `stale_drawings` / `check_milestone`。
   - 「旧图钉旧版仍通过」与「新 revision 必须钉最新」是不是**一对**成立；
   - 「新 revision 钉最新」只在 `block.revision > drawings/REGISTRY.json 里该图最大 revision` 时判（**首版不判、已注册版本重复校验不判**）。这是督导在任务书里指定的收窄（收据 §6 自认）。请判：这是合同允许的收窄，还是 AC-54 第 4 步的漏洞？给最小修法。
   - `changed_refs` 只比 `statement`（REQ）/ `criterion`+`verify`（AC），`acceptance` 归属变化、`origin`、`source_refs` 变化算不算「变更 REQ/AC」？合同原文是「scope 与变更 REQ / AC 求交」。
2. **里程碑门**：`check_milestone` 的判定顺序、`docs/plan.milestones.json` 缺失/坏 JSON 是否真拒（不是跳过）；「已收口」取自账本 `milestone.closed`（**该事件类型当前不在 `ledger_codes.EVENT_TYPES` 里**，REQ-56 是 M2）；例外 `BOOTSTRAP = {"DRW-0003": "DEC-10"}` 是否只跳「前置未收口」、是否被按 **drawing_id 而非 revision** 匹配（未来 0003 的 rev2 会怎样？DEC-10 的到期是 M1 收口）。
3. **`scan` 只读与出口**：`python -m codist.prd_revision scan --root .` 是否真的不写盘；退出码 0/2/3 的边界（输入缺失 vs 校验拒绝 vs 参数错误）；`early`/`unknown` 夹具的**首行码**是否就是 X-04/X-05 要求的码；四份夹具是否真的互相独立、没有靠"刚好没触发"过关。
4. **静默降级 / 把"判不了"当"没问题"**（第 3 轮第 5 条同型）：`_stale_findings` 在 `prd` 或 `scope` 缺失/类型不对时**返回空**；`_str_items` 静默丢掉非字符串的 `scope.req_refs` 与 `plan.after`；`iter_drawings` 只 glob `DRW-*.md`（未注册草稿也被扫，但结构坏的图会被 `drawing check` 拒）。请给一份"哪些输入会让 scan 报 pass 但其实没判"的清单，并分级。
5. **T05-R1 的跨任务改动**（`git diff 25d5cad..287bfe9`）：
   - `src/codist/ownership.py` 的 `_check_created_global` 加 `path = path.rstrip("/")`：这条修复会不会让「目录声明的 created 覆盖别人文件」失去检查？逐文件判定真的兜住了吗（`judge_file` 的 `matches`）？
   - `tests/test_check_registry.py` 的 `make_root` 多复制 `docs/`：是否遮住了别的测试本该暴露的问题？
   - `tests/test_ownership.py` 新增的两条回归是否够（正例/负例各一）、有没有自证式断言。
6. **测试质量与规模**：`tests/test_prd_revision.py` 930 行（现存最大测试文件约 500 行），有没有 `skipTest`、`if not X: return`、把实现里的常量当期望、只在一种分支上跑；40 条测试是否逐条对得上 X-01…X-08 与 AC-54 四步。
7. **合同缺口核对**（只记录，不要求本轮修）：`changed_refs` 被 D-01 点名但不在 `authority_of`；`prd_revision → drawing_registry / prd_registry / ledger_store` 三条调用边不在 `architecture.wiring`；`file_lines: 400` 的 ceilings 对新文件是否算违反（`prd_revision.py` 372 行、测试 930 行）。

## 输出

- 分级 **p1 / p2 / p3**；每条给 `文件:行` + 一句问题 + 能跑的命令或最小反例 + 建议改法。
- 明确分开：**实现缺陷**（本轮该修）与 **合同/需求级缺口**（要改 `drawings/**` 或 PRD，登记到 rev15）。
- 最后一行：`能收` 或 `不能收` + p1 清单。
- 只写你能指到行/指到命令的东西；不要复述已修的历史问题。
