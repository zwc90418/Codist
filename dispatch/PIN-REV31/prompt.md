# 任务：pin 收敛（ARCH rev17 + MILESTONES 重钉 + PROGRESS 重生成）

你是本仓库的施工 worker。本文件是你的合同；越权范围外一律不动。

## 0 环境与硬规矩

- 仓库根 `F:\codist`，解释器 `py`（3.12）。每条命令前设 `$env:PYTHONPATH='src'` 与
  `$env:PYTHONIOENCODING='utf-8'`。PowerShell **不要用 heredoc / `<<<`**；多行脚本写成
  `dispatch/PIN-REV31/*.py` 再 `py <file>` 跑。
- **允许写**：`arch/`、`docs/MILESTONES.draft.md`、`docs/plan.milestones.json`、`docs/PROGRESS.md`、
  `reviews/`、`arch/impacts/`、`ledger/`（只经 CLI）、`dispatch/PIN-REV31/`，以及为跟上新版本号
  而必须同步的 `tests/` 里的**版本号/摘要字面量**。
- **不许写**：`prd/`（rev31 已注册）、`drawings/`、`src/codist/`。不许 `git add/commit/checkout/reset`。
- 缺口只 `propose(repair | fix-only | continue)` + 理由，不要自裁、不要改判据迁就实现。
- 必须自己发起 codex 只读评审（`-m gpt-6-astra`、`model_reasoning_effort="high"`、`-s read-only`、
  提示从 stdin、**评审者不许跑测试套件**），P0/P1/P2 修完再复审，直到清零。
- 收尾留 `dispatch/PIN-REV31/receipt.md` 与 `report.md`（`STATUS: done` 开头）。

## 1 背景：为什么这轮存在

`PRD-0001` 已升到 **rev31**（ledger seq233，digest `cef9d6bda8f61f2109eb35cdadc9a821e494e7bdb0de3afbbfa25ae3984de5d6`，
prd_hash `f90f4a5efb589ede30259b73a1ad150a4f7af4aca9a497dffe167d11129f450d`）。
三条下游事实仍钉在 rev30，导致仓库现在是红的：

| 命令 | 现状 |
|---|---|
| `py -m codist.arch check arch/ARCH-0001.md` | `E_ARCH_PRD_NOT_LATEST /prd/rev`：pin rev30，必须钉最新 |
| `py -m codist.milestones check docs/MILESTONES.draft.md` | `E_MS_PRD_MISMATCH /prd` |
| `py -m codist.plan --check` | `E_PROGRESS_STALE` |

全量套件因此有 13 条失败（`dispatch/PRD-REV31/full-suite.log`），全部是 pin/派生断言。
本轮只做**机械重钉**：不改 ARCH 的任何架构内容（组件、层、依赖、ADR、technology、build_buy 一律不动），
不改里程碑切分（10 个里程碑、REQ→里程碑映射一律不动），不改任何 REQ/AC。

## 2 必做（按顺序，每步都要有退出码证据）

### 2.1 ARCH-0001 rev17（只换 pin）

1. `arch/ARCH-0001.md` 的机器块：`"revision": 17`；`prd.rev` → 31，`prd.hash` → 上面的 prd_hash；
   `confirmation` 改成：

   ```json
   {"by": "supervisor", "at": "<真实当前时间 +08:00>",
    "capability_ref": "operator@2026-11-12T21:55+08:00:PRD rev31（AC-132/c5 判据与命令对齐、RV-11/RV-12 措辞）由督导代签（操作员本会话明确授权：第一件，你代我签）",
    "reason": "机械重钉：只把上游 pin 从 PRD rev30 换到 rev31；组件、层、依赖、technology、build_buy 与 ADR 不变"}
   ```

   正文里若有「钉 rev30」之类的人读描述，同步改数字，别改语义。
2. 评审占位（照 rev16 的做法，脚本参考 `dispatch/M6/arch_placeholder.py`）：
   `reviews/ARCH-0001.rev17.placeholder.json`，`created_by=supervisor`，hash 与当前 arch_hash 一致，
   `target_milestone`、`reason`、`prompt` 齐。
3. `py -m codist.arch register arch/ARCH-0001.md` → 退出 0（`arch.registered` 新 seq）。
4. 复核：`py -m codist.arch check arch/ARCH-0001.md` 退出 0。

### 2.2 新的影响面对（PRD rev31 × ARCH rev17）

1. 用 `py -m codist.impact record` 生成，落 `arch/impacts/PRD-0001.rev31__ARCH-0001.rev17.json`
   （等级应为 minor；`affected` 不得低于 `codist.impact prd-candidates` 给的下界，也不得低于
   rev31×rev16 那条记录的集合——只加宽不减）。
2. 保留既有的 `arch/impacts/PRD-0001.rev31__ARCH-0001.rev16.json`，不许删。
3. `py -m codist.impact check` 退出 0；`py -m codist.impact status` 记下 hold 与可用通道。

### 2.3 MILESTONES 重钉 + 计划派生

1. `docs/MILESTONES.draft.md` 机器块：`prd.rev/hash` → rev31 / prd_hash；
   `arch` 块 → `{"id": "ARCH-0001", "rev": 17, "hash": "<ARCH-0001 rev17 的 arch_hash>"}`。
   `milestones` 数组、REQ→里程碑映射、`scale_hint` 一律不动。
2. `py -m codist.milestones check docs/MILESTONES.draft.md` 退出 0（先 check 再 confirm）。
3. `py -m codist.milestones confirm docs/MILESTONES.draft.md` → 退出 0（写 `milestones.confirmed`，新 seq）。
   照 rev21 的做法：这条事件不签个人名；若命令因为影响面 hold 被拒，先跑
   `py -m codist.impact status` 把 hold 与授权状态原文写进收据，然后 `propose(repair)`，不要自己造授权。
4. `py -m codist.plan --write` 重生成 `docs/plan.milestones.json` 与 `docs/PROGRESS.md`；
   `py -m codist.plan --check` 退出 0；`py -m codist.milestones check docs/MILESTONES.draft.md` 再跑一次仍 0。

### 2.4 全量测试

`py -m unittest discover -s tests -t .`（约 6 分钟），日志落 `dispatch/PIN-REV31/full-suite.log`。
预期 13 条 pin 断言转绿。若仍有失败，逐条判断：是「跟着新版本号同步的字面量」就改字面量（写进收据 §4，
说明为什么是同步而不是放宽）；是真正的判据问题就 `propose(repair)`，不许删断言或改 `src/` 让测试变绿。
`drawings/` 相关失败（DRW-0016 rev3 仍钉 rev30）**预期保留**——那是下一轮（rev4）的事，如实写进收据，
不要为了变绿去改 `drawings/`。

## 3 明确不做

- 不动 `prd/`、`drawings/`、`src/codist/`、`tests/` 里的判据（只许版本号/摘要字面量）。
- 不动 M6 的任务切分、不动 DRW-0016 的 scope（含 AC-141 归谁）。那是 rev4 的事。
- 不补任何评审债（RV-13/14/15/16 与 21 条制品评审债仍在 supervisor 名下）。

## 4 收据与报告

`receipt.md`：#1 证据表（命令 / 退出码 / 摘要）、#2 三个制品各改了什么（逐字段）、
#3 注册事实（arch.registered seq + arch_hash、milestones.confirmed seq）、#4 测试同步清单、
#5 未证明/残留（含预期保留的 drawings 失败）。
`report.md`：`STATUS: done` + 5–8 条要点 + 末行“自评审：codex-r*.md（只读，未跑测试套件）”。
