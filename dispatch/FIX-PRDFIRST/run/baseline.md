# 派工基线（督导写，worker 只读）

- 派工时刻：report.md / blocked.md / codex-r*.md 均不存在；tests/test_prd_first_picture_gate.py 不存在。
- 现状：PRD-0001 rev33 与 ARCH-0001 rev19 已注册（账本 seq244/245）；(prd33,arch19) 影响面记录已按 none 落盘。
- 只允许写：src/codist/prd_revision.py、tests/test_prd_first_picture_gate.py、dispatch/FIX-PRDFIRST/**。
- 不 Git、不动 ledger/prd/arch/reviews/drawings。
