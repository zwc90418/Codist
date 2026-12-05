# B1c-fix 第八轮复审（只读）

你是独立复审者。工作区 `F:\codist`，只读。第七轮你给出 `P0=0 / P1=1 / P2=0`，指出 4 条 keep
仍遗漏 REQ 正文里的其他独立义务（REQ-13 的 rule 清单、REQ-22 的图级字段/覆盖范围、REQ-27 的
规模/授权/集成数、REQ-43 的入口唯一/模块可达/authority 接线）。

施工会话按“按完整 REQ 正文复核”重判：**86 条机器候选全部判 split，0 条 keep**。每条理由现在：
- 引用该 REQ 的 AC id、AC 判据前 52 字与完整 `kind:cmd`/`kind:steps` 签名；
- 对 keyword/multi 候选写明“判据列举了哪些独立检查/验证签名不同”；
- 对 15 条人工复核候选写明遗漏义务（REQ-13 的 rule 清单、REQ-22 的字段/覆盖、REQ-27 的规模/授权/
  集成数、REQ-43 的入口唯一/模块可达/authority 接线等）；
- 全部带 `owner: supervisor` / `due: M4`。

`tests/test_review_record.py` 现在断言：split 集合 = 全部 86 条候选、keep 集合为空、每条 owner/due
非空、每条理由含该 REQ 的 AC id/完整签名/判据前 24 字；`REQ-05/69/89/88` 的 split 有独立断言。

请核：
1. 当前是否确为 86 split / 0 keep；把任一条 split 改回 keep、或把理由换成模板，测试是否红；
2. 是否还有“理由只引用 AC 局部判据、没有覆盖 REQ 正文义务”的条目（尤其 REQ-13/22/27/43）；
3. 是否还有 P0/P1；P2 可留但请逐条列出。

## 额外要求

- 已跑通：`py -m unittest discover -s tests` → 1629 tests OK；strict check / scan / evaluate 均 0；
  19 条 wiring e2e/negative 全部符合 `expect_exit`。
- 不要用“评审者看错了”结束，除非给出可复核证据。
- 输出中文 Markdown：第一行 `P0=n / P1=n / P2=n`，然后逐条 findings；已确认修好的写一行
  “已核，证据在 …”。只报仍存在的问题。
