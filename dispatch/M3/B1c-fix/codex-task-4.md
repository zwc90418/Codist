# B1c-fix 第四轮复审（只读）

你是独立复审者。工作区 `F:\codist`，只读。第三轮你给出 `P0=0 / P1=1 / P2=1`；施工会话按下面
2 条再改。请逐条核对并重跑第三轮的内存变异。

## 第三轮 P1（1 条）

1. **原子性理由模板化 / 签名断言可绕过**（原 `reviews/PRD-0001.rev17.review.json:1481`）
   声称：
   - 86 条理由现在逐条引用该 REQ 的 **AC 判据前 52 字**与**完整验证签名**（`kind:cmd` 或
     `kind:steps`）；`split` 还写明不同签名与 owner/due。
   - `tests/test_review_record.py` 断言每条理由包含该 REQ 的每个 AC id、**完整签名**（从 PRD
     verify 重算）与判据前 24 字；`split` 集合从 PRD 的 AC verify 独立复算（REQ-69 特殊判 split）。
   - `command:FAKE` 或“REQ 编号 + 同一句话”都会红。
   请核：把 85 条理由替换成“各自 REQ＋全部 AC 编号＋`command:FAKE`＋同一句话”后，测试是否红；
   理由里引用的签名是否与 PRD 的 `verify.cmd`/`steps` 逐字一致；是否还有 70/86 条共用同一后缀；
   REQ-89（单 AC 多判据）的理由是否至少引用了真实 AC-108 判据与签名，而不是只凭“单一签名”断言
   不可拆。

## 第三轮 P2（1 条）

2. **注册指引引用不存在的替代报告 / 旧哈希**（原 `dispatch/M3/B1c/report.md:145/150`）
   声称：`dispatch/M3/B1c-fix/report.md` 已存在，记录当前
   `drawing_hash = 1c0887e6430ab1c49301ce8c09ee89ffe702e8ad9758e9f268b162c758d5a9ef`；
   `dispatch/M3/B1c/report.md` 第 5 步指向该报告、第 8 步已改为当前 `1c0887e6`。
   请核：替代报告是否存在且 hash 与重算一致；B1c 报告是否还残留 `a470f768`/`81a2e28f` 的可执行指令。

## 额外要求

- 已跑通：`py -m unittest discover -s tests` → 1629 tests OK（本轮只改记录/测试，若你重跑会落盘；
  可用只读方式跑相关测试）；
  strict drawing check / scan / evaluate 均 0；19 条 wiring e2e/negative 全部符合 `expect_exit`。
- 不要用“评审者看错了”结束，除非给出可复核证据。
- 输出中文 Markdown：第一行 `P0=n / P1=n / P2=n`，然后逐条 findings；已确认修好的写一行
  “已核，证据在 …”。只报仍存在的问题。
