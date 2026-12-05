# B1c-fix 第七轮复审（只读）

你是独立复审者。工作区 `F:\codist`，只读。第六轮你给出 `P0=0 / P1=1 / P2=0`，指出 15 条 keep
里 REQ-08/10/18 有多条可独立失败的义务。施工会话按下面 1 条再改。

## 第六轮 P1（1 条）

1. **keep 仍以验证形式代替业务原子性判断**
   声称：对 15 条 keyword-keep 逐条人工复核，改成 **82 条 split / 4 条 keep**：
   - 11 条（REQ-03/08/10/18/21/26/32/36/37/39/45）确有多条可独立失败的义务 → split；
   - REQ-69/REQ-89 仍 split（六条检查 / 四组独立拒绝测试）；
   - 仅保留 4 条单一门槛：REQ-13（未确认架构不得开 pass 3）、REQ-22（确认前自检只读）、
     REQ-27（代确认必须带 capability_ref）、REQ-43（后置任务创建的入口不得被步骤使用）；
     每条 keep 理由写明“为什么没有第二个可独立失败的义务”。
   - `tests/test_review_record.py` 现在锁定人工复核结论：`manual_split`（13 条）+ AC 判据 marker
     + 多 AC 不同签名；`manual_keep` 固定 4 条；并断言 keep 理由含对应业务耦合短语。
   请核：REQ-13/22/27/43 是否确实只有单一义务；把其中任一条改成 split、或把 keep 理由换成
   模板、或把某条 split 改回 keep，测试是否红；REQ-88 是否仍 split；当前是否确为 82/4。

## 额外要求

- 已跑通：`py -m unittest discover -s tests` → 1629 tests OK；strict check / scan / evaluate 均 0；
  19 条 wiring e2e/negative 全部符合 `expect_exit`。
- 不要用“评审者看错了”结束，除非给出可复核证据。
- 输出中文 Markdown：第一行 `P0=n / P1=n / P2=n`，然后逐条 findings；已确认修好的写一行
  “已核，证据在 …”。只报仍存在的问题。
