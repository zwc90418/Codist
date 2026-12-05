# B1c-fix 第五轮复审（只读）

你是独立复审者。工作区 `F:\codist`，只读。第四轮你给出 `P0=0 / P1=1 / P2=0`；施工会话按下面
1 条再改。请核对并重跑内存变异。

## 第四轮 P1（1 条）

1. **原子性结论仍由模板代替实质判断**（原 `reviews/PRD-0001.rev17.review.json` 的 keep 理由）
   声称：
   - 原子性规则改成“**正文列举可独立子判定**（`各自`/`分别`/`分为`/`六条`/`四档`/`五个`/
     `每条`/`逐条`/`独立` 等 marker）或 **≥2 条 AC 且验证签名不同** → `split`；否则 `keep`”。
     当前 **37 条 split / 49 条 keep**。
   - REQ-89 特判 `split`：问答数量、成本卡、driver 门槛、minimal 豁免四组拒绝测试各自独立
     （`tests.test_arch_novice::NoviceChoiceTest / MinimalModeTest`），理由点名这一点。
   - keep 理由按 AC 的 `verify.kind` 分成三种结尾（command / manual / file），不再共用同一后缀；
     每条仍引用该 REQ 的 AC 判据前 52 字与完整签名。
   - `tests/test_review_record.py` 的 split 集合断言改成同一规则（marker + 多 AC 不同签名 +
     REQ-69/REQ-89 特判），并断言 keep 结尾至少 3 种。
   请核：REQ-89 是否 split 且理由有实质依据；是否还有“70/86 同一后缀”的模板；把 REQ-89 改回 keep
   或把 keep 理由换成同一句话时测试是否红；split 集合是否与正文 marker/AC 签名一致。

## 额外要求

- 已跑通：`py -m unittest discover -s tests` → 1629 tests OK；strict check / scan / evaluate 均 0；
  19 条 wiring e2e/negative 全部符合 `expect_exit`。
- 不要用“评审者看错了”结束，除非给出可复核证据。
- 输出中文 Markdown：第一行 `P0=n / P1=n / P2=n`，然后逐条 findings；已确认修好的写一行
  “已核，证据在 …”。只报仍存在的问题。
