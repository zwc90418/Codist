# A5b DONE — DRW-0014 收据补记 + 债务/待办对账

> 施工会话 A5b（worker）。仓库 `F:\codist`，分支 `main`，HEAD `8b05603`（父 `16d479b`）。
> 日期 2026-11-06。**未提交 Git、未写账本（仍 174）。**

## 0 结论

**codex 只读评审第 6 轮：`P0=0 P1=0 P2=1` ACCEPT**（`dispatch/M4/A5/codex.md`；
轮次存档 `codex-round1.md` … `codex-round6.md`）。第 5 轮为 `0/0/0`；第 6 轮唯一 P2 是
`logs/c14-repro-env.txt` 的耗时写成 189.436 s（原始捕获 198.241 s），已按建议改正，
不影响 P0/P1，未再起新一轮。

| # | 交付物 | 验收 | 结果 |
|---|---|---|---|
| 1 | `dispatch/DRW-0014/T01…T08/receipt.md` | 8 份，42 条 evidence 全覆盖，复跑 exit 全 0 | ✅ 42/42 exit 0；hash 41/42 与 closure 逐字一致，C-14 差异已复现定位（§3） |
| 2 | `dispatch/M4/A5/logs/*.log` | 每任务原始输出 | ✅ `T01…T08.log` + `summary.json` + `gates.log` + `final-check.log` + C-14 捕获 |
| 3 | `reviews/REVIEW-DEBT.json` | 16 条，check 0 | ✅ 16 条，exit 0；旧 15 条未动 |
| 4 | `docs/TODO.md` | 仅 §1 三处（+ 表 227/228） | ✅ 恰好 5 行 diff，G-2 仍 `- [ ]` |
| 5 | `dispatch/M4/A5/report.md` / `DONE.md` | 督导可逐条复跑 | ✅ 本文件 + `report.md` |
| 6 | `dispatch/M4/A5/codex-task.md` / `codex.md`（+轮次） | P0=0 / P1=0 | ✅ 5 轮，第 5 轮 0/0/0 |

## 1 验证快照（`logs/final-check.log`、`logs/full-suite-final3.log`）

| 项 | 命令 | 结果 |
|---|---|---|
| 评审债务 | `py -3 -m codist.review_debt check` | **0**，16 条 |
| 本图 full 门禁 | `py -3 -m codist.drawing check --stage full drawings/DRW-0014.md` | **0**（`pass`） |
| 13 张图 list | `py -3 -m codist.drawing check --stage list drawings/DRW-00xx.md` | **13/13 = 0**（`logs/gates.log`） |
| PRD 双向锚点 | `py -3 -m codist.sources check --prd prd/PRD-0001.md` | **0** |
| 账本 | `py -3 -m codist.ledger verify --full` | **0**，174 条事件 |
| 全量测试 | `py -3 -m unittest discover -s tests -t .` | **0**，`Ran 2104 tests … OK`（193.2 s，基线 2104） |
| 收据交叉核对 | `py -3 dispatch/M4/A5/check_receipts.py` | **PASS**（42 行、42 唯一键、与 closure/summary 全等） |
| 受保护产物 | `git diff --stat drawings prd arch docs/plan.milestones.json reviews/*.placeholder.json` | **空** |
| 工作树 | `git status --porcelain` | 只有本轮允许的文件 + 督导的外部文件（§4） |

## 2 交付物明细

- **8 份收据**：每份含 `evidence id / 命令原文 / expect_exit / closure.actual_exit / 本次复跑 exit /
  输出 sha256 / 与 closure 是否一致 / 判定的 AC`，另附 `expected[]` 落点、可直接粘贴的复跑方式、
  差异/未验。统一标注“A5 补记（post-hoc，2026-11-06）”。
- **原始日志**：`logs/T0x.log` 逐条含 argv、exit、归一化 hash、原始 stdout/stderr sha256 与字节数、
  `started_at`、`git status` 前后；`logs/summary.json` 为机器可读汇总（42 条，`mutated=false`）。
- **脚本**（可复核数字来源）：`rerun_evidence.py`（复跑/重排日志）、`build_receipts.py`（生成收据）、
  `check_receipts.py`（交叉核对）、`analyze_c14.py`（C-14 复现与逐行差异）。
- **债务**：新增 `ARCH-0001` rev4（`placeholder`/`supervisor`/`2026-12-31`/`M5`），
  `artifact.hash = 14a5004f…`（= registry `arch_hash` = seq171 = placeholder），
  快照文件 sha256 `6ed8ee07…` 写在 `reason`；`updated_at = 2026-11-06T20:14:42+08:00`；
  `note` 末句按督导 `fix-round2.md` 改为“债务已补（2026-11-06）”。
- **TODO**：107 行 `[x]`（A3 的 `machine_cmd_verdict`/`run_debt`/RUN-DEBT/§8.20/`16d479b`）、
  189 行 `[x]`（A2 快照/重建/seq171）、190 行**仍 `[ ]`**（到期 M5 / ARCH rev5，写清已接 layers+
  技术选型/造买、未接 drivers/ADR/棘轮）、表 227/228 同步。

## 3 唯一不一致：T08/C-14 全量 hash（已闭合）

| 运行 | 用例数 | exit | 归一化 `output_sha256` |
|---|---|---|---|
| closure（M4 收口） | 2035 | 0 | `8e79b0ff…` |
| `8b4ce6d` 干净克隆复跑 | 2035 | 0 | **`8e79b0ff…`（逐字相同）** |
| 当前树 跑 #1 / #2 | 2104 | 0 | `a6d7f5e0…`（两次相同） |

两边归一化输出只差 3 行，都是“进度点串 + 固定消息”：点串分别 +26 / +23 / +20 = **+69**，
正好等于 `16d479b` 新增的 69 条测试；消息尾巴逐字相同，无 finding 行差异。
说明见 `logs/c14-normalized-diff.txt`。先前“新增反例打印导致”的说法已撤回（codex 第 1 轮指出）。

## 4 边界与遗留

- 未提交 Git；账本仍 174；`drawings/**`、`prd/**`、`arch/**`、`docs/plan.milestones.json`、
  `reviews/*.placeholder.json` 无 diff；未动 `src/codist/**` 与 `drawings/RUN-DEBT.json`。
- **外部文件（非 A5b 产物）**：`dispatch/M4/A5/fix-round1.md`、`fix-round2.md`（督导转达），
  以及曾被督导放入工作树、后由督导移出的 `dispatch/M4/session_send.py`。A5b 未改未删。
- **待督导授权**：pre-M4 表第 221 行（与 TODO 107 同一 item）仍是旧到期；本轮按“只改三处”未动。
- codex 第 3 轮的 P2（`analyze_c14.py` 截断）已在 ACCEPT 后修正为“点数 + 完整消息尾巴”，
  只动分析输出，未改结论；第 4 轮因 `note` 授权范围给了 P0，补任务书授权说明后第 5 轮 0/0/0；
  第 6 轮的 P2（复现耗时数字）已按原始捕获修正。
- C-14 复现的环境与前后状态：`logs/c14-repro-env.txt`（`8b4ce6d` 干净克隆、跑前跑后
  `git status` 均空、捕获写在克隆外、Python 3.12.9），hash 与 closure 逐字相同。

## 5 逐条复跑（督导）

```powershell
$env:PYTHONPATH=(Resolve-Path .).Path + '\src'

# 42 条 task evidence（约 3 分钟；写 logs/T0x.log 与 summary.json）
py -3 dispatch/M4/A5/rerun_evidence.py

# 收据与事实源交叉核对
py -3 dispatch/M4/A5/check_receipts.py

# 门禁
py -3 -m codist.review_debt check
py -3 -m codist.drawing check --stage full drawings/DRW-0014.md
Get-ChildItem drawings/DRW-*.md | ForEach-Object { py -3 -m codist.drawing check --stage list $_.FullName }
py -3 -m codist.sources check --prd prd/PRD-0001.md
py -3 -m codist.ledger verify --full
py -3 -m unittest discover -s tests -t .
```
