# M7B T6C 收口后修补（FIX1）— 只改两条注释，不动语义

你是施工 worker，工作区 `F:\codist`，HEAD 是 `6b68782`。这是 M7B 收口后**独立评审**返回的唯一一条必须修的 finding（P2）。**范围极小**：只改注释口径，不改任何常量、不改任何断言、不改图纸。

## 背景（已定案，不要重新讨论）

独立评审 `dispatch/M7B/T6C-REVIEW/astra-r1.md` 判定 `P0=0, P1=2, P2=1`。其中两条 P1 已被督导驳回（理由见该文件同目录的 `adjudication.md`，不要理会它们）。剩下这条 P2 必须修：

> `[P2] src/codist/closure.py:40` — 1800s 是本轮实测 1202.525s 的 **1.49685 倍**，不是注释所写的 `>1.5x`；且注释写的是 3454 tests，本轮终验是 **3455 tests**。最小修法：区分「选取 1800s 时的历史测量」与「本轮终验」，同步标明 `tests/test_closure_idempotent.py:154` 的 1132s 是历史防回退基线。**不要调高常量。**

## 要做的事

1. `src/codist/closure.py` 第 38–41 行附近的两行注释：保持**行数不变**（该文件当前 1438 行，棘轮上限 **1440**，加行会触发 `W_ARCH_RATCHET` 阻塞）。改成：
   - 第一行说明实测口径：`unittest discover -s tests -t .` 的历史测量（3454 tests / 970–1132s，即当初选 1800s 的依据）与本轮终验（3455 tests / 1202.5s，1800s ≈ 1.50×）。
   - 不要写 `>1.5x` 这种当前不成立的措辞；写 `≈1.50×` 或 `1.50×`。
   - `EVIDENCE_TIMEOUT = 120` 那两行注释**不要动**（68.7s × 1.5 = 103，120 确实满足）。
2. `tests/test_closure_idempotent.py` 里那条 `>= int(1132 * 1.5)` 断言的上下文：加一行注释，标明 **1132s 是历史防回退基线**（防止有人以为它是最新实测），断言本身的值不变。
3. 不要改 `drawings/**`、`arch/**`、`ledger/**`、`prd/**`、`docs/TODO.md`、`dispatch/M7B/OPS-LOG.md`。

## 证据（全部要跑，写进 report）

```
$env:PYTHONPATH='src'; $env:PYTHONIOENCODING='utf-8'
python -m unittest tests.test_closure_idempotent          # 必须 0
python -m codist.arch check arch/ARCH-0001.md             # 必须 0，且 closure.py 行数 <=1440
python -m codist.impact_cone check                        # 必须 0
python -m codist.portability check --all                  # 必须 0
python -c "print(sum(1 for _ in open('src/codist/closure.py',encoding='utf-8')))"   # 必须 <=1440
```

**不要跑全量套件**（`unittest discover`，20 分钟，会与督导复跑抢资源）。

## 提交与回执

- 改完、证据全绿后**单次提交**（只暂存这两个文件），提交信息：`M7B 收口后修补：超时注释区分历史测量与本轮终验（评审 P2）`。
- 写 `dispatch/M7B/T6C-FIX1/report.md`，格式：`STATUS: done | partial | blocked`，然后 ①改了什么（`file:line`）②每条证据命令的退出码与关键输出 ③提交哈希 ④未决项。
- 报告只能在证据落盘后写。做不到就写 `partial` 并说明卡在哪条命令的哪条规则。
