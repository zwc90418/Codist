# B5b 收据级只读 codex 复核任务

你是独立评审者。仓库根是 `codex -C` 指向的 `F:\codist`。**只读**：不修改任何文件、不写账本、不写 Git、不跑会写盘的命令。你的唯一输出是下面要求的评审结论。

## 复核对象

`dispatch/DRW-0013/T07/receipt.md`（DRW-0013 T07 的集成收据）。

## 对照真相源（都要打开核对）

1. `drawings/DRW-0013.md` 的 T07：`steps[]`（C-01…C-14）、`expected[]`（X-01…X-07）、`done_when`，以及 `wiring[].negative`（W-01…W-19）。
2. `dispatch/M3/B5b/logs/` 下的原始输出：`t07-c01.txt` … `t07-c14.txt`、`t07-neg-*.txt`、`accept-*.txt`、`full-suite.txt`。
3. `reviews/PRD-0001.rev17.review.json`（可用只读脚本解析）与 `reviews/PRD-0001.rev17.review.md`。
4. `prd/PRD-0001.md` 的机器块：AC-82/85/87/97/98/99/100/108 的 `criterion` 与 `verify`。
5. `dispatch/M3/B1c/codex-fix-10.md`（候选图纸十轮 codex 复审的最后一轮）。

## 必须回答的三个问题

1. **命令是否真跑**：收据 §1 的 14 条命令，是否与图纸 T07 的 `steps[].run.cmd` 逐条同构（允许把 `--root .` 规范成 `--root F:\codist`；C-02 的 fixture 根不许被改）；每条是否都有对应的 `logs/t07-cNN.txt`，日志里是否有 `$ py …` 命令行与 `EXIT=` 行。
2. **退出码是否与记录一致**：收据里每个“actual”退出码，是否与对应日志的 `EXIT=` 一致；`accept-*.txt` / `full-suite.txt` 里的 strict check、audit、scan、153 tests、1797 tests、evaluate 全根是否与收据 §0/§2/§3/§5 一致；`full-suite.txt` 是否真的是 `Ran 1797 tests … OK`。
3. **AC 对照是否自洽**：§2 的每一行，AC 的 verify 命令是否与 PRD rev17 一致；正例 exit 0 是否成立；反例命令与 exit 2 是否成立；反例的 error code 是否与 `t07-neg-*.txt` 里的实际输出一致；是否满足派工要求的“每条 AC 至少一个反例”。

## 额外核对

- §3 的记录形状数字（90 条 REQ、86 条候选、90 条 verdict、3 条能力、2 条 diff、`at=2026-11-03T00:00:00Z`）是否与 `reviews/PRD-0001.rev17.review.json` 相符。
- §3 的 `evaluate` 全根结果（machine 8/8、`pass_rate=1.0`、`review.pending=[]`、`architecture_warnings=[]`）是否与 `logs/accept-evaluate-full.txt` 相符。
- §7 是否明确写了“REQ-78–81 的机器化 `review.jsonl` 留 M4，M3 只产出临时 `reviews/PRD-0001.rev17.review.json` + `.md`，字段名不变”。
- 图纸 `drawing_hash` 是否写作 `1c0887e6…`，PRD/ARCH pin 是否与图纸机器块一致。
- 收据里是否有把人工结论写成机器通过的地方。

## 输出格式

第一行必须是：

```
P0=<n> P1=<n> P2=<n>
```

- **P0**：收据与真相源矛盾（命令没跑/日志不存在、退出码与日志不符、AC 对照指向错误测试、把人工结论写成机器通过、记录数字与 JSON 不符）。
- **P1**：派工要求的必填项缺失或自相矛盾（14 步不全、8 条 AC 缺正例或反例、缺 machine 通过率或 pending 空、缺全量测试/strict check/audit、缺 M4 边界、缺 header pin）。
- **P2**：措辞、链接、格式、可读性问题。

每条 finding 写成：`P?_x: <一句话>。证据：<file:line 或 log 字段>。建议：<可执行修改>`。没有 finding 就写“无”。不要重复已在上一条覆盖的问题。不要修改任何文件。

## 第 2 轮追加（复核修复后的收据）

第 1 轮你给出 `P0=1 P1=1 P2=0`：

1. `P0_1`：C-05 摘要把 `extraction_diff.items` 写成 2 条，实际日志 1 条。施工方已把收据 §1 C-05 改为 **1 条**（§3 全根结果的 2 条保持不变）。
2. `P1_1`：`dispatch/DRW-0013/T07/codex-review.md` 不存在。施工方已在重跑前落盘该文件（内容：B1c 十轮复审摘录 + 收据级第 1 轮结论与修复）。

请先核对这两处修复，再按上面的三个问题与额外核对**完整复跑一遍**；只读，不改任何文件。若 P0=0/P1=0，第一行照旧写 `P0=0 P1=… P2=…`。

## 第 3 轮追加（最终版本）

第 2 轮你给出 `P0=0 P1=0 P2=0`。之后施工方对收据做了三处**记录性文字修订**（未改任何命令、数字或日志）：

1. §2 增补 AC-108 三条反例的完整命令说明；
2. §6.3 把“修复只动一个数字”改为准确列出 §1 / §6 / §6.3 的改动；
3. §8 把 `git status` 的描述改成 `dispatch/DRW-0013/T07/` 与 `dispatch/M3/B5b/` 下的新增文件。

请以**当前文件**为准做最终只读复核，确认这三处修订没有引入与真相源矛盾的新表述，也没有新增 P0/P1/P2。只读，不改任何文件。第一行写 `P0=? P1=? P2=?`。

## 第 4 轮追加（两条 P2 已修）

第 3 轮你给出 `P0=0 P1=0 P2=2`：

1. `P2_1`：AC-108 的说明称“完整命令”却只列省略路径。施工方已改为三条逐字命令，分别抄自 `t07-neg-ac108-w17/w18/w19.txt` 首行。
2. `P2_2`：§6.3 “本文件的存在性”指代错误。施工方已改为“补建独立评审收据 `dispatch/DRW-0013/T07/codex-review.md`”。

请核对这两处，并对当前收据做最终只读复核；只读，不改任何文件。第一行写 `P0=? P1=? P2=?`。
