r6 的 P2 已修完：[§5.3](/F:/codist/drawings/DRW-0020.md:217) 已明确 c4 直接验证 `require_receipt_for_submit` 的拒绝与放行；与 T04、W-15 及生成器一致。未发现其他能改在图纸里的 P0/P1/P2。

现存 [_c18.json](/F:/codist/dispatch/DRW-0020/run/_c18.json) 确实只有 `E_PLACEHOLDER_MISSING`，且源码确认它不会短路后续 list 检查。但本轮指定命令返回 `No installed Python found!`，因此**不能独立实测确认当前没有其他 block**。

[P3] [§2](/F:/codist/drawings/DRW-0020.md:53) — rev19 的哈希复核示例仍传入 `18` — 后续改为 `19`；本轮不动。

VERDICT: pass