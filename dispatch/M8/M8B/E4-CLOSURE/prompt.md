# E4：全量套件红项收口（M8 收口批最后一件）

你是施工 worker。目标是：把 `py -X utf8 -m unittest discover -s tests -t .` 跑到 **0 failures**（允许 ≤3 skips），
且**不削弱任何断言**。仓库 `F:\codist`。

## 现状（我先跑过一遍，2026-11-24T14:05）

`Ran 3632 tests ... FAILED (failures=30, skipped=3)`，失败集中在 28 个测试（见
`dispatch/M8/fullsuite-final.log`，**先读它**）。它们大致分四类，你要**逐条判定**而不是照单改数字：

| 类 | 含义 | 处置 |
|---|---|---|
| **A 派生漂移** | 期望值编码的是"仓当前状态"（码表条数、能力清单、码表投影、评审债枚举、切片摘要） | **更新期望值**，并在改动处写一行注释：`# 随 <提交/事件> 更新：<事实>` |
| **B 契约文档缺行** | 新增的码/入口没写进 `docs/PRD.draft.md` 等契约文档 | **补文档行**（不改测试判据） |
| **C 历史快照** | 断言固化的是某个已过去时点的仓状态（例如 M7B 时代的 `next` 目标） | 若它断言的是"当时"→ 改成**回放该时点的夹具**；若它其实是"现在"的断言 → 归 A |
| **D 真 bug** | 红是因为代码真的错 | **不许**改测试掩盖；写 `STATUS: propose` 并点名文件:行 |

## 硬规矩

1. **不许削弱**：不许 `assertTrue(True)`、不许删用例、不许 `skip`、不许把精确断言换成"非空/不为 None"。
   每一条改动都要能回答"为什么这不是放宽"。
2. **不许改 `src/codist/**`**：本任务只动测试与文档。若某条红必须改源码才能真绿，`propose` 点名。
3. **不许碰** `ledger/**`、`drawings/**`、`arch/**`、`reviews/**`、`prd/**`、`dispatch/DRW-*/**`。
4. **golden 类**（B 之外的第二类）：`tests/fixtures/**` 的 golden 若因新增评审记录/ARCH 版本而过期，
   **重新生成**它并把"生成命令 + 差异条数"写进回执；不许手改其中几条了事。
5. 12 道门禁（`py -X utf8 dispatch/M8/tools/run_gates.py`）跑完必须**仍全 0**；
   `py -X utf8 -m codist.arch check arch/ARCH-0001.md` 必须 0 error。

## 授权写集

- `tests/**`（含 `tests/fixtures/**`，但 `tests/fixtures/arch-history/**` 里的**已注册历史字节**不许改，
  需要新条目就新增文件）
- `docs/PRD.draft.md`、`docs/DRAWING-CODES.md`、`docs/PROGRESS.md`（只许用 `py -m codist.plan --write` 重生成）
- `dispatch/M8/M8B/E4-CLOSURE/report.md`（你的回执）

**不许**新建 `src/codist/*.py`，不许改 `arch/ratchet.json`。

## 必须交付

1. **红项清单表**（回执里，一行一条）：`测试 id | 类(A/B/C/D) | 断言原文摘要 | 改了什么 | 为什么不是放宽`。
2. **分类证据**：对每一条 A 类，给出"这个期望值是从哪个事实派生的"（哪个账本事件/哪次提交/哪个枚举）。
3. **绿证据**：
   ```
   py -X utf8 -m unittest discover -s tests -t .        # 0 failures，≤3 skips
   py -X utf8 dispatch/M8/tools/run_gates.py             # 12 行全 exit=0
   py -X utf8 -m codist.arch check arch/ARCH-0001.md     # exit 0
   ```
4. **自评审**：`py -X utf8 scripts/review.py --prompt-file <任务书> --out dispatch/M8/M8B/E4-CLOSURE/review-rN.json --model gpt-6.2-astra --effort high --timeout 900 --retries 2`，
   P0/P1/P2 清零再写回执。

## 回执

`dispatch/M8/M8B/E4-CLOSURE/report.md`：结论 → 红项清单表 → 每类的判定依据 → golden 重生成命令与差异条数 →
绿证据（三条命令 + 退出码）→ 自评审轮次与结论 → 未做/不确定项。末行 `STATUS: done` 或 `STATUS: propose`。
**最后一条聊天消息就是回执本体**（`run_worker` 用 `codex -o` 落盘）。
