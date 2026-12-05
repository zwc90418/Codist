# B1c-fix 第六轮复审（只读）

你是独立复审者。工作区 `F:\codist`，只读。第五轮你给出 `P0=0 / P1=1 / P2=0`，指出 REQ-88 的
AC-107 已列举 ADR/事实核对/规模债等多个独立检查却仍 keep。施工会话按下面 1 条再改。

## 第五轮 P1（1 条）

1. **keep 仍以验证形式代替原子性判断**（原 `reviews/PRD-0001.rev17.review.json` 的 keep 理由）
   声称：规则改为看 **AC 判据本身**，不再只看 REQ 正文 marker：
   - AC 判据里出现 `；`、`皆拒`、`分别`、`各自`、`逐`、`每`、`两个/三条/…`、`两/三/…`、`独立`、
     `以及`、`或` 等“多个可独立检查”标记，或 ≥2 条 AC 且验证签名不同 → `split`；
   - 否则 `keep`；keep 理由引用该 AC 的判据与完整签名，并按 `manual`/`file`/`command` 给出
     不同的“只有这一条验收面”说明；
   - 当前 **71 条 split / 15 条 keep**；REQ-88（AC-107 含 `；`/`皆拒`）已判 split；
     REQ-69/REQ-89 仍显式特判 split。
   `tests/test_review_record.py` 的 split 集合从 **AC 判据**独立复算（同一 marker + 多 AC 不同签名），
   并断言 86 条理由含 AC id、完整签名、判据前 24 字；keep 结尾至少 3 种。
   请核：REQ-88 是否 split；15 条 keep 是否都是“单句判据、单一验收面”的合理保留；把任一条 keep
   改成 split 或把 keep 理由换成同一句，测试是否红；是否还有“以命令数量代替业务耦合”的结论。

## 额外要求

- 已跑通：`py -m unittest discover -s tests` → 1629 tests OK；strict check / scan / evaluate 均 0；
  19 条 wiring e2e/negative 全部符合 `expect_exit`。
- 不要用“评审者看错了”结束，除非给出可复核证据。
- 输出中文 Markdown：第一行 `P0=n / P1=n / P2=n`，然后逐条 findings；已确认修好的写一行
  “已核，证据在 …”。只报仍存在的问题。
